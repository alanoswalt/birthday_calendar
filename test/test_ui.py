"""Smoke tests for the Tkinter BirthdayCalendarApp UI."""

from datetime import date, timedelta
import tkinter as tk

import pytest

from database import EventsDatabase
from ui import BirthdayCalendarApp


def test_ui_spotlight_modal_add_edit_filter_and_theme(tmp_path):
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Tkinter display not available: {exc}")

    root.withdraw()
    db = EventsDatabase(db_path=tmp_path / "ui_test.db")
    app = BirthdayCalendarApp(database=db, root=root)

    try:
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
        root.update()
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
    finally:
        root.destroy()


def test_ui_timeframe_chips_sorting_and_calendar_view(tmp_path):
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Tkinter display not available: {exc}")

    root.withdraw()
    db = EventsDatabase(db_path=tmp_path / "ui_calendar_test.db")
    today = date.today()
    in_three_days = today + timedelta(days=3)
    in_sixty_days = today + timedelta(days=60)

    db.add_event("Zoe", f"1998-{in_three_days.month:02d}-{in_three_days.day:02d}", "Birthday", "")
    db.add_event("Aaron", f"2010-{in_sixty_days.month:02d}-{in_sixty_days.day:02d}", "Anniversary", "")

    app = BirthdayCalendarApp(database=db, root=root)
    try:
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
    finally:
        root.destroy()
