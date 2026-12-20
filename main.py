"""Entry point for the Birthday Calendar desktop application."""

from __future__ import annotations

import ctypes
import logging as log
import sys

from database import EventsDatabase, default_db_path
from ui import BirthdayCalendarApp


def enable_windows_dpi_awareness() -> None:
    """Enable sharp high-DPI rendering on Windows before creating Tk windows."""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def main() -> None:
    enable_windows_dpi_awareness()

    db_path = default_db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    log_path = db_path.parent / "birthday_calendar.log"
    log.basicConfig(
        filename=str(log_path),
        level=log.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    try:
        db = EventsDatabase(db_path=db_path)
        app = BirthdayCalendarApp(database=db)
        app.run()
    except Exception:
        log.exception("The application stopped unexpectedly")
        raise


if __name__ == "__main__":
    main()
