# api/app/new_password.py
"""Give someone a new password when they forgot theirs. For us, by hand, in the api folder:

    venv\\Scripts\\python -m app.new_password maya_chen
"""

import secrets
import sys

from sqlalchemy import select

from app.database import SessionLocal
from app.models import User
from app.security import hash_password
from app.sign_in_tries import forget_tries

# Easy to type on a phone: no letters or numbers that look alike
LETTERS = "23456789abcdefghjkmnpqrstuvwxyz"


def set_new_password(username: str) -> str | None:
    """Change the password and return the new one, or None when nobody has that username."""
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.username == username.lower()))
        if user is None:
            return None
        password = "-".join("".join(secrets.choice(LETTERS) for _ in range(4)) for _ in range(4))
        user.password_hash = hash_password(password)
        forget_tries(db, user.email)
        db.commit()
        return password


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Say whose password: python -m app.new_password maya_chen")
    new = set_new_password(sys.argv[1])
    if new is None:
        sys.exit("Nobody has that username.")
    print(f"New password for {sys.argv[1].lower()}: {new}")
    print("Send it to them in a private message.")
