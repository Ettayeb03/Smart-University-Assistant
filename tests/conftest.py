"""Configuration commune des tests.

Les variables d'environnement sont définies AVANT l'import de l'application :
`backend.core.config.Settings` exige DB_PASSWORD et JWT_SECRET_KEY.
Aucun test ne se connecte à PostgreSQL : l'intégration utilise SQLite en mémoire.
"""

import os

os.environ.setdefault("DB_PASSWORD", "tests-only-password")
os.environ.setdefault("JWT_SECRET_KEY", "tests-only-secret-key-with-at-least-32-characters")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.api import routes
from backend.core.database import Base, get_db
from backend.core.security import create_access_token, hash_password
from backend.main import app
from backend.models.conversation import Conversation  # noqa: F401  (enregistre les tables)
from backend.models.document import Document  # noqa: F401
from backend.models.message import Message  # noqa: F401
from backend.models.user import User

PASSWORD = "MotDePasse123"


@pytest.fixture()
def db_session():
    """Base SQLite en mémoire, recréée pour chaque test."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    testing_session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = testing_session()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture()
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


@pytest.fixture()
def storage(tmp_path, monkeypatch):
    """Redirige le stockage des documents vers un dossier temporaire."""
    monkeypatch.setattr(routes, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(routes, "DOCUMENTS_DIR", tmp_path / "storage" / "documents")
    return tmp_path


def make_user(db, email, role="student", active=True, password=PASSWORD, name="Utilisateur Test"):
    user = User(
        full_name=name,
        email=email,
        hashed_password=hash_password(password),
        role=role,
        is_active=active,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def auth_header(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


@pytest.fixture()
def student(db_session):
    return make_user(db_session, "etudiant@emsi.ma", "student", name="Etudiant Test")


@pytest.fixture()
def other_student(db_session):
    return make_user(db_session, "autre@emsi.ma", "student", name="Autre Etudiant")


@pytest.fixture()
def admin(db_session):
    return make_user(db_session, "admin@emsi.ma", "admin", name="Admin Test")


@pytest.fixture()
def student_headers(student):
    return auth_header(student)


@pytest.fixture()
def admin_headers(admin):
    return auth_header(admin)
