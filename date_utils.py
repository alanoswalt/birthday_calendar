"""Date parsing, countdown, age, and leap-year utilities."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

# Leap-year sentinel used when an event's birth/origin year is unknown.
# Using a leap year (0004 AD) ensures Feb 29 dates remain valid ISO YYYY-MM-DD strings.
UNKNOWN_YEAR = 4

MONTH_NAMES = (
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
)


@dataclass(frozen=True)
class EventDateInfo:
    """Computed schedule details for a recurring event relative to a reference date."""

    stored_date: str
    month: int
    day: int
    year: int | None
    next_occurrence: date
    days_remaining: int
    turning_age: int | None
    display_date: str
    countdown_label: str


def build_stored_date(year: int | None, month: int, day: int, unknown_year: bool = False) -> str:
    """Validate calendar fields and return a standardized YYYY-MM-DD string."""
    effective_year = UNKNOWN_YEAR if unknown_year or year is None else int(year)
    if effective_year < 1 or effective_year > 9999:
        raise ValueError("Year must be between 1 and 9999.")
    if not unknown_year and effective_year == UNKNOWN_YEAR:
        raise ValueError("Please enter a valid year or select Unknown Year.")

    try:
        parsed = date(effective_year, int(month), int(day))
    except ValueError as exc:
        raise ValueError("Invalid calendar date (check month and day).") from exc

    return parsed.isoformat()


def parse_stored_date(date_str: str) -> tuple[int | None, int, int]:
    """Parse a stored YYYY-MM-DD string into (year_or_none, month, day)."""
    try:
        parsed = date.fromisoformat(date_str.strip())
    except ValueError as exc:
        raise ValueError(f"Invalid stored date '{date_str}'. Expected YYYY-MM-DD.") from exc

    year = None if parsed.year == UNKNOWN_YEAR else parsed.year
    return year, parsed.month, parsed.day


def _occurrence_in_year(month: int, day: int, target_year: int) -> date:
    """Return the occurrence date in target_year, observing Feb 29 on Feb 28 in non-leap years."""
    try:
        return date(target_year, month, day)
    except ValueError:
        if month == 2 and day == 29:
            return date(target_year, 2, 28)
        raise


def get_next_occurrence(date_str: str, reference_date: date | None = None) -> date:
    """Return the next occurrence date on or after reference_date."""
    today = reference_date or date.today()
    _year, month, day = parse_stored_date(date_str)

    candidate = _occurrence_in_year(month, day, today.year)
    if candidate < today:
        candidate = _occurrence_in_year(month, day, today.year + 1)
    return candidate


def occurs_on_date(date_str: str, target_date: date) -> bool:
    """Return True if the recurring date falls on target_date (respecting Feb 29 -> Feb 28)."""
    _year, month, day = parse_stored_date(date_str)
    return _occurrence_in_year(month, day, target_date.year) == target_date


def calculate_event_info(date_str: str, reference_date: date | None = None) -> EventDateInfo:
    """Calculate countdown, next occurrence, and turning age for a stored YYYY-MM-DD date."""
    today = reference_date or date.today()
    year, month, day = parse_stored_date(date_str)
    next_occ = get_next_occurrence(date_str, reference_date=today)
    days_remaining = (next_occ - today).days

    turning_age: int | None = None
    if year is not None:
        age = next_occ.year - year
        if age >= 0:
            turning_age = age

    month_label = MONTH_NAMES[month - 1]
    if year is None:
        display_date = f"{day:02d} {month_label} (No year)"
    else:
        display_date = f"{day:02d}/{month:02d}/{year:04d}"

    if days_remaining == 0:
        countdown_label = "Today!"
    elif days_remaining == 1:
        countdown_label = "Tomorrow"
    else:
        countdown_label = f"{days_remaining} days"

    return EventDateInfo(
        stored_date=date_str,
        month=month,
        day=day,
        year=year,
        next_occurrence=next_occ,
        days_remaining=days_remaining,
        turning_age=turning_age,
        display_date=display_date,
        countdown_label=countdown_label,
    )
