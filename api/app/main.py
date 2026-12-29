# api/app/main.py
import os

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth import router as auth_router
from app.bank import add_recipes
from app.challenges import router as challenges_router
from app.database import Base, SessionLocal, engine, get_db
from app.fill_bank import start_in_background
from app.invitations import router as invitations_router
from app.invite_links import router as invite_links_router
from app.people import router as people_router
from app.play import router as play_router
from app.points import router as points_router
from app.record import router as record_router

# Create any tables that don't exist yet
Base.metadata.create_all(bind=engine)

# Add columns that were introduced after a table was first created.
# Each line is safe to run again and again.
UPGRADES = [
    "ALTER TABLE challenges ADD COLUMN IF NOT EXISTS started_at TIMESTAMP WITH TIME ZONE",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS display_name VARCHAR(60) NOT NULL DEFAULT ''",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS headline VARCHAR(120) NOT NULL DEFAULT ''",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS bio VARCHAR(500) NOT NULL DEFAULT ''",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS interests JSON NOT NULL DEFAULT '[]'",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS last_seen_at TIMESTAMP WITH TIME ZONE",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS avatar BYTEA",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS has_avatar BOOLEAN NOT NULL DEFAULT false",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS avatar_version INTEGER NOT NULL DEFAULT 0",
    "ALTER TABLE challenges ADD COLUMN IF NOT EXISTS field VARCHAR(30) NOT NULL DEFAULT ''",
    "ALTER TABLE challenges ADD COLUMN IF NOT EXISTS source VARCHAR(20) NOT NULL DEFAULT 'topic'",
    "ALTER TABLE challenges ADD COLUMN IF NOT EXISTS gives_points BOOLEAN",
    "ALTER TABLE challenges ADD COLUMN IF NOT EXISTS points_note VARCHAR(200) NOT NULL DEFAULT ''",
    "ALTER TABLE challenges ADD COLUMN IF NOT EXISTS settled_at TIMESTAMP WITH TIME ZONE",
    "ALTER TABLE challenges ADD COLUMN IF NOT EXISTS fits_field BOOLEAN NOT NULL DEFAULT true",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS field VARCHAR(30) NOT NULL DEFAULT ''",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS field_other VARCHAR(60) NOT NULL DEFAULT ''",
    "ALTER TABLE challenges ADD COLUMN IF NOT EXISTS level INTEGER NOT NULL DEFAULT 0",
    "ALTER TABLE challenges ADD COLUMN IF NOT EXISTS planned_count INTEGER NOT NULL DEFAULT 0",
    "ALTER TABLE questions ADD COLUMN IF NOT EXISTS answer VARCHAR(80) NOT NULL DEFAULT ''",
    "ALTER TABLE questions ADD COLUMN IF NOT EXISTS bank_key VARCHAR(80) NOT NULL DEFAULT ''",
    "ALTER TABLE questions ALTER COLUMN correct_index DROP NOT NULL",
    "ALTER TABLE answers ADD COLUMN IF NOT EXISTS typed VARCHAR(40) NOT NULL DEFAULT ''",
    "ALTER TABLE answers ALTER COLUMN chosen_index DROP NOT NULL",
    "ALTER TABLE questions ADD COLUMN IF NOT EXISTS seconds INTEGER NOT NULL DEFAULT 0",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS invite_code VARCHAR(20)",
    "CREATE UNIQUE INDEX IF NOT EXISTS ix_users_invite_code ON users (invite_code)",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS invited_by_id UUID REFERENCES users (id) ON DELETE SET NULL",
    "CREATE INDEX IF NOT EXISTS ix_users_invited_by_id ON users (invited_by_id)",
    "ALTER TABLE questions ADD COLUMN IF NOT EXISTS drawing JSON",
]
with engine.begin() as connection:
    for upgrade in UPGRADES:
        connection.execute(text(upgrade))

# Put every recipe in the question bank, so players have something to play from the first minute
with SessionLocal() as session:
    add_recipes(session)
# Does nothing unless BANK_DAILY_REQUESTS is set in api/.env
start_in_background()

# When the website has another address than the API, like on your own computer, the browser only lets it in
# if we name it here. Online they share one address, so WEB_ORIGIN is empty there.
WEB_ORIGIN = os.getenv("WEB_ORIGIN", "http://localhost:3000").rstrip("/")
# /docs lists everything the API can do. It's handy on your own computer, and nobody needs it online.
HIDDEN = {} if WEB_ORIGIN else {"docs_url": None, "redoc_url": None, "openapi_url": None}

app = FastAPI(title="Xpertia API", **HIDDEN)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[WEB_ORIGIN] if WEB_ORIGIN else [],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(challenges_router)
app.include_router(invitations_router)
app.include_router(invite_links_router)
app.include_router(people_router)
app.include_router(play_router)
app.include_router(points_router)
app.include_router(record_router)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/db-check")
def db_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"database": "connected"}
