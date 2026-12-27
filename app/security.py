from datetime import datetime

import jwt
from pwdlib import PasswordHash

from app.config import settings

password_hash = PasswordHash.recommended()
ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(
    password: str,
    hashed_password: str
) -> bool:
    return password_hash.verify(password, hashed_password)


def create_access_token(user_id: int, jti: str, expires_at: datetime) -> str:
    payload = {
        "sub": str(user_id),
        "exp": expires_at,
        "jti": jti,
    }

    return jwt.encode(
        payload,
        settings.jwt_secret.get_secret_value(),
        algorithm=ALGORITHM
    )


def decode_access_token(token: str) -> tuple[int, str]:
    payload = jwt.decode(
        token,
        settings.jwt_secret.get_secret_value(),
        algorithms=[ALGORITHM],
        options={"require": ["sub", "exp", "jti"]}
    )

    try:
        user_id = int(payload["sub"])
    except (ValueError, TypeError):
        raise jwt.InvalidTokenError("Invalid user ID")

    if not 1 <= user_id <= 2_147_483_647:
        raise jwt.InvalidTokenError("Invalid user ID")

    jti = payload["jti"]
    if not isinstance(jti, str) or not 1 <= len(jti) <= 64:
        raise jwt.InvalidTokenError("Invalid session ID")
    return user_id, jti
