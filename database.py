from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv
import os

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL is not set. FinPay requires PostgreSQL — set DATABASE_URL "
        "to a postgresql:// connection string (Render Internal URL in production, "
        "local Postgres instance or the Render External URL for development). "
        "See .env.example."
    )

# Render PostgreSQL still emits the legacy `postgres://` scheme on some plans;
# SQLAlchemy 1.4+ rejects it. Normalise to `postgresql://`.
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

if not DATABASE_URL.startswith("postgresql://"):
    raise RuntimeError(
        f"DATABASE_URL must start with postgresql:// (got: {DATABASE_URL.split('://')[0]}://...). "
        "FinPay no longer supports SQLite — see commit history."
    )

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
