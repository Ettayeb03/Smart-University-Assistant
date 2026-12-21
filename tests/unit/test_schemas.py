import pytest
from pydantic import ValidationError

from backend.schemas.chat import ChatAskRequest
from backend.schemas.user import UserCreate, UserCreateAdmin, UserUpdateAdmin


def test_user_create_accepts_valid_payload():
    user = UserCreate(full_name="Asmae Test", email="asmae@emsi.ma", password="MotDePasse123")
    assert user.email == "asmae@emsi.ma"


@pytest.mark.parametrize(
    "payload",
    [
        {"full_name": "A", "email": "a@emsi.ma", "password": "MotDePasse123"},  # nom trop court
        {"full_name": "Asmae", "email": "pas-un-email", "password": "MotDePasse123"},
        {"full_name": "Asmae", "email": "a@emsi.ma", "password": "court"},  # < 8 caractères
        {"full_name": "Asmae", "email": "a@emsi.ma", "password": "x" * 129},  # > 128
    ],
)
def test_user_create_rejects_invalid_payload(payload):
    with pytest.raises(ValidationError):
        UserCreate(**payload)


def test_admin_schema_rejects_unknown_role():
    with pytest.raises(ValidationError):
        UserCreateAdmin(full_name="Asmae", email="a@emsi.ma", password="MotDePasse123", role="root")


def test_admin_update_schema_is_partial():
    update = UserUpdateAdmin(is_active=False)
    assert update.model_dump(exclude_unset=True) == {"is_active": False}


def test_chat_request_defaults_and_bounds():
    request = ChatAskRequest(question="Quelles filières ?")
    assert request.top_k == 4
    assert request.conversation_id is None
    with pytest.raises(ValidationError):
        ChatAskRequest(question="ok", top_k=11)
    with pytest.raises(ValidationError):
        ChatAskRequest(question="x")
    with pytest.raises(ValidationError):
        ChatAskRequest(question="Bonjour", conversation_id=0)
