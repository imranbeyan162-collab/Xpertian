# api/app/invitations.py
"""Invitations: the host invites connections, and they accept or decline."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.auth import get_current_user
from app.database import get_db
from app.models import Challenge, Invitation, Participant, User
from app.people import is_online, relations_of, users_by_id
from app.schemas import InvitableOut, InvitationAccepted, InvitationOut

router = APIRouter(prefix="/invitations", tags=["invitations"])

MAX_PLAYERS = 100


# ---------- Small helpers that talk to the database ----------


def invitations_of_challenge(db: Session, challenge_id: uuid.UUID) -> list[Invitation]:
    return list(db.scalars(select(Invitation).where(Invitation.challenge_id == challenge_id)))


def find_invitation(db: Session, challenge_id: uuid.UUID, user_id: uuid.UUID) -> Invitation | None:
    return db.scalar(
        select(Invitation).where(
            Invitation.challenge_id == challenge_id, Invitation.invitee_id == user_id
        )
    )


def waiting_invitations(db: Session, user_id: uuid.UUID) -> list[Invitation]:
    """Invitations this person hasn't answered, for challenges that haven't started."""
    return list(
        db.scalars(
            select(Invitation)
            .join(Invitation.challenge)
            .where(
                Invitation.invitee_id == user_id,
                Invitation.status == "pending",
                Challenge.status == "draft",
            )
            .options(
                selectinload(Invitation.inviter),
                selectinload(Invitation.challenge).selectinload(Challenge.questions),
            )
            .order_by(Invitation.created_at.desc())
            .limit(50)
        )
    )


def load_invitation(db: Session, invitation_id: uuid.UUID, user: User) -> Invitation:
    """Find one of this person's invitations. Other people's are invisible."""
    invitation = db.scalar(
        select(Invitation)
        .where(Invitation.id == invitation_id, Invitation.invitee_id == user.id)
        .options(selectinload(Invitation.challenge).selectinload(Challenge.participants))
    )
    if invitation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="That invitation doesn't exist."
        )
    return invitation


def connected_people(db: Session, user_id: uuid.UUID) -> list[User]:
    """Everyone this person is connected with."""
    connected_ids = [
        other_id for other_id, relation in relations_of(db, user_id).items() if relation == "connected"
    ]
    people = users_by_id(db, connected_ids)
    return sorted(people.values(), key=lambda person: person.username)


# ---------- Used by the waiting room ----------


def invitable_for(db: Session, challenge: Challenge) -> list[InvitableOut]:
    """The host's connections, each with where their invitation stands."""
    joined = {participant.user_id for participant in challenge.participants}
    invited = {
        invitation.invitee_id: invitation.status
        for invitation in invitations_of_challenge(db, challenge.id)
    }

    people = []
    for person in connected_people(db, challenge.owner_id):
        if person.id in joined:
            state = "joined"
        elif invited.get(person.id) == "declined":
            state = "declined"
        elif person.id in invited:
            state = "invited"
        else:
            state = "none"
        people.append(
            InvitableOut(
                username=person.username,
                display_name=person.display_name,
                avatar_url=person.avatar_url,
                state=state,
                online=is_online(person),
            )
        )
    # People who are online right now come first, since they can join straight away
    people.sort(key=lambda person: (not person.online, person.username))
    return people


def send_invitation(db: Session, challenge: Challenge, host: User, guest: User) -> None:
    """Invite one connection to a challenge that hasn't started."""
    if challenge.status != "draft":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="This challenge has already started."
        )
    if guest.id == host.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="You're already in your own challenge."
        )
    if relations_of(db, host.id).get(guest.id) != "connected":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only invite your connections. Send them a connection request first.",
        )
    if any(participant.user_id == guest.id for participant in challenge.participants):
        return

    invitation = find_invitation(db, challenge.id, guest.id)
    if invitation is not None:
        # Asking again after a "no" puts the invitation back on their list
        invitation.status = "pending"
    else:
        if len(invitations_of_challenge(db, challenge.id)) >= MAX_PLAYERS:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"You can invite up to {MAX_PLAYERS} people to one challenge.",
            )
        db.add(Invitation(challenge_id=challenge.id, inviter_id=host.id, invitee_id=guest.id))
    try:
        db.commit()
    except IntegrityError:
        # The same invitation was sent twice at the same moment. It exists, so carry on.
        db.rollback()


# ---------- Your own invitations ----------


@router.get("", response_model=list[InvitationOut])
def my_invitations(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Invitations waiting for your answer."""
    return [
        InvitationOut(
            id=invitation.id,
            title=invitation.challenge.title,
            host=invitation.inviter.username,
            host_name=invitation.inviter.display_name,
            host_avatar_url=invitation.inviter.avatar_url,
            question_count=len(invitation.challenge.questions),
            duration_seconds=invitation.challenge.duration_seconds,
        )
        for invitation in waiting_invitations(db, user.id)
    ]


@router.post("/{invitation_id}/accept", response_model=InvitationAccepted)
def accept(
    invitation_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Say yes. You are added to the room straight away."""
    invitation = load_invitation(db, invitation_id, user)
    challenge = invitation.challenge
    already_in = any(participant.user_id == user.id for participant in challenge.participants)

    if not already_in:
        if challenge.status != "draft":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This challenge has already started.",
            )
        if len(challenge.participants) >= MAX_PLAYERS:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail="This challenge is full."
            )
        db.add(Participant(challenge_id=challenge.id, user_id=user.id))

    invitation.status = "accepted"
    join_code = challenge.join_code
    try:
        db.commit()
    except IntegrityError:
        # They accepted from two tabs at the same moment. They're in, so carry on.
        db.rollback()
    return InvitationAccepted(join_code=join_code)


@router.post("/{invitation_id}/decline")
def decline(
    invitation_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Say no. The host sees that you declined."""
    invitation = load_invitation(db, invitation_id, user)
    if invitation.status == "pending":
        invitation.status = "declined"
        db.commit()
    return {"declined": True}
