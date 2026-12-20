from datetime import datetime, timedelta, timezone

import jwt
import pytest

from backend.core.config import settings
from tests.conftest import PASSWORD, auth_header, make_user

pytestmark = pytest.mark.integration


def register(client, email="nouveau@emsi.ma", password=PASSWORD, name="Nouvel Etudiant"):
    return client.post("/auth/register", json={"full_name": name, "email": email, "password": password})


def test_register_creates_student_without_leaking_password(client):
    response = register(client)
    assert response.status_code == 201
    body = response.json()
    assert body["role"] == "student"
    assert body["is_active"] is True
    assert "password" not in body and "hashed_password" not in body


def test_register_cannot_choose_admin_role(client):
    response = client.post(
        "/auth/register",
        json={"full_name": "Pirate", "email": "pirate@emsi.ma", "password": PASSWORD, "role": "admin"},
    )
    assert response.status_code == 201
    assert response.json()["role"] == "student"


def test_register_duplicate_email_returns_409(client):
    assert register(client).status_code == 201
    assert register(client).status_code == 409


def test_register_rejects_weak_password_and_bad_email(client):
    assert register(client, password="court").status_code == 422
    assert register(client, email="pas-un-email").status_code == 422


def test_login_returns_bearer_token_usable_on_me(client, student):
    response = client.post("/auth/login", json={"email": student.email, "password": PASSWORD})
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60

    me = client.get("/auth/me", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert me.status_code == 200
    assert me.json()["email"] == student.email


def test_login_wrong_password_and_unknown_user_give_same_401(client, student):
    wrong = client.post("/auth/login", json={"email": student.email, "password": "mauvais"})
    unknown = client.post("/auth/login", json={"email": "inconnu@emsi.ma", "password": PASSWORD})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()  # pas d'énumération des comptes


def test_login_inactive_account_is_forbidden(client, db_session):
    make_user(db_session, "inactif@emsi.ma", active=False)
    response = client.post("/auth/login", json={"email": "inactif@emsi.ma", "password": PASSWORD})
    assert response.status_code == 403


def test_swagger_token_endpoint_accepts_form_data(client, student):
    ok = client.post("/auth/token", data={"username": student.email, "password": PASSWORD})
    assert ok.status_code == 200
    assert ok.json()["access_token"]
    bad = client.post("/auth/token", data={"username": student.email, "password": "mauvais"})
    assert bad.status_code == 401
    assert client.post("/auth/token", data={"username": "x@emsi.ma", "password": PASSWORD}).status_code == 401


def test_swagger_token_endpoint_rejects_inactive_account(client, db_session):
    make_user(db_session, "inactif2@emsi.ma", active=False)
    response = client.post("/auth/token", data={"username": "inactif2@emsi.ma", "password": PASSWORD})
    assert response.status_code == 403


def test_me_requires_authentication(client):
    assert client.get("/auth/me").status_code == 401


def test_me_rejects_garbage_token(client):
    response = client.get("/auth/me", headers={"Authorization": "Bearer pas.un.jeton"})
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_me_rejects_expired_token(client, student):
    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {"sub": str(student.id), "iat": now - timedelta(hours=2), "exp": now - timedelta(hours=1)},
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )
    assert client.get("/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_me_rejects_token_with_non_numeric_subject(client):
    token = jwt.encode({"sub": "abc"}, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    assert client.get("/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_token_of_unknown_user_is_rejected(client):
    token = jwt.encode({"sub": "99999"}, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    assert client.get("/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_token_of_deactivated_user_is_rejected(client, db_session, student):
    headers = auth_header(student)
    student.is_active = False
    db_session.commit()
    assert client.get("/auth/me", headers=headers).status_code == 401
