# api/app/invite_links.py
"""Everyone's personal invite link. Whoever signs up with it is connected to that person right away (see door.py).
Not to be confused with invitations.py, which is about joining a challenge."""

import secrets

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.door import OLD_LINK, door_is_closed
from app.models import User
from app.schemas import DoorOut, InviteLinkOut, InviterOut

router = APIRouter(prefix="/invite-links", tags=["invite links"])

CODE_LENGTH = 12
# No 0, O, 1, l or I, so a code can also be read out loud
LETTERS = "23456789abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ"


def give_new_code(db: Session, user: User) -> None:
    for _ in range(5):
        user.invite_code = "".join(secrets.choice(LETTERS) for _ in range(CODE_LENGTH))
        try:
            db.commit()
            return
        except IntegrityError:
            # Someone else has this code. That's almost impossible, but trying again costs nothing.
            db.rollback()
    raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Couldn't make a link. Try again.")


def describe_link(db: Session, user: User) -> InviteLinkOut:
    joined = db.scalar(select(func.count()).where(User.invited_by_id == user.id))
    return InviteLinkOut(code=user.invite_code, joined=joined)


# ---------- Routes ----------


@router.get("", response_model=DoorOut)
def door(db: Session = Depends(get_db)):
    """Whether new people need a link right now. Anyone may ask."""
    return DoorOut(link_needed=door_is_closed(db))


@router.get("/mine", response_model=InviteLinkOut)
def my_link(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Your own link. It's made the first time you ask for it."""
    if not user.invite_code:
        give_new_code(db, user)
    return describe_link(db, user)


@router.post("/mine/renew", response_model=InviteLinkOut)
def renew_my_link(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get a new link. The old one stops working at once, but whoever used it stays."""
    give_new_code(db, user)
    return describe_link(db, user)


@router.get("/{code}", response_model=InviterOut)
def who_invites(code: str, db: Session = Depends(get_db)):
    """Who this link belongs to. People see this before they have an account, so it's only a name."""
    inviter = db.scalar(select(User).where(User.invite_code == code))
    if inviter is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=OLD_LINK)
    return InviterOut(username=inviter.username, name=inviter.display_name or inviter.username)
