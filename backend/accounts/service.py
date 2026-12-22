"""Account operations: request/verify a magic link, manage profiles, export and delete.

Email delivery is pluggable. With SMTP_HOST set the link is mailed; without it the link
is logged and returned to the caller in development only, so the flow is testable
without a mail provider. `delivery` in the response says which happened, so nobody has
to guess whether an email actually went out.
"""
from __future__ import annotations

import logging
import os
import smtplib
from email.message import EmailMessage

from sqlalchemy import delete as sql_delete
from sqlalchemy import select

from .models import (
    MagicLink, Profile, User, UserSession, get_session, hash_token, magic_link_expiry,
    new_token, session_expiry, utc_now,
)

logger = logging.getLogger("jyotish.accounts")

MAX_PROFILES_PER_USER = 25


def _app_base_url() -> str:
    return os.environ.get("APP_BASE_URL", "http://localhost:3000")


def _is_development() -> bool:
    return os.environ.get("ENVIRONMENT", "development").lower() != "production"


def accounts_enabled() -> bool:
    """Whether the sign-in and saved-profile endpoints are served at all.

    **Defaults to off.** `ENVIRONMENT` defaults to "development", and in development the
    magic-link response hands back a working sign-in link as a convenience. A deployment
    that merely forgot to set `ENVIRONMENT=production` therefore gave a valid token to
    anyone who asked, for any address - which is exactly what the first public deploy of
    this app did. Defaulting the whole feature to off means a forgotten variable makes
    accounts unavailable rather than insecure.

    Switching it on is deliberate, and also needs a database that survives a restart, an
    `ENCRYPTION_KEY`, SMTP, and `ENVIRONMENT=production`.
    """
    return os.environ.get("ACCOUNTS_ENABLED", "false").strip().lower() in ("1", "true", "yes")


def dev_magic_links_are_exposed() -> bool:
    """True when a working sign-in link is handed back over the API - only ever
    acceptable on a developer's own machine."""
    return accounts_enabled() and _is_development()


def _send_magic_link_email(email: str, link: str) -> str:
    host = os.environ.get("SMTP_HOST")
    if not host:
        logger.info("Magic link for %s (no SMTP configured): %s", email, link)
        return "logged"

    message = EmailMessage()
    message["Subject"] = "Your Jyotish Dashboard sign-in link"
    message["From"] = os.environ.get("SMTP_FROM", "no-reply@localhost")
    message["To"] = email
    message.set_content(
        f"Use this link to sign in. It expires in 15 minutes and works once.\n\n{link}\n\n"
        "If you did not ask for this, you can ignore this email."
    )
    with smtplib.SMTP(host, int(os.environ.get("SMTP_PORT", "587"))) as smtp:
        smtp.starttls()
        if os.environ.get("SMTP_USERNAME"):
            smtp.login(os.environ["SMTP_USERNAME"], os.environ.get("SMTP_PASSWORD", ""))
        smtp.send_message(message)
    return "emailed"


def request_magic_link(email: str) -> dict:
    email = email.strip().lower()
    if "@" not in email:
        raise ValueError("A valid email address is required")

    token, token_hash = new_token()
    with get_session() as session:
        session.add(MagicLink(email=email, token_hash=token_hash, expires_at=magic_link_expiry()))
        session.commit()

    link = f"{_app_base_url()}/?magic_token={token}"
    delivery = _send_magic_link_email(email, link)

    result = {
        "requested": True,
        "delivery": delivery,
        "expires_in_minutes": 15,
        "message_en": "If that address can receive mail, a sign-in link is on its way. It expires in 15 minutes.",
        "message_hi": "यदि वह पता मेल प्राप्त कर सकता है, तो साइन-इन लिंक भेजा जा रहा है। यह 15 मिनट में समाप्त हो जाएगा।",
    }
    # Returning the link is a development convenience only; never in production.
    if delivery == "logged" and _is_development():
        result["development_link"] = link
    return result


def verify_magic_link(token: str) -> dict:
    token_hash = hash_token(token)
    with get_session() as session:
        record = session.scalar(select(MagicLink).where(MagicLink.token_hash == token_hash))
        if record is None:
            raise ValueError("This sign-in link is not valid")
        expires = record.expires_at
        if expires.tzinfo is None:
            from datetime import timezone as _tz
            expires = expires.replace(tzinfo=_tz.utc)
        if record.used_at is not None:
            raise ValueError("This sign-in link has already been used")
        if expires < utc_now():
            raise ValueError("This sign-in link has expired")

        record.used_at = utc_now()
        user = session.scalar(select(User).where(User.email == record.email))
        if user is None:
            user = User(email=record.email)
            session.add(user)
            session.flush()

        session_token, session_hash = new_token()
        session.add(UserSession(user_id=user.id, token_hash=session_hash, expires_at=session_expiry()))
        session.commit()
        return {"session_token": session_token, "email": user.email, "user_id": user.id}


def sign_out(session_token: str) -> dict:
    with get_session() as session:
        session.execute(sql_delete(UserSession).where(UserSession.token_hash == hash_token(session_token)))
        session.commit()
    return {"signed_out": True}


def list_profiles(user: User) -> list[dict]:
    with get_session() as session:
        rows = session.scalars(select(Profile).where(Profile.user_id == user.id).order_by(Profile.id)).all()
        return [row.to_api() for row in rows]


def save_profile(user: User, label: str, relationship_label: str | None, birth_data: dict) -> dict:
    with get_session() as session:
        existing = session.scalars(select(Profile).where(Profile.user_id == user.id)).all()
        if len(existing) >= MAX_PROFILES_PER_USER:
            raise ValueError(f"A maximum of {MAX_PROFILES_PER_USER} saved profiles is supported")
        profile = Profile.from_birth_data(user.id, label, relationship_label, birth_data)
        session.add(profile)
        session.commit()
        session.refresh(profile)
        return profile.to_api()


def delete_profile(user: User, profile_id: int) -> dict:
    with get_session() as session:
        profile = session.scalar(
            select(Profile).where(Profile.id == profile_id, Profile.user_id == user.id)
        )
        if profile is None:
            raise ValueError("No such profile")
        session.delete(profile)
        session.commit()
    return {"deleted": True, "profile_id": profile_id}


def export_everything(user: User) -> dict:
    """Everything held about this account, decrypted, in plain JSON."""
    with get_session() as session:
        profiles = session.scalars(select(Profile).where(Profile.user_id == user.id).order_by(Profile.id)).all()
        return {
            "export_version": 1,
            "exported_at": utc_now().isoformat(),
            "account": {"email": user.email, "created_at": user.created_at.isoformat() if user.created_at else None},
            "profiles": [profile.to_api() for profile in profiles],
            "note_en": "This is everything this account holds. Nothing else about you is stored server-side.",
            "note_hi": "यह सब कुछ है जो इस खाते में रखा गया है। आपके बारे में सर्वर पर इसके अतिरिक्त कुछ संग्रहीत नहीं है।",
        }


def delete_everything(user: User) -> dict:
    """One-click delete: the user row, every profile, every session, and any outstanding
    magic links for the address. Cascades handle profiles and sessions."""
    email = user.email
    with get_session() as session:
        session.execute(sql_delete(MagicLink).where(MagicLink.email == email))
        row = session.get(User, user.id)
        if row is not None:
            session.delete(row)
        session.commit()
    return {
        "deleted": True,
        "message_en": "Your account, every saved profile and every session have been deleted. Nothing is retained.",
        "message_hi": "आपका खाता, प्रत्येक सहेजा गया प्रोफ़ाइल और प्रत्येक सत्र हटा दिया गया है। कुछ भी संग्रहीत नहीं रखा गया है।",
    }
