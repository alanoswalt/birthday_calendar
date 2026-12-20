"""Smoke tests for the Tkinter BirthdayCalendarApp UI."""

from datetime import date, timedelta
import tkinter as tk

import pytest

from database import EventsDatabase
from ui import BirthdayCalendarApp


@pytest.fixture(scope="module")
def tk_root():
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Tkinter display not available: {exc}")
    root.withdraw()
    yield root
    try:
        root.destroy()
    except tk.TclError:
        pass


def test_ui_spotlight_modal_add_edit_filter_and_theme(tmp_path, tk_root):
    db = EventsDatabase(db_path=tmp_path / "ui_test.db")
    app = BirthdayCalendarApp(database=db, root=tk_root)

    # Empty state spotlight
    assert app.spotlight_today_title.cget("text") == "Nothing today"
    assert app.edit_button.cget("state") == "disabled"
    assert app.delete_button.cget("state") == "disabled"
    assert app.delete_button.cget("bg") == app.colors["surface_elevated"]

    # Open Add modal dialog and create an entry
    dialog = app._open_editor_dialog()
    assert dialog.winfo_exists()
    app.name_var.set("Elena")
    app.category_var.set("Birthday")
    app.day_var.set("29")
    app.month_var.set("02 - Feb")
    app.unknown_year_var.set(True)
    app.notes_var.set("Leap year friend")
    app._save_from_dialog()

    assert app.editor_dialog is None
    rows = app.events_table.get_children()
    assert len(rows) == 1
    assert app.edit_button.cget("state") == "normal"
    assert app.delete_button.cget("state") == "normal"
    assert app.delete_button.cget("bg") == app.colors["danger"]

    # Add a celebration happening today to verify Today spotlight card
    today = date.today()
    db.add_event("Alex", f"1996-{today.month:02d}-{today.day:02d}", "Birthday", "Milestone")
    app.refresh_events()
    assert app.spotlight_today_title.cget("text") == "Alex"
    assert "Turns" in app.spotlight_today_sub.cget("text")

    # Select Elena and pump Tk event loop to ensure <<TreeviewSelect>> does not recurse
    app.events_table.selection_set(rows[0])
    tk_root.update()
    assert app.selected_event_id == int(rows[0])
    assert "Leap year friend" in app.detail_bar_label.cget("text")

    edit_dialog = app._open_editor_dialog(int(rows[0]))
    assert edit_dialog.winfo_exists()
    assert app.unknown_year_var.get() is True
    app.notes_var.set("Updated note")
    app._save_from_dialog()
    assert db.get_event(int(rows[0]))["notes"] == "Updated note"

    # Search filtering
    app.search_var.set("nomatch")
    assert len(app.events_table.get_children()) == 0
    app.search_var.set("elena")
    assert len(app.events_table.get_children()) == 1
    app._reset_filters()
    assert len(app.events_table.get_children()) == 2

    # Theme toggle preserves table state
    assert app.theme_name == "light"
    app._toggle_theme()
    assert app.theme_name == "dark"
    assert len(app.events_table.get_children()) == 2


def test_ui_timeframe_chips_sorting_and_calendar_view(tmp_path, tk_root):
    db = EventsDatabase(db_path=tmp_path / "ui_calendar_test.db")
    today = date.today()
    in_three_days = today + timedelta(days=3)
    in_sixty_days = today + timedelta(days=60)

    db.add_event("Zoe", f"1998-{in_three_days.month:02d}-{in_three_days.day:02d}", "Birthday", "")
    db.add_event("Aaron", f"2010-{in_sixty_days.month:02d}-{in_sixty_days.day:02d}", "Anniversary", "")

    app = BirthdayCalendarApp(database=db, root=tk_root)
    # Default sort is days_left ascending -> Zoe first
    rows = app.events_table.get_children()
    assert len(rows) == 2
    assert app.events_table.item(rows[0], "values")[0] == "Zoe"

    # Sort by name ascending -> Aaron first
    app._sort_by_column("name")
    rows = app.events_table.get_children()
    assert app.events_table.item(rows[0], "values")[0] == "Aaron"

    # Timeframe chip: Next 7 Days keeps only Zoe
    app._set_timeframe("week")
    rows = app.events_table.get_children()
    assert len(rows) == 1
    assert app.events_table.item(rows[0], "values")[0] == "Zoe"

    # Switch to Month Grid and navigate months
    app._set_timeframe("all")
    app._set_view("calendar")
    assert app.calendar_month_label.cget("text") == today.strftime("%B %Y")
    # 7 weekday headers + 42 day cells = 49 children
    assert len(app.calendar_grid_frame.winfo_children()) == 49

    app._shift_calendar_month(1)
    expected_next = (today.replace(day=1) + timedelta(days=32)).strftime("%B %Y")
    assert app.calendar_month_label.cget("text") == expected_next
    app._jump_calendar_today()
    assert app.calendar_month_label.cget("text") == today.strftime("%B %Y")


def test_ui_next_milestone_filtering_and_formatting(tmp_path, tk_root):
    db = EventsDatabase(db_path=tmp_path / "ui_milestone_test.db")
    today = date.today()
    in_two_days = today + timedelta(days=2)
    in_ten_days = today + timedelta(days=10)

    # Non-milestone age (23) and "Other" category (multiple of 5) should be ignored
    db.add_event("Sam", f"{in_two_days.year - 23}-{in_two_days.month:02d}-{in_two_days.day:02d}", "Birthday", "")
    db.add_event("Passport", f"{in_two_days.year - 10}-{in_two_days.month:02d}-{in_two_days.day:02d}", "Other", "")

    app = BirthdayCalendarApp(database=db, root=tk_root)
    assert app.spotlight_milestone_title.cget("text") == "No milestone upcoming"

    # Add a 10th anniversary -> should appear with ordinal anniversary formatting
    db.add_event("Parents", f"{in_ten_days.year - 10}-{in_ten_days.month:02d}-{in_ten_days.day:02d}", "Anniversary", "")
    app.refresh_events()
    assert app.spotlight_milestone_title.cget("text") == "Parents (10th anniversary)"

    # Add a closer 21st birthday -> should become the next milestone
    db.add_event("Erick", f"{in_two_days.year - 21}-{in_two_days.month:02d}-{in_two_days.day:02d}", "Birthday", "")
    app.refresh_events()
    assert app.spotlight_milestone_title.cget("text") == "Erick turns 21"
