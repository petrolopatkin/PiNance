from pwdlib import PasswordHash
import jwt
import datetime
import secrets
import hashlib
from datetime import datetime, timedelta, timezone
from app.config import secret_key
from app.models import RefreshToken

password_hash = PasswordHash.recommended()

def hash_password(password: str) -> str:
    hashed_password = password_hash.hash(password)

    return hashed_password


def verify_password(plain_password: str, hashed_password: str) -> bool:
    verified_password = password_hash.verify(plain_password, hashed_password)

    return verified_password


def create_access_token(user_id: int) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=15)

    payload = {
        "sub": str(user_id),
        "exp": expire
    }

    return jwt.encode(payload, secret_key, algorithm="HS256")


def decode_access_token(token: str):
    try:
        payload = jwt.decode(token, secret_key, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None

    return payload


def create_refresh_token():
    refresh_token = secrets.token_urlsafe(32)

    return refresh_token


def hash_refresh_token(refresh_token: str) -> str:
    token_hash = hashlib.sha256(refresh_token.encode()).hexdigest()

    return token_hash


def create_and_store_refresh_token(user_id, db):
    token = create_refresh_token()
    token_hash = hash_refresh_token(token)

    created_at = datetime.now(timezone.utc)
    expires_at = created_at + timedelta(days=30)

    refresh_token = RefreshToken (
        user_id=user_id,
        token_hash=token_hash,
        created_at=created_at,
        expires_at=expires_at
    )

    db.add(refresh_token)
    db.commit()

    return token