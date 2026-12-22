from uuid import uuid4

from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_password_hash_verifies_without_storing_plaintext() -> None:
    password = "demo-password-123"
    password_hash = hash_password(password)

    assert password_hash != password
    assert verify_password(password, password_hash)
    assert not verify_password("wrong-password", password_hash)


def test_access_token_contains_user_and_role() -> None:
    user_id = uuid4()

    payload = decode_access_token(create_access_token(user_id, "judge"))

    assert payload["sub"] == str(user_id)
    assert payload["role"] == "judge"
