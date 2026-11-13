from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas import UserCreate, UserOut
from app.security import hash_password

router = APIRouter(prefix="/auth", tags=["auth"])

TAKEN_MESSAGE = "That email or username is already taken."


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(data: UserCreate, db: Session = Depends(get_db)):
    """Create a new account."""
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
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        # Two people grabbed the same name at the same moment
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=TAKEN_MESSAGE)

    db.refresh(user)
    return user