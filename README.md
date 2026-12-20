# Birthday Calendar

A lightweight Windows desktop application built with Python, `tkinter` / `tkinter.ttk`, and `sqlite3` to record and quickly look up birthdays, anniversaries, and other important recurring dates.

## Features

- **Add, edit, and delete dates** with Name, Date (`YYYY-MM-DD`), Category (`Birthday`, `Anniversary`, `Other`), and Notes.
- **Soonest-first dashboard** sorted automatically by days remaining until the next occurrence.
- **Turning age calculation** when a birth/origin year is provided, plus an **Unknown year** option (stored with sentinel year `0004`) for month/day-only entries.
- **Leap-year safe** handling for February 29 (observed on February 28 in non-leap years).
- **Live search and category filtering** across names, categories, and notes.
- **Windows high-DPI awareness** via `SetProcessDpiAwareness`.

## Run the application

No external packages are required to run the desktop app (Python standard library only):

```powershell
python main.py
```

When running from source, the SQLite database is created at `data/birthdays.db` (ignored by Git). When packaged with PyInstaller (`sys.frozen`), data is stored in `%LOCALAPPDATA%\BirthdayCalendar\birthdays.db`.

## Run tests

```powershell
python -m pytest -q
```
