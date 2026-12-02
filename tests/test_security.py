from app.security import hash_password, verify_password, create_refresh_token, hash_refresh_token, create_and_store_refresh_token
from app.models import User, RefreshToken
from sqlalchemy import select
from datetime import timedelta

def test_password_hash_and_verify():
    ps_hash = hash_password("MyPassword123!")

    ps_verify = verify_password("MyPassword123!", ps_hash)
    ps_verify2 = verify_password("MyPassword124!", ps_hash)

    assert ps_verify is True
    assert ps_verify2 is False


def test_create_refresh_token():
    token1 = create_refresh_token()
    token2 = create_refresh_token()

    assert isinstance(token1, str)
    assert isinstance(token2, str)
    assert token1 != token2


def test_hash_refresh_token():
    token1 = "my_secret_token"
    token2 = "my_secret_token"
    token3 = "another_secret_token"

    hash1 = hash_refresh_token(token1)
    hash2 = hash_refresh_token(token2)
    hash3 = hash_refresh_token(token3)

    assert hash1 == hash2
    assert hash1 != hash3
    assert len(hash1) == 64


def test_create_and_store_refresh_token(test_db):
    user = User(
        username="Peter",
        email="example@gmail.com",
        hashed_password="test-hash"
    )

    test_db.add(user)
    test_db.commit()
    test_db.refresh(user)

    token = create_and_store_refresh_token(user.id, test_db)

    test_db.commit()

    statement = select(RefreshToken).where(RefreshToken.user_id == user.id)
    result = test_db.execute(statement)
    stored_token = result.scalar_one_or_none()

    assert stored_token is not None
    assert stored_token.token_hash == hash_refresh_token(token)
    assert stored_token.expires_at - stored_token.created_at == timedelta(days=30)