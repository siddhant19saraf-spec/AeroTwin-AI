"""User repository — database access for user records."""


from sqlalchemy import select

from app.models.user import User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    """Repository for User model operations."""

    def __init__(self, session) -> None:
        super().__init__(session, User)

    async def get_by_email(self, email: str) -> User | None:
        """Retrieve a user by email address.

        Args:
            email: User's email address.

        Returns:
            User instance or None if not found.
        """
        stmt = select(User).where(User.email == email)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_active_by_email(self, email: str) -> User | None:
        """Retrieve an active user by email.

        Args:
            email: User's email address.

        Returns:
            Active User instance or None.
        """
        stmt = select(User).where(User.email == email, User.is_active.is_(True))
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
