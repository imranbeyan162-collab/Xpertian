# api/app/door.py
"""Who can sign up. While Xpertia isn't open to everyone, new people need a friend's invite link."""

import os
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Connection, User

# While this is on, nobody can sign up without a link. Only "false" opens the door for everyone.
INVITE_ONLY = os.getenv("INVITE_ONLY", "true").lower() != "false"
# How many people one person's link can bring in per day, in case it ends up somewhere public
DAILY_LIMIT = 20

NEED_LINK = "You need an invite link from someone who already plays."
OLD_LINK = "This invite link doesn't work any more. Ask your friend for a new one."
BUSY_LINK = "A lot of people joined with this link today. Try again tomorrow."


def door_is_closed(db: Session) -> bool:
    """Whether someone needs a link to sign up. The very first person doesn't, because nobody could invite them."""
    return INVITE_ONLY and db.scalar(select(User.id).limit(1)) is not None


def check_link(db: Session, code: str) -> User | None:
    """Who invited this new person, or None when they came without a link and don't need one."""
    if not code:
        if door_is_closed(db):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=NEED_LINK)
        return None
    # Hold on to the row, so people signing up at the same moment are counted one after the other
    inviter = db.scalar(select(User).where(User.invite_code == code).with_for_update(key_share=True))
    if inviter is None:
        if door_is_closed(db):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=OLD_LINK)
        return None
    one_day_ago = datetime.now(timezone.utc) - timedelta(days=1)
    today = db.scalar(
        select(func.count()).where(User.invited_by_id == inviter.id, User.created_at >= one_day_ago)
    )
    if today >= DAILY_LIMIT:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=BUSY_LINK)
    return inviter


def connect_to_inviter(db: Session, inviter: User, newcomer: User) -> None:
    """Using someone's link is how you say yes to being connected with them."""
    newcomer.invited_by_id = inviter.id
    db.add(Connection(requester_id=inviter.id, addressee_id=newcomer.id, status="accepted"))
