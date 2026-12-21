# api/app/people.py
"""Profiles and connections: find people, send a request, accept it."""

import base64
import binascii
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import and_, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.fields import OTHER, field_name
from app.models import Connection, User
from app.schemas import AvatarIn, ConnectionsOut, FieldChoice, ProfileOut, ProfileUpdate

router = APIRouter(prefix="/people", tags=["people"])

SEARCH_LIMIT = 20
# How many recent members we look through when suggesting people
SUGGESTION_POOL = 200
# Someone counts as online if they did anything in the app this recently
ONLINE_WINDOW_SECONDS = 40
# Stops one person from spamming requests to everyone
MAX_PENDING_SENT = 50

# Every JPEG picture starts and ends with these bytes
JPEG_START = b"\xff\xd8\xff"
JPEG_END = b"\xff\xd9"
# The website sends a 256 x 256 photo, which is far smaller than this
MAX_AVATAR_BYTES = 300_000
BAD_PHOTO = "That photo couldn't be used. Try another picture."


# ---------- Small helpers that talk to the database ----------


def find_user(db: Session, username: str) -> User:
    user = db.scalar(select(User).where(User.username == username.lower()))
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="No one has that username."
        )
    return user


def links_of(db: Session, user_id: uuid.UUID) -> list[Connection]:
    """Every connection row that involves this person, in either direction."""
    return list(
        db.scalars(
            select(Connection).where(
                or_(Connection.requester_id == user_id, Connection.addressee_id == user_id)
            )
        )
    )


def links_between(db: Session, first_id: uuid.UUID, second_id: uuid.UUID) -> list[Connection]:
    """The connection rows between two people, in either direction."""
    return list(
        db.scalars(
            select(Connection).where(
                or_(
                    and_(Connection.requester_id == first_id, Connection.addressee_id == second_id),
                    and_(Connection.requester_id == second_id, Connection.addressee_id == first_id),
                )
            )
        )
    )


def users_by_id(db: Session, user_ids: list[uuid.UUID]) -> dict[uuid.UUID, User]:
    if not user_ids:
        return {}
    return {user.id: user for user in db.scalars(select(User).where(User.id.in_(user_ids)))}


# ---------- Working out how two people relate ----------


def relation_from(links: list[Connection], me_id: uuid.UUID) -> str:
    """Turn the rows between me and one other person into a single word."""
    if any(link.status == "accepted" for link in links):
        return "connected"
    if any(link.requester_id == me_id for link in links):
        return "request_sent"
    if links:
        return "request_received"
    return "none"


def relations_of(db: Session, me_id: uuid.UUID) -> dict[uuid.UUID, str]:
    """For everyone I have any link with: how we relate."""
    by_person: dict[uuid.UUID, list[Connection]] = {}
    for link in links_of(db, me_id):
        other_id = link.addressee_id if link.requester_id == me_id else link.requester_id
        by_person.setdefault(other_id, []).append(link)
    return {other_id: relation_from(links, me_id) for other_id, links in by_person.items()}


def is_online(user: User) -> bool:
    if user.last_seen_at is None:
        return False
    quiet_for = (datetime.now(timezone.utc) - user.last_seen_at).total_seconds()
    return quiet_for <= ONLINE_WINDOW_SECONDS


def shared_interests(me: User, other: User) -> list[str]:
    """Interests two people have in common, ignoring capital letters."""
    mine = {interest.lower() for interest in (me.interests or [])}
    return [interest for interest in (other.interests or []) if interest.lower() in mine]


def field_name_of(user: User) -> str:
    """The name of someone's field, like "Medicine and health". For "other", what they typed."""
    if user.field == OTHER:
        return user.field_other or "Other"
    return field_name(user.field)


def to_profile(user: User, relation: str, me: User) -> ProfileOut:
    """Describe one person for whoever is asking (me)."""
    return ProfileOut(
        username=user.username,
        display_name=user.display_name,
        avatar_url=user.avatar_url,
        headline=user.headline,
        bio=user.bio,
        interests=list(user.interests or []),
        field=user.field,
        field_name=field_name_of(user),
        relation=relation,
        # Strangers can't see whether you're online. Only connections can.
        online=relation in ("self", "connected") and is_online(user),
        shared_interests=[] if relation == "self" else shared_interests(me, user),
    )


def profile_for(db: Session, me: User, other: User) -> ProfileOut:
    if other.id == me.id:
        return to_profile(other, "self", me)
    return to_profile(other, relation_from(links_between(db, me.id, other.id), me.id), me)


# ---------- Your own profile ----------


@router.get("/me", response_model=ProfileOut)
def my_profile(user: User = Depends(get_current_user)):
    """Your own profile."""
    return to_profile(user, "self", user)


@router.put("/me", response_model=ProfileOut)
def update_my_profile(
    data: ProfileUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Change your own profile. Nobody can change someone else's."""
    user.display_name = data.display_name
    user.headline = data.headline
    user.bio = data.bio
    user.interests = data.interests
    db.commit()
    db.refresh(user)
    return to_profile(user, "self", user)


@router.put("/me/field", response_model=ProfileOut)
def change_my_field(
    data: FieldChoice,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Pick or switch your field. Points in every field are kept apart: switching
    never moves or adds them, and switching back finds them where you left them."""
    user.field = data.field
    user.field_other = data.field_other if data.field == OTHER else ""
    db.commit()
    db.refresh(user)
    return to_profile(user, "self", user)


# ---------- Profile photos ----------


def read_avatar(photo: str) -> bytes:
    """Turn the uploaded text back into picture bytes, and make sure it really is a small JPEG."""
    try:
        picture = base64.b64decode(photo, validate=True)
    except (binascii.Error, ValueError):
        raise HTTPException(status_code=422, detail=BAD_PHOTO) from None
    if (
        len(picture) > MAX_AVATAR_BYTES
        or not picture.startswith(JPEG_START)
        or not picture.endswith(JPEG_END)
    ):
        raise HTTPException(status_code=422, detail=BAD_PHOTO)
    return picture


@router.put("/me/avatar", response_model=ProfileOut)
def set_my_avatar(
    data: AvatarIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upload a new profile photo. It replaces the old one."""
    user.avatar = read_avatar(data.photo)
    user.has_avatar = True
    user.avatar_version = (user.avatar_version or 0) + 1
    db.commit()
    db.refresh(user)
    return to_profile(user, "self", user)


@router.delete("/me/avatar", response_model=ProfileOut)
def remove_my_avatar(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Remove your profile photo."""
    user.avatar = None
    user.has_avatar = False
    user.avatar_version = (user.avatar_version or 0) + 1
    db.commit()
    db.refresh(user)
    return to_profile(user, "self", user)


# ---------- Finding people ----------


@router.get("/search", response_model=list[ProfileOut])
def search(
    q: str = Query(default="", max_length=60),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Find people by username or name.
    With nothing typed, suggest people: those who share your interests come first."""
    query = select(User).where(User.id != user.id).order_by(User.created_at.desc())
    words = q.strip().lower()
    if words:
        query = query.where(
            or_(
                User.username.contains(words, autoescape=True),
                func.lower(User.display_name).contains(words, autoescape=True),
            )
        )
        found = list(db.scalars(query.limit(SEARCH_LIMIT)))
    else:
        recent = list(db.scalars(query.limit(SUGGESTION_POOL)))
        # Python's sort keeps the newest-first order among people with the same score
        recent.sort(key=lambda person: -len(shared_interests(user, person)))
        found = recent[:SEARCH_LIMIT]

    relations = relations_of(db, user.id)
    return [to_profile(person, relations.get(person.id, "none"), user) for person in found]


@router.get("/connections", response_model=ConnectionsOut)
def my_connections(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Your connections, and the requests waiting in both directions."""
    relations = relations_of(db, user.id)
    people = users_by_id(db, list(relations))

    groups: dict[str, list[ProfileOut]] = {"connected": [], "request_received": [], "request_sent": []}
    for person_id, relation in relations.items():
        person = people.get(person_id)
        if person is not None:
            groups[relation].append(to_profile(person, relation, user))
    for profiles in groups.values():
        # People who are online right now come first
        profiles.sort(key=lambda profile: (not profile.online, profile.username))

    return ConnectionsOut(
        connected=groups["connected"],
        received=groups["request_received"],
        sent=groups["request_sent"],
    )


# ---------- One person: look, connect, accept, remove ----------


@router.get("/u/{username}", response_model=ProfileOut)
def see_profile(
    username: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Look at someone's profile."""
    return profile_for(db, user, find_user(db, username))


@router.get("/u/{username}/avatar")
def see_avatar(
    username: str,
    # Only people who are logged in can see profile photos
    viewer: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Someone's profile photo, as a picture."""
    person = find_user(db, username)
    picture = person.avatar if person.has_avatar else None
    if not picture:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="This person has no photo."
        )
    return Response(
        content=picture,
        media_type="image/jpeg",
        headers={
            # The address changes whenever the photo changes, so browsers can keep it a long time
            "Cache-Control": "private, max-age=31536000, immutable",
            # Always treat it as a picture, never as a page that could run code
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'none'; sandbox",
            # Other websites can't show our members' photos on their pages
            "Cross-Origin-Resource-Policy": "same-site",
        },
    )


@router.post("/u/{username}/connect", response_model=ProfileOut)
def connect(
    username: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Send a connection request. If they already asked you, this accepts theirs."""
    other = find_user(db, username)
    if other.id == user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="You can't connect with yourself."
        )

    links = links_between(db, user.id, other.id)
    relation = relation_from(links, user.id)

    if relation == "request_received":
        for link in links:
            link.status = "accepted"
        db.commit()
    elif relation == "none":
        waiting = [
            link
            for link in links_of(db, user.id)
            if link.requester_id == user.id and link.status == "pending"
        ]
        if len(waiting) >= MAX_PENDING_SENT:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="You have a lot of requests waiting. Give people time to answer first.",
            )
        db.add(Connection(requester_id=user.id, addressee_id=other.id))
        try:
            db.commit()
        except IntegrityError:
            # The same request arrived twice at the same moment. It exists, so carry on.
            db.rollback()

    return profile_for(db, user, other)


@router.post("/u/{username}/accept", response_model=ProfileOut)
def accept(
    username: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Accept a request that this person sent you."""
    other = find_user(db, username)
    links = links_between(db, user.id, other.id)
    if relation_from(links, user.id) != "request_received":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="There's no request from this person to accept.",
        )
    for link in links:
        link.status = "accepted"
    db.commit()
    return profile_for(db, user, other)


@router.post("/u/{username}/remove", response_model=ProfileOut)
def remove(
    username: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Decline a request, cancel one you sent, or end a connection."""
    other = find_user(db, username)
    for link in links_between(db, user.id, other.id):
        db.delete(link)
    db.commit()
    return profile_for(db, user, other)
