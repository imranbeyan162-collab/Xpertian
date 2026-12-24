# api/tests/test_sign_in_tries.py
"""Guessing passwords, and getting a new one when you forgot yours."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from app.database import SessionLocal
from app.models import SignInTry, User
from app.new_password import set_new_password
from app.sign_in_tries import MOST_TRIES, WAIT_MINUTES
from tests.helpers import Person


def guess(person: Person, times: int) -> list[int]:
    return [person.log_in(password=f"guess-{number}").status_code for number in range(times)]


def test_too_many_wrong_passwords_have_to_wait(sign_up):
    maya, omar = sign_up("maya"), sign_up("omar")
    assert guess(maya, MOST_TRIES + 2) == [401] * MOST_TRIES + [429] * 2
    # Even the right one has to wait now, or guessing would still work
    assert maya.log_in().status_code == 429
    # Someone who is already inside notices nothing, and neither does anyone else
    assert maya.get("/auth/me").status_code == 200
    assert omar.log_in().status_code == 200

    with SessionLocal() as db:
        for one in db.query(SignInTry):
            one.created_at -= timedelta(minutes=WAIT_MINUTES)
        db.commit()
    assert maya.log_in().status_code == 200


def test_the_right_password_starts_the_count_again(sign_up):
    maya = sign_up("maya")
    for _ in range(3):
        assert guess(maya, MOST_TRIES - 1) == [401] * (MOST_TRIES - 1)
        assert maya.log_in().status_code == 200


def test_an_unknown_email_gets_the_same_answers(sign_up):
    maya, nobody = sign_up("maya"), Person("nobody")
    for _ in range(MOST_TRIES + 1):
        real, made_up = maya.log_in(password="wrong-one"), nobody.log_in()
        assert (real.status_code, real.json()) == (made_up.status_code, made_up.json())
    assert made_up.status_code == 429


def test_guessing_all_at_once_does_not_help(sign_up):
    maya = sign_up("maya")
    with ThreadPoolExecutor(12) as crowd:
        answers = list(crowd.map(lambda number: Person("maya").log_in(password=f"guess-{number}").status_code, range(40)))
    assert answers.count(401) <= MOST_TRIES and set(answers) == {401, 429}
    assert maya.get("/auth/me").status_code == 200


def test_we_do_not_keep_what_people_typed(sign_up):
    sign_up("maya")
    Person("my-secret").log_in()
    with SessionLocal() as db:
        assert [len(one.key) for one in db.query(SignInTry)] == [64]


def test_a_forgotten_password_can_be_replaced(sign_up):
    maya = sign_up("maya")
    guess(maya, MOST_TRIES + 1)
    new = set_new_password("Maya")
    assert len(new) == 19 and set_new_password("nobody") is None
    assert maya.log_in(password=new).status_code == 200
    assert maya.log_in().status_code == 401
    with SessionLocal() as db:
        assert new not in db.query(User).filter_by(username="maya").one().password_hash
