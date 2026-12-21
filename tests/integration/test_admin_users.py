import pytest

from tests.conftest import PASSWORD, auth_header

pytestmark = pytest.mark.integration


def test_admin_routes_reject_anonymous_and_students(client, student_headers):
    for method, url in [("get", "/admin/dashboard"), ("get", "/admin/users")]:
        assert getattr(client, method)(url).status_code == 401
        assert getattr(client, method)(url, headers=student_headers).status_code == 403


def test_admin_dashboard(client, admin, admin_headers):
    response = client.get("/admin/dashboard", headers=admin_headers)
    assert response.status_code == 200
    assert response.json()["user_id"] == admin.id
    assert response.json()["role"] == "admin"


def test_admin_lists_users(client, admin_headers, student):
    response = client.get("/admin/users", headers=admin_headers)
    assert response.status_code == 200
    assert {u["email"] for u in response.json()} >= {"admin@emsi.ma", student.email}


def test_admin_creates_user_with_role(client, admin_headers):
    response = client.post(
        "/admin/users",
        headers=admin_headers,
        json={"full_name": "Prof Test", "email": "prof@emsi.ma", "password": PASSWORD, "role": "teacher"},
    )
    assert response.status_code == 201
    assert response.json()["role"] == "teacher"


def test_admin_create_duplicate_returns_409(client, admin_headers, student):
    response = client.post(
        "/admin/users",
        headers=admin_headers,
        json={"full_name": "Doublon", "email": student.email, "password": PASSWORD},
    )
    assert response.status_code == 409


def test_student_cannot_create_users(client, student_headers):
    response = client.post(
        "/admin/users",
        headers=student_headers,
        json={"full_name": "Intrus", "email": "intrus@emsi.ma", "password": PASSWORD, "role": "admin"},
    )
    assert response.status_code == 403


def test_admin_updates_user(client, admin_headers, student):
    response = client.patch(
        f"/admin/users/{student.id}", headers=admin_headers, json={"role": "teacher", "full_name": "Nouveau Nom"}
    )
    assert response.status_code == 200
    assert response.json()["role"] == "teacher"
    assert response.json()["full_name"] == "Nouveau Nom"


def test_admin_update_errors(client, admin_headers, student, other_student):
    assert client.patch(f"/admin/users/{student.id}", headers=admin_headers, json={}).status_code == 400
    assert client.patch("/admin/users/9999", headers=admin_headers, json={"role": "teacher"}).status_code == 404
    conflict = client.patch(f"/admin/users/{student.id}", headers=admin_headers, json={"email": other_student.email})
    assert conflict.status_code == 409
    ok = client.patch(f"/admin/users/{student.id}", headers=admin_headers, json={"email": "nouveau@emsi.ma"})
    assert ok.status_code == 200


def test_deactivated_user_cannot_log_in_anymore(client, admin_headers, student):
    client.patch(f"/admin/users/{student.id}", headers=admin_headers, json={"is_active": False})
    response = client.post("/auth/login", json={"email": student.email, "password": PASSWORD})
    assert response.status_code == 403


def test_admin_soft_deletes_user(client, admin_headers, student, db_session):
    assert client.delete(f"/admin/users/{student.id}", headers=admin_headers).status_code == 204
    db_session.refresh(student)
    assert student.is_deleted is True
    assert student.deleted_at is not None
    listed = client.get("/admin/users", headers=admin_headers).json()
    assert student.email not in {u["email"] for u in listed}
    # un utilisateur supprimé ne peut plus utiliser son ancien jeton
    assert client.get("/auth/me", headers=auth_header(student)).status_code == 401


def test_admin_delete_errors(client, admin, admin_headers):
    assert client.delete(f"/admin/users/{admin.id}", headers=admin_headers).status_code == 400
    assert client.delete("/admin/users/9999", headers=admin_headers).status_code == 404

