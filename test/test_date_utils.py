"""Tests for date calculations, unknown years, and Feb 29 edge cases."""

from datetime import date

import pytest

from date_utils import (
    UNKNOWN_YEAR,
    build_stored_date,
    calculate_event_info,
    get_next_occurrence,
    occurs_on_date,
    parse_stored_date,
)


def test_build_and_parse_known_year():
    stored = build_stored_date(1995, 5, 14)
    assert stored == "1995-05-14"
    assert parse_stored_date(stored) == (1995, 5, 14)


def test_build_and_parse_unknown_year_including_feb29():
    stored = build_stored_date(None, 2, 29, unknown_year=True)
    assert stored == f"{UNKNOWN_YEAR:04d}-02-29"
    assert parse_stored_date(stored) == (None, 2, 29)


def test_build_rejects_invalid_calendar_date():
    with pytest.raises(ValueError):
        build_stored_date(2025, 2, 29, unknown_year=False)

    with pytest.raises(ValueError):
        build_stored_date(2024, 4, 31, unknown_year=False)


def test_countdown_today_tomorrow_and_rollover():
    ref = date(2026, 6, 15)

    today_info = calculate_event_info("1996-06-15", reference_date=ref)
    assert today_info.days_remaining == 0
    assert today_info.countdown_label == "Today!"
    assert today_info.turning_age == 30
    assert today_info.next_occurrence == date(2026, 6, 15)
    assert today_info.display_date == "15/06/1996"

    tomorrow_info = calculate_event_info("2000-06-16", reference_date=ref)
    assert tomorrow_info.days_remaining == 1
    assert tomorrow_info.countdown_label == "Tomorrow"
    assert tomorrow_info.turning_age == 26

    passed_info = calculate_event_info("1990-01-10", reference_date=ref)
    assert passed_info.next_occurrence == date(2027, 1, 10)
    assert passed_info.turning_age == 37
    assert passed_info.days_remaining == (date(2027, 1, 10) - ref).days


def test_unknown_year_omits_age_but_computes_countdown():
    ref = date(2026, 12, 6)
    info = calculate_event_info("0004-12-20", reference_date=ref)
    assert info.year is None
    assert info.turning_age is None
    assert info.days_remaining == 14
    assert info.display_date == "20 Dec (No year)"


def test_feb29_leap_year_handling():
    # Non-leap year before Feb 28 -> observed on Feb 28
    assert get_next_occurrence("1996-02-29", date(2026, 2, 1)) == date(2026, 2, 28)
    # Non-leap year on Feb 28 -> today (0 days)
    info_non_leap = calculate_event_info("1996-02-29", date(2026, 2, 28))
    assert info_non_leap.days_remaining == 0
    assert info_non_leap.turning_age == 30
    # After Feb 28 in 2027 -> next occurrence is Feb 29 of leap year 2028
    assert get_next_occurrence("1996-02-29", date(2027, 3, 1)) == date(2028, 2, 29)
    # Leap year on Feb 29 -> exact Feb 29
    assert get_next_occurrence("1996-02-29", date(2028, 2, 29)) == date(2028, 2, 29)


def test_occurs_on_date_handles_standard_and_leap_dates():
    assert occurs_on_date("1995-05-14", date(2026, 5, 14)) is True
    assert occurs_on_date("1995-05-14", date(2026, 5, 15)) is False
    # Non-leap year observes Feb 29 on Feb 28
    assert occurs_on_date("0004-02-29", date(2026, 2, 28)) is True
    assert occurs_on_date("0004-02-29", date(2028, 2, 28)) is False
    assert occurs_on_date("0004-02-29", date(2028, 2, 29)) is True
