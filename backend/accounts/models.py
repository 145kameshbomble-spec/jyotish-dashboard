"""Database models and session handling.

SQLite by default so the app runs with no infrastructure; set DATABASE_URL to a
PostgreSQL URL in production (see docker-compose.yml and docs/DEPLOY.md). Tables are
created on first use - the schema is small enough that a migration tool would be more
ceremony than it is worth at this stage, and docs/DEPLOY.md says so explicitly.
"""
from __future__ import annotations

import os
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import DateTime, ForeignKey, String, Text, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship

from .crypto import decrypt, encrypt

MAGIC_LINK_TTL_MINUTES = 15
SESSION_TTL_DAYS = 30


def database_url() -> str:
    return os.environ.get("DATABASE_URL", "sqlite:///./backend/data/accounts.db")


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    profiles: Mapped[list["Profile"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    sessions: Mapped[list["UserSession"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class Profile(Base):
    """A saved family profile. Every birth-data field is stored encrypted."""
    __tablename__ = "profiles"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    label: Mapped[str] = mapped_column(String(120))
    relationship_label: Mapped[str | None] = mapped_column(String(60), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    name_encrypted: Mapped[str] = mapped_column(Text)
    date_of_birth_encrypted: Mapped[str] = mapped_column(Text)
    time_of_birth_encrypted: Mapped[str] = mapped_column(Text)
    latitude_encrypted: Mapped[str] = mapped_column(Text)
    longitude_encrypted: Mapped[str] = mapped_column(Text)
    timezone_encrypted: Mapped[str] = mapped_column(Text)
    place_name_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)

    user: Mapped[User] = relationship(back_populates="profiles")

    ENCRYPTED_FIELDS = ("name", "date_of_birth", "time_of_birth", "latitude", "longitude", "timezone", "place_name")

    @classmethod
    def from_birth_data(cls, user_id: int, label: str, relationship_label: str | None, data: dict) -> "Profile":
        return cls(
            user_id=user_id, label=label, relationship_label=relationship_label,
            name_encrypted=encrypt(str(data["name"])),
            date_of_birth_encrypted=encrypt(str(data["date_of_birth"])),
            time_of_birth_encrypted=encrypt(str(data["time_of_birth"])),
            latitude_encrypted=encrypt(str(data["latitude"])),
            longitude_encrypted=encrypt(str(data["longitude"])),
            timezone_encrypted=encrypt(str(data.get("timezone") or "")),
            place_name_encrypted=encrypt(str(data["place_name"])) if data.get("place_name") else None,
        )

    def to_birth_data(self) -> dict:
        return {
            "name": decrypt(self.name_encrypted),
            "date_of_birth": decrypt(self.date_of_birth_encrypted),
            "time_of_birth": decrypt(self.time_of_birth_encrypted),
            "latitude": float(decrypt(self.latitude_encrypted)),
            "longitude": float(decrypt(self.longitude_encrypted)),
            "timezone": decrypt(self.timezone_encrypted) or None,
            "place_name": decrypt(self.place_name_encrypted) if self.place_name_encrypted else None,
        }

    def to_api(self) -> dict:
        return {
            "id": self.id, "label": self.label, "relationship": self.relationship_label,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "birth_data": self.to_birth_data(),
        }


class MagicLink(Base):
    __tablename__ = "magic_links"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(320), index=True)
    token_hash: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class UserSession(Base):
    __tablename__ = "user_sessions"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    user: Mapped[User] = relationship(back_populates="sessions")


_engine = None


def get_engine():
    global _engine
    if _engine is None:
        url = database_url()
        connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
        _engine = create_engine(url, connect_args=connect_args, future=True)
        Base.metadata.create_all(_engine)
    return _engine


def get_session() -> Session:
    return Session(get_engine(), future=True)


def reset_engine_for_tests() -> None:
    """Tests point DATABASE_URL at a temporary file and need the engine rebuilt."""
    global _engine
    if _engine is not None:
        _engine.dispose()
    _engine = None


def new_token() -> tuple[str, str]:
    """Returns (token_for_the_user, hash_to_store). Only the hash is ever persisted, so
    a database leak does not hand out working sign-in links or sessions."""
    import hashlib
    token = secrets.token_urlsafe(32)
    return token, hashlib.sha256(token.encode()).hexdigest()


def hash_token(token: str) -> str:
    import hashlib
    return hashlib.sha256(token.encode()).hexdigest()


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def magic_link_expiry() -> datetime:
    return utc_now() + timedelta(minutes=MAGIC_LINK_TTL_MINUTES)


def session_expiry() -> datetime:
    return utc_now() + timedelta(days=SESSION_TTL_DAYS)


def user_for_session(session: Session, token: str) -> User | None:
    if not token:
        return None
    record = session.scalar(select(UserSession).where(UserSession.token_hash == hash_token(token)))
    if record is None:
        return None
    expires = record.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if expires < utc_now():
        return None
    return record.user
