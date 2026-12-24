# api/app/sign_in_tries.py
"""Nobody gets to guess a password all day: after a few wrong ones, that account has to wait."""

import hashlib
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models import SignInTry

MOST_TRIES = 10
WAIT_MINUTES = 15

TOO_MANY = f"Too many wrong passwords. Wait {WAIT_MINUTES} minutes, then try again."


def key_for(email: str) -> str:
    """We only keep a fingerprint, because people sometimes type things here that aren't their email."""
    return hashlib.sha256(email.lower().encode()).hexdigest()


def note_try(db: Session, email: str) -> None:
    """Count this try before the password is checked, so a hundred at the same moment can't slip through.
    An unknown email is counted in the same way, so this never tells anyone who has an account."""
    key = key_for(email)
    since = datetime.now(timezone.utc) - timedelta(minutes=WAIT_MINUTES)
    db.execute(delete(SignInTry).where(SignInTry.created_at < since))
    this_one = SignInTry(key=key)
    db.add(this_one)
    db.commit()
    tries = db.scalar(select(func.count()).where(SignInTry.key == key, SignInTry.created_at >= since))
    if tries > MOST_TRIES:
        # Tries made while waiting don't count, or the waiting would never end
        db.delete(this_one)
        db.commit()
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=TOO_MANY)


def forget_tries(db: Session, email: str) -> None:
    """The right password came in, so start counting from zero. The caller saves it."""
    db.execute(delete(SignInTry).where(SignInTry.key == key_for(email)))
