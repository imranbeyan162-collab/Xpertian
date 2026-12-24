# api/app/auth.py
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.door import check_link, connect_to_inviter
from app.models import User
from app.schemas import UserCreate, UserLogin, UserOut
from app.security import (
    COOKIE_NAME,
    COOKIE_SECURE,
    DUMMY_HASH,
    TOKEN_LIFETIME_SECONDS,
    create_access_token,
    hash_password,
    read_access_token,
    verify_password,
)
from app.sign_in_tries import forget_tries, note_try

router = APIRouter(prefix="/auth", tags=["auth"])

TAKEN_MESSAGE = "That email or username is already taken."
# We note that someone is active at most this often, to keep the database calm
NOTE_ACTIVITY_EVERY_SECONDS = 15


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    """Find out who is asking, using the pass stored in their cookie."""
    token = request.cookies.get(COOKIE_NAME)
    user_id = read_access_token(token) if token else None
    user = db.get(User, user_id) if user_id else None
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Please log in.")

    # Remember that this person is active right now. This drives the green "online" dot.
    now = datetime.now(timezone.utc)
    last_seen = user.last_seen_at
    if last_seen is None or (now - last_seen).total_seconds() > NOTE_ACTIVITY_EVERY_SECONDS:
        user.last_seen_at = now
        db.commit()
    return user


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(data: UserCreate, db: Session = Depends(get_db)):
    """Create a new account, and connect it to whoever invited this person."""
    # First, so strangers can't use this to find out who has an account
    inviter = check_link(db, data.invite)
    email = data.email.lower()
    username = data.username.lower()

    already_there = db.scalar(
        select(User).where(or_(User.email == email, User.username == username))
    )
    if already_there:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=TAKEN_MESSAGE)

    user = User(
        email=email,
        username=username,
        password_hash=hash_password(data.password),
        field=data.field,
    )
    db.add(user)
    try:
        db.flush()
        if inviter is not None:
            connect_to_inviter(db, inviter, user)
        db.commit()
    except IntegrityError:
        # Two people grabbed the same name at the same moment
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=TAKEN_MESSAGE) from None

    db.refresh(user)
    return user


@router.post("/login", response_model=UserOut)
def login(data: UserLogin, response: Response, db: Session = Depends(get_db)):
    """Check the email and password, then hand out a pass in a cookie."""
    note_try(db, data.email)
    user = db.scalar(select(User).where(User.email == data.email.lower()))

    stored_hash = user.password_hash if user else DUMMY_HASH
    password_ok = verify_password(data.password, stored_hash)
    if user is None or not password_ok:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Wrong email or password."
        )
    forget_tries(db, data.email)
    db.commit()

    response.set_cookie(
        key=COOKIE_NAME,
        value=create_access_token(user.id),
        max_age=TOKEN_LIFETIME_SECONDS,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        path="/",
    )
    return user


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    """Tell the logged-in person who they are."""
    return user


@router.post("/logout")
def logout(response: Response):
    """Throw the pass away."""
    response.delete_cookie(
        key=COOKIE_NAME,
        path="/",
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
    )
    return {"message": "Logged out."}
