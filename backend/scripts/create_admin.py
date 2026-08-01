"""Create or update a demo admin (super_admin) user — idempotent.

Usage:
    cd backend
    python scripts/create_admin.py [email] [password]

Defaults:
    email:    admin@aerotwin.ai
    password: AeroTwin@2026!

Requires a running database (postgres). Safe to re-run: updates the
existing user in place instead of duplicating it.
"""

from __future__ import annotations

import asyncio
import sys

from sqlalchemy import select

from app.auth.password import hash_password
from app.config import get_settings
from app.database import async_session_factory, create_engine_pool, dispose_engine
from app.models.user import User

DEFAULT_EMAIL = "admin@aerotwin.ai"
DEFAULT_PASSWORD = "AeroTwin@2026!"

EMAIL_ARG_INDEX = 1
PASSWORD_ARG_INDEX = 2


async def _main(email: str, password: str) -> None:
    settings = get_settings()
    create_engine_pool(settings)

    db = await async_session_factory()
    async with db:
        existing = (
            await db.execute(select(User).where(User.email == email))
        ).scalar_one_or_none()

        if existing is not None:
            existing.password_hash = hash_password(password)
            existing.role = "super_admin"
            existing.is_active = True
            existing.is_email_verified = True
            print(f"Updated existing user: {email} -> super_admin")
        else:
            db.add(
                User(
                    email=email,
                    display_name="AeroTwin Demo Admin",
                    password_hash=hash_password(password),
                    role="super_admin",
                    is_active=True,
                    is_email_verified=True,
                )
            )
            print(f"Created user: {email} -> super_admin")

        await db.commit()

    await dispose_engine()
    print("Done. Login on the frontend with the credentials above.")


def main() -> None:
    email = sys.argv[EMAIL_ARG_INDEX] if len(sys.argv) > EMAIL_ARG_INDEX else DEFAULT_EMAIL
    password = (
        sys.argv[PASSWORD_ARG_INDEX] if len(sys.argv) > PASSWORD_ARG_INDEX else DEFAULT_PASSWORD
    )
    asyncio.run(_main(email, password))

if __name__ == "__main__":
    main()
