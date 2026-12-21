from datetime import datetime, timedelta, timezone

import jwt
import pytest

from backend.core.config import settings
from backend.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_hash_is_not_plaintext_and_is_salted():
    first = hash_password("MotDePasse123")
    second = hash_password("MotDePasse123")
    assert first != "MotDePasse123"
    assert first != second  # sel aléatoire


def test_verify_password_accepts_good_and_rejects_bad():
    hashed = hash_password("MotDePasse123")
    assert verify_password("MotDePasse123", hashed)
    assert not verify_password("mauvais-mot-de-passe", hashed)


def test_access_token_roundtrip_contains_user_id_and_expiry():
    payload = decode_access_token(create_access_token(42))
    assert payload["sub"] == "42"
    lifetime = payload["exp"] - payload["iat"]
    assert lifetime == settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60


def test_expired_token_is_rejected():
    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {"sub": "1", "iat": now - timedelta(hours=2), "exp": now - timedelta(hours=1)},
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )
    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(token)


def test_token_signed_with_other_secret_is_rejected():
    token = jwt.encode({"sub": "1"}, "x" * 40, algorithm=settings.JWT_ALGORITHM)
    with pytest.raises(jwt.InvalidSignatureError):
        decode_access_token(token)


def test_token_with_none_algorithm_is_rejected():
    forged = jwt.encode({"sub": "1"}, key=None, algorithm="none")
    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(forged)
