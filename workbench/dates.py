"""Date helpers. Standard library only."""
from __future__ import annotations

import calendar
import datetime as _dt

Date = _dt.date


def parse(value: str | Date | None) -> Date | None:
    """Parse an ISO date (YYYY-MM-DD). Empty values return None."""
    if value is None or isinstance(value, Date):
        return value
    value = str(value).strip()
    if not value:
        return None
    return _dt.date.fromisoformat(value)


def add_months(d: Date, months: int) -> Date:
    """Add calendar months, clamping to the last day of a shorter month.

    add_months(2024-01-31, 1) -> 2024-02-29.
    """
    total = d.month - 1 + months
    year = d.year + total // 12
    month = total % 12 + 1
    day = min(d.day, calendar.monthrange(year, month)[1])
    return _dt.date(year, month, day)


def add_years(d: Date, years: int) -> Date:
    return add_months(d, 12 * years)


def is_weekend(d: Date) -> bool:
    return d.weekday() >= 5


def next_business_day(d: Date) -> Date:
    """Roll a Saturday or Sunday forward to Monday.

    Public holidays are not modelled: check the office's own calendar.
    """
    while is_weekend(d):
        d += _dt.timedelta(days=1)
    return d


def fmt(d: Date | None) -> str:
    return d.isoformat() if d else ""
