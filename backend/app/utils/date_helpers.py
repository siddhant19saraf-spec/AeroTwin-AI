"""Date and time utility functions."""

from datetime import UTC, datetime, timedelta


def utcnow() -> datetime:
    """Return current UTC datetime with timezone info."""
    return datetime.now(UTC)


def utcnow_iso() -> str:
    """Return current UTC time as ISO 8601 string."""
    return utcnow().isoformat()


def to_utc(dt: datetime) -> datetime:
    """Ensure a datetime is timezone-aware in UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def days_from_now(days: int) -> datetime:
    """Return a datetime offset by `days` from now."""
    return utcnow() + timedelta(days=days)


def hours_from_now(hours: int) -> datetime:
    """Return a datetime offset by `hours` from now."""
    return utcnow() + timedelta(hours=hours)


def format_timestamp(dt: datetime) -> str:
    """Format a datetime as a human-readable string."""
    return to_utc(dt).strftime("%Y-%m-%d %H:%M:%S UTC")


def is_expired(dt: datetime) -> bool:
    """Check if a datetime is in the past."""
    return utcnow() > to_utc(dt)
