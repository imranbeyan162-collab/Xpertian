import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# Read the secret settings from the api/.env file
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is missing. Add it to the api/.env file.")

# Tell SQLAlchemy to use the modern "psycopg" driver
if DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)

# The engine is the phone line between our API and the database
# When a line is dead, notice it quickly and take another one, instead of letting a player wait for minutes:
# 5 seconds to connect, and 10 seconds for the database to confirm what we sent.
QUICK_TO_NOTICE = {"connect_timeout": 5, "keepalives_idle": 30, "tcp_user_timeout": 10_000}
engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_recycle=300, connect_args=QUICK_TO_NOTICE)
SessionLocal = sessionmaker(bind=engine, autoflush=False)


class Base(DeclarativeBase):
    """Every database table we create later will be built on this."""


def get_db():
    """Open a database conversation for one request, then close it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
