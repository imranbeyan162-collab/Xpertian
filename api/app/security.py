import os
import uuid
from datetime import datetime, timedelta, timezone
from threading import BoundedSemaphore

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from dotenv import load_dotenv

# Read the secret settings from the api/.env file
load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY", "")
if len(SECRET_KEY) < 32:
    raise RuntimeError("SECRET_KEY is missing or too short. Add it to the api/.env file.")

# On the real website (https) this must be "true". On your own PC it stays "false".
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"

COOKIE_NAME = "access_token"
ALGORITHM = "HS256"
TOKEN_LIFETIME_SECONDS = 60 * 60 * 24 * 7  # 7 days

# Slow on purpose, so guessing is expensive. These are the smallest numbers OWASP recommends for Argon2id,
# because our server is small. Passwords scrambled with other numbers keep working.
_hasher = PasswordHasher(time_cost=2, memory_cost=19 * 1024, parallelism=1)
# Every check needs memory, so only a few run at the same time
_room = BoundedSemaphore(4)


def hash_password(password: str) -> str:
    """Scramble a password so nobody can read it, not even us."""
    with _room:
        return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Check a typed password against the scrambled one we stored."""
    try:
        with _room:
            return _hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


# A fake scrambled password. We check against it when the email is unknown,
# so a wrong email takes as long to answer as a wrong password.
DUMMY_HASH = hash_password("not-a-real-password")


def create_access_token(user_id: uuid.UUID) -> str:
    """Make a signed pass that proves who the person is."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(seconds=TOKEN_LIFETIME_SECONDS),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def read_access_token(token: str) -> uuid.UUID | None:
    """Return the user id inside a pass, or None if it is fake or expired."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return uuid.UUID(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        return None
