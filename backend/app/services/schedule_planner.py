"""Schedule planning — computes next-run timestamps for recurring reports."""

from datetime import UTC, datetime, timedelta


def compute_next_run(cadence: str, now: datetime | None = None) -> datetime:
    """Compute the next run time for a report cadence.

    Cadences: daily, weekly (Monday), monthly (1st), quarterly (quarter start),
    yearly (Jan 1). Returns a UTC datetime.
    """
    now = now or datetime.now(UTC)
    now = now if now.tzinfo else now.replace(tzinfo=UTC)

    cadence = cadence.lower()
    if cadence == "daily":
        return (now + timedelta(days=1)).replace(hour=6, minute=0, second=0, microsecond=0)
    if cadence == "weekly":
        days_ahead = 7 - now.weekday()
        return (now + timedelta(days=days_ahead)).replace(hour=6, minute=0, second=0, microsecond=0)
    if cadence == "monthly":
        if now.month == 12:
            return now.replace(year=now.year + 1, month=1, day=1, hour=6, minute=0, second=0, microsecond=0)
        return now.replace(month=now.month + 1, day=1, hour=6, minute=0, second=0, microsecond=0)
    if cadence == "quarterly":
        quarter_start_month = ((now.month - 1) // 3) * 3 + 1 + 3
        if quarter_start_month > 12:
            return now.replace(year=now.year + 1, month=1, day=1, hour=6, minute=0, second=0, microsecond=0)
        return now.replace(month=quarter_start_month, day=1, hour=6, minute=0, second=0, microsecond=0)
    if cadence == "yearly":
        return now.replace(year=now.year + 1, month=1, day=1, hour=6, minute=0, second=0, microsecond=0)
    return now + timedelta(days=7)


def period_for_cadence(cadence: str, now: datetime | None = None) -> tuple[datetime, datetime]:
    """Return (period_start, period_end) for the period covered by a cadence."""
    now = now or datetime.now(UTC)
    cadence = cadence.lower()
    if cadence == "daily":
        return now.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=1), now
    if cadence == "weekly":
        monday = now - timedelta(days=now.weekday())
        return monday.replace(hour=0, minute=0, second=0, microsecond=0), now
    if cadence == "monthly":
        return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0), now
    if cadence == "quarterly":
        q_start_month = ((now.month - 1) // 3) * 3 + 1
        return now.replace(month=q_start_month, day=1, hour=0, minute=0, second=0, microsecond=0), now
    if cadence == "yearly":
        return now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0), now
    return now - timedelta(days=30), now
