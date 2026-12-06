"""Tests for SQLite event CRUD and search/filter queries."""

import pytest

from database import EventsDatabase


@pytest.fixture
def db(tmp_path):
    return EventsDatabase(db_path=tmp_path / "test_birthdays.db")


def test_add_get_update_delete_event(db):
    event_id = db.add_event("Maria Lopez", "1995-05-14", "Birthday", "Likes coffee")
    record = db.get_event(event_id)
    assert record is not None
    assert record["name"] == "Maria Lopez"
    assert record["event_date"] == "1995-05-14"
    assert record["category"] == "Birthday"
    assert record["notes"] == "Likes coffee"

    db.update_event(event_id, "Maria G.", "0004-05-14", "Anniversary", "Updated note")
    updated = db.get_event(event_id)
    assert updated["name"] == "Maria G."
    assert updated["event_date"] == "0004-05-14"
    assert updated["category"] == "Anniversary"
    assert updated["notes"] == "Updated note"

    db.delete_event(event_id)
    assert db.get_event(event_id) is None


def test_list_events_search_and_category_filter(db):
    db.add_event("Alice", "1992-03-10", "Birthday", "Sister")
    db.add_event("Bob", "2018-08-22", "Anniversary", "Work")
    db.add_event("Charlie", "0004-11-01", "Other", "Passport renewal")

    assert len(db.list_events()) == 3
    assert [r["name"] for r in db.list_events(search_query="lic")] == ["Alice"]
    assert [r["name"] for r in db.list_events(search_query="passport")] == ["Charlie"]
    assert [r["name"] for r in db.list_events(category_filter="Anniversary")] == ["Bob"]
    assert db.list_events(search_query="Bob", category_filter="Birthday") == []


def test_validation_errors(db):
    with pytest.raises(ValueError):
        db.add_event("   ", "2000-01-01", "Birthday")

    with pytest.raises(ValueError):
        db.add_event("Alex", "2000-99-99", "Birthday")

    with pytest.raises(ValueError):
        db.delete_event(9999)
