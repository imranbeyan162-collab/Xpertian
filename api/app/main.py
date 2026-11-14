# api/app/main.py
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth import router as auth_router
from app.challenges import router as challenges_router
from app.database import Base, engine, get_db
from app.play import router as play_router

# Create any tables that don't exist yet
Base.metadata.create_all(bind=engine)

# Add columns that were introduced after a table was first created.
# Each line is safe to run again and again.
with engine.begin() as connection:
    connection.execute(
        text("ALTER TABLE challenges ADD COLUMN IF NOT EXISTS started_at TIMESTAMP WITH TIME ZONE")
    )

app = FastAPI(title="Arena API")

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
app.include_router(play_router)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/db-check")
def db_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"database": "connected"}