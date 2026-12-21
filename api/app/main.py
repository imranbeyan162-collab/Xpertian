# api/app/main.py
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth import router as auth_router
from app.challenges import router as challenges_router
from app.database import Base, engine, get_db
from app.invitations import router as invitations_router
from app.people import router as people_router
from app.play import router as play_router
from app.points import router as points_router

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
]
with engine.begin() as connection:
    for upgrade in UPGRADES:
        connection.execute(text(upgrade))

app = FastAPI(title="Xpertia API")

# Only our own website is allowed to talk to this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(challenges_router)
app.include_router(invitations_router)
app.include_router(people_router)
app.include_router(play_router)
app.include_router(points_router)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/db-check")
def db_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"database": "connected"}
