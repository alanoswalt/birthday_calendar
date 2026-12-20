"""Main Tkinter / ttk interface for Birthday Calendar."""

from __future__ import annotations

import calendar
from datetime import date
import tkinter as tk
from tkinter import messagebox, ttk

from database import EventsDatabase
from date_utils import (
    EventDateInfo,
    MONTH_NAMES,
    build_stored_date,
    calculate_event_info,
    occurs_on_date,
    parse_stored_date,
)

FONT_FAMILY = "Segoe UI"
CATEGORIES = ("Birthday", "Anniversary", "Other")
MONTH_OPTIONS = tuple(f"{idx:02d} - {name}" for idx, name in enumerate(MONTH_NAMES, start=1))
TIMEFRAME_OPTIONS = (
    ("all", "All"),
    ("week", "Next 7 Days"),
    ("month30", "Next 30 Days"),
    ("this_month", "This Month"),
)
CATEGORY_MARKERS = {
    "birthday": "●",
    "anniversary": "◆",
    "other": "▪",
}

THEMES: dict[str, dict[str, str]] = {
    "light": {
        "label": "Warm Daylight",
        "toggle_text": "Dusk theme",
        "app_bg": "#FBF9F5",
        "sidebar_bg": "#F3EFE6",
        "surface": "#FFFFFF",
        "surface_elevated": "#F2EDE3",
        "input_bg": "#FCFBF8",
        "border": "#E4DDD0",
        "primary": "#D96B43",
        "primary_hover": "#C25831",
        "primary_text": "#FFFFFF",
        "primary_soft": "#FCECE5",
        "danger": "#C94A4A",
        "danger_hover": "#AD3838",
        "text": "#2C2A29",
        "muted_text": "#756F68",
        "success": "#2E7D5B",
        "warning": "#B45309",
        "error": "#C94A4A",
        "today_bg": "#E3F2EA",
        "today_fg": "#1F5E43",
        "soon_bg": "#FDF0E8",
        "soon_fg": "#A64622",
        "stripe_bg": "#F8F5EE",
        "select_bg": "#F2D5C8",
        "select_fg": "#2C2A29",
        "tile_header": "#D96B43",
        "tile_body": "#FFFFFF",
        "out_month_bg": "#F5F2EA",
        "out_month_fg": "#ABA49B",
        "cat_birthday_bg": "#FDE8E1",
        "cat_birthday_fg": "#B44323",
        "cat_anniversary_bg": "#E3EFE8",
        "cat_anniversary_fg": "#1F5E43",
        "cat_other_bg": "#EAE6FA",
        "cat_other_fg": "#4F3D96",
    },
    "dark": {
        "label": "Dusk Evening",
        "toggle_text": "Daylight theme",
        "app_bg": "#1A1817",
        "sidebar_bg": "#211E1C",
        "surface": "#282523",
        "surface_elevated": "#332F2C",
        "input_bg": "#1F1C1A",
        "border": "#3D3834",
        "primary": "#E88554",
        "primary_hover": "#F2986B",
        "primary_text": "#1A1817",
        "primary_soft": "#422B20",
        "danger": "#D96262",
        "danger_hover": "#C04D4D",
        "text": "#F2EFE9",
        "muted_text": "#A69F98",
        "success": "#6CC296",
        "warning": "#F5B08C",
        "error": "#F08080",
        "today_bg": "#233B2F",
        "today_fg": "#8AE0B3",
        "soon_bg": "#3D2B22",
        "soon_fg": "#F5B08C",
        "stripe_bg": "#24211F",
        "select_bg": "#593728",
        "select_fg": "#F2EFE9",
        "tile_header": "#E88554",
        "tile_body": "#2F2B28",
        "out_month_bg": "#201D1B",
        "out_month_fg": "#6E6862",
        "cat_birthday_bg": "#4A2E26",
        "cat_birthday_fg": "#F5B097",
        "cat_anniversary_bg": "#233B2F",
        "cat_anniversary_fg": "#8AE0B3",
        "cat_other_bg": "#342E4A",
        "cat_other_fg": "#C4B5FD",
    },
}

COLUMN_HEADINGS = (
    ("name", "NAME", "w", True),
    ("category", "CATEGORY", "w", True),
    ("date", "DATE", "w", True),
    ("next_date", "NEXT DATE", "w", True),
    ("days_left", "DAYS LEFT", "center", True),
    ("age", "TURNS", "center", True),
    ("notes", "NOTES", "w", False),
)


class BirthdayCalendarApp:
    """Main desktop window for recording and checking recurring dates."""

    def __init__(
        self,
        database: EventsDatabase | None = None,
        root: tk.Tk | None = None,
        theme: str = "light",
    ) -> None:
        self.db = database or EventsDatabase()
        self.selected_event_id: int | None = None
        self.editing_event_id: int | None = None
        self.editor_dialog: tk.Toplevel | None = None
        self.theme_name = theme if theme in THEMES else "light"
        self.colors = THEMES[self.theme_name]

        today = date.today()
        self.active_view = "list"
        self.timeframe_filter = "all"
        self.sort_column = "days_left"
        self.sort_reverse = False
        self.calendar_year = today.year
        self.calendar_month = today.month

        self.root = root or tk.Tk()
        self.root.title("Birthday Calendar")
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        win_w = min(max(screen_w - 40, 960), max(1360, int(screen_w * 0.92)))
        win_h = min(max(screen_h - 60, 680), max(860, int(screen_h * 0.90)))
        pos_x = max(0, (screen_w - win_w) // 2)
        pos_y = max(0, (screen_h - win_h) // 2)
        self.root.geometry(f"{win_w}x{win_h}+{pos_x}+{pos_y}")
        self.root.minsize(min(1100, max(screen_w - 60, 800)), min(720, max(screen_h - 80, 600)))
        self.root.protocol("WM_DELETE_WINDOW", self._close)

        self.name_var = tk.StringVar()
        self.category_var = tk.StringVar(value=CATEGORIES[0])
        self.month_var = tk.StringVar(value=MONTH_OPTIONS[today.month - 1])
        self.day_var = tk.StringVar(value=str(today.day))
        self.year_var = tk.StringVar(value=str(today.year))
        self.unknown_year_var = tk.BooleanVar(value=False)
        self.notes_var = tk.StringVar()

        self.search_var = tk.StringVar()
        self.filter_category_var = tk.StringVar(value="All")

        self.timeframe_buttons: dict[str, tk.Button] = {}
        self.view_buttons: dict[str, tk.Button] = {}

        self._render_ui()
        self.search_var.trace_add("write", lambda *_args: self.refresh_events())
        self.root.bind("<Control-n>", lambda _event: self._open_editor_dialog())
        self.root.bind("<Escape>", lambda _event: self._clear_selection())
        self.refresh_events(initial=True)

    def _render_ui(self) -> None:
        self.colors = THEMES[self.theme_name]
        for child in self.root.winfo_children():
            child.destroy()

        self.timeframe_buttons = {}
        self.view_buttons = {}
        self.root.configure(bg=self.colors["app_bg"])
        self._configure_styles()
        self._build_ui()
        self._bind_widget_events()
        self._update_view_visibility()
        self._update_timeframe_chip_styles()
        self._update_row_action_states()

    def _configure_styles(self) -> None:
        c = self.colors
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        self.root.option_add("*TCombobox*Listbox.background", c["surface"])
        self.root.option_add("*TCombobox*Listbox.foreground", c["text"])
        self.root.option_add("*TCombobox*Listbox.selectBackground", c["primary"])
        self.root.option_add("*TCombobox*Listbox.selectForeground", c["primary_text"])
        self.root.option_add("*TCombobox*Listbox.font", (FONT_FAMILY, 10))

        style.configure(
            "Planner.TCombobox",
            fieldbackground=c["input_bg"],
            background=c["surface_elevated"],
            foreground=c["text"],
            arrowcolor=c["muted_text"],
            bordercolor=c["border"],
            lightcolor=c["border"],
            darkcolor=c["border"],
            padding=(8, 6),
        )
        style.map(
            "Planner.TCombobox",
            fieldbackground=[("readonly", c["input_bg"]), ("disabled", c["surface_elevated"])],
            foreground=[("readonly", c["text"]), ("disabled", c["muted_text"])],
            selectbackground=[("readonly", c["input_bg"])],
            selectforeground=[("readonly", c["text"])],
        )

        style.layout(
            "Calendar.Treeview",
            [
                (
                    "Treeview.field",
                    {
                        "sticky": "nswe",
                        "children": [
                            (
                                "Treeview.padding",
                                {
                                    "sticky": "nswe",
                                    "children": [("Treeview.treearea", {"sticky": "nswe"})],
                                },
                            )
                        ],
                    },
                )
            ],
        )
        style.configure(
            "Calendar.Treeview",
            background=c["surface"],
            fieldbackground=c["surface"],
            foreground=c["text"],
            borderwidth=0,
            rowheight=38,
            font=(FONT_FAMILY, 10),
        )
        style.configure(
            "Calendar.Treeview.Heading",
            background=c["surface_elevated"],
            foreground=c["muted_text"],
            borderwidth=0,
            relief="flat",
            font=(FONT_FAMILY, 9, "bold"),
            padding=(12, 9),
        )
        style.map(
            "Calendar.Treeview",
            background=[("selected", c["select_bg"])],
            foreground=[("selected", c["select_fg"])],
        )
        style.map(
            "Calendar.Treeview.Heading",
            background=[("active", c["border"])],
            foreground=[("active", c["text"])],
        )
        style.configure(
            "Calendar.Vertical.TScrollbar",
            background=c["surface_elevated"],
            troughcolor=c["surface"],
            bordercolor=c["surface"],
            arrowcolor=c["muted_text"],
        )

    def _build_ui(self) -> None:
        c = self.colors
        self.root.grid_columnconfigure(1, weight=1)
        self.root.grid_rowconfigure(0, weight=1)

        self._build_sidebar()

        content = tk.Frame(self.root, bg=c["app_bg"])
        content.grid(row=0, column=1, padx=24, pady=22, sticky="nsew")
        content.grid_columnconfigure(0, weight=1)
        content.grid_rowconfigure(2, weight=1)

        self._build_header(content)
        self._build_spotlight_strip(content)
        self._build_main_panel(content)

    def _build_sidebar(self) -> None:
        c = self.colors
        sidebar = tk.Frame(
            self.root,
            width=245,
            bg=c["sidebar_bg"],
            highlightbackground=c["border"],
            highlightthickness=1,
        )
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)

        today = date.today()
        brand = tk.Frame(sidebar, bg=c["sidebar_bg"])
        brand.pack(fill="x", padx=20, pady=(24, 20))

        tile = tk.Frame(
            brand,
            width=44,
            height=46,
            bg=c["tile_body"],
            highlightbackground=c["border"],
            highlightthickness=1,
        )
        tile.pack(side="left")
        tile.pack_propagate(False)
        tk.Label(
            tile,
            text=today.strftime("%b").upper(),
            bg=c["tile_header"],
            fg=c["primary_text"],
            font=(FONT_FAMILY, 7, "bold"),
            pady=1,
        ).pack(fill="x")
        tk.Label(
            tile,
            text=f"{today.day:02d}",
            bg=c["tile_body"],
            fg=c["text"],
            font=(FONT_FAMILY, 13, "bold"),
        ).pack(expand=True)

        brand_text = tk.Frame(brand, bg=c["sidebar_bg"])
        brand_text.pack(side="left", padx=(12, 0))
        tk.Label(
            brand_text,
            text="Birthday Calendar",
            bg=c["sidebar_bg"],
            fg=c["text"],
            anchor="w",
            font=(FONT_FAMILY, 13, "bold"),
        ).pack(anchor="w")
        tk.Label(
            brand_text,
            text="Personal Planner",
            bg=c["sidebar_bg"],
            fg=c["muted_text"],
            anchor="w",
            font=(FONT_FAMILY, 9),
        ).pack(anchor="w")

        next_up_card = tk.Frame(
            sidebar,
            bg=c["surface"],
            highlightbackground=c["border"],
            highlightthickness=1,
        )
        next_up_card.pack(fill="x", padx=18, pady=(0, 12))
        tk.Frame(next_up_card, height=3, bg=c["primary"]).pack(fill="x")
        tk.Label(
            next_up_card,
            text="NEXT CELEBRATION",
            bg=c["surface"],
            fg=c["muted_text"],
            font=(FONT_FAMILY, 8, "bold"),
        ).pack(anchor="w", padx=14, pady=(10, 4))
        self.next_up_name_label = tk.Label(
            next_up_card,
            text="No dates yet",
            bg=c["surface"],
            fg=c["text"],
            anchor="w",
            wraplength=195,
            justify="left",
            font=(FONT_FAMILY, 12, "bold"),
        )
        self.next_up_name_label.pack(anchor="w", padx=14)
        self.next_up_detail_label = tk.Label(
            next_up_card,
            text="Add a date to start tracking.",
            bg=c["surface"],
            fg=c["muted_text"],
            anchor="w",
            wraplength=195,
            justify="left",
            font=(FONT_FAMILY, 9),
        )
        self.next_up_detail_label.pack(anchor="w", padx=14, pady=(2, 12))

        summary_card = tk.Frame(
            sidebar,
            bg=c["surface"],
            highlightbackground=c["border"],
            highlightthickness=1,
        )
        summary_card.pack(fill="x", padx=18, pady=(0, 20))
        tk.Label(
            summary_card,
            text="AT A GLANCE",
            bg=c["surface"],
            fg=c["muted_text"],
            font=(FONT_FAMILY, 8, "bold"),
        ).pack(anchor="w", padx=14, pady=(12, 4))
        self.summary_total_label = tk.Label(
            summary_card,
            text="0 saved dates",
            bg=c["surface"],
            fg=c["text"],
            font=(FONT_FAMILY, 10, "bold"),
        )
        self.summary_total_label.pack(anchor="w", padx=14)
        self.summary_soon_label = tk.Label(
            summary_card,
            text="0 within 30 days",
            bg=c["surface"],
            fg=c["muted_text"],
            font=(FONT_FAMILY, 9),
        )
        self.summary_soon_label.pack(anchor="w", padx=14, pady=(2, 12))

        tk.Label(
            sidebar,
            text="QUICK ACTIONS",
            bg=c["sidebar_bg"],
            fg=c["muted_text"],
            font=(FONT_FAMILY, 8, "bold"),
        ).pack(anchor="w", padx=20, pady=(0, 8))

        self._sidebar_button(
            sidebar,
            text="+  Add date",
            command=self._open_editor_dialog,
            bg=c["primary"],
            active_bg=c["primary_hover"],
            fg=c["primary_text"],
            bold=True,
        ).pack(fill="x", padx=18, pady=4)
        self._sidebar_button(
            sidebar,
            text="Refresh list",
            command=self.refresh_events,
            bg=c["surface"],
            active_bg=c["surface_elevated"],
            fg=c["text"],
        ).pack(fill="x", padx=18, pady=4)
        self._sidebar_button(
            sidebar,
            text="Reset filters",
            command=self._reset_filters,
            bg=c["surface"],
            active_bg=c["surface_elevated"],
            fg=c["text"],
        ).pack(fill="x", padx=18, pady=4)

        footer = tk.Frame(sidebar, bg=c["sidebar_bg"])
        footer.pack(side="bottom", fill="x", padx=18, pady=18)

        legend = tk.Frame(footer, bg=c["sidebar_bg"])
        legend.pack(fill="x", pady=(0, 10))
        self._legend_chip(legend, "Today", c["today_bg"], c["today_fg"]).pack(
            side="left", padx=(0, 6)
        )
        self._legend_chip(legend, "Next 7 days", c["soon_bg"], c["soon_fg"]).pack(side="left")

        self.theme_button = tk.Button(
            footer,
            text=f"Switch to {c['toggle_text']}",
            command=self._toggle_theme,
            bg=c["surface"],
            fg=c["text"],
            activebackground=c["surface_elevated"],
            activeforeground=c["text"],
            relief="flat",
            highlightbackground=c["border"],
            highlightthickness=1,
            pady=7,
            cursor="hand2",
            font=(FONT_FAMILY, 9, "bold"),
        )
        self.theme_button.pack(fill="x")

        tk.Label(
            footer,
            text="Feb 29 dates are observed on Feb 28 in non-leap years.",
            bg=c["sidebar_bg"],
            fg=c["muted_text"],
            wraplength=220,
            justify="left",
            anchor="w",
            font=(FONT_FAMILY, 8),
        ).pack(anchor="w", pady=(8, 0))

    def _legend_chip(self, parent: tk.Frame, text: str, bg: str, fg: str) -> tk.Label:
        return tk.Label(
            parent,
            text=text,
            bg=bg,
            fg=fg,
            padx=8,
            pady=3,
            font=(FONT_FAMILY, 8, "bold"),
        )

    def _build_header(self, parent: tk.Frame) -> None:
        c = self.colors
        header = tk.Frame(parent, bg=c["app_bg"])
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(0, weight=1)

        title_box = tk.Frame(header, bg=c["app_bg"])
        title_box.grid(row=0, column=0, sticky="ew")

        title_lbl = tk.Label(
            title_box,
            text="Upcoming dates",
            bg=c["app_bg"],
            fg=c["text"],
            anchor="w",
            justify="left",
            font=(FONT_FAMILY, 18, "bold"),
        )
        title_lbl.pack(fill="x", anchor="w")

        subtitle_lbl = tk.Label(
            title_box,
            text="Track upcoming dates, browse the monthly calendar, or double-click any row to edit.",
            bg=c["app_bg"],
            fg=c["muted_text"],
            anchor="w",
            justify="left",
            font=(FONT_FAMILY, 10),
        )
        subtitle_lbl.pack(fill="x", anchor="w", pady=(2, 0))

        def _sync_header_wrap(event) -> None:
            new_wrap = max(220, event.width - 8)
            if title_lbl.cget("wraplength") != new_wrap:
                title_lbl.configure(wraplength=new_wrap)
                subtitle_lbl.configure(wraplength=new_wrap)

        title_box.bind("<Configure>", _sync_header_wrap)

        right_controls = tk.Frame(header, bg=c["app_bg"])
        right_controls.grid(row=0, column=1, padx=(16, 0), sticky="ne")

        today_text = date.today().strftime("%A, %d %b %Y")
        tk.Label(
            right_controls,
            text=today_text,
            bg=c["primary_soft"],
            fg=c["primary"],
            padx=12,
            pady=6,
            font=(FONT_FAMILY, 9, "bold"),
        ).pack(side="left", padx=(0, 8))

        self.status_label = tk.Label(
            right_controls,
            text="Ready",
            bg=c["surface"],
            fg=c["success"],
            highlightbackground=c["border"],
            highlightthickness=1,
            padx=12,
            pady=6,
            font=(FONT_FAMILY, 9, "bold"),
        )
        self.status_label.pack(side="left", padx=(0, 10))

        self._action_button(
            right_controls,
            text="+ Add Date",
            command=self._open_editor_dialog,
            bg=c["primary"],
            active_bg=c["primary_hover"],
            fg=c["primary_text"],
            bold=True,
        ).pack(side="left")

    def _build_spotlight_strip(self, parent: tk.Frame) -> None:
        c = self.colors
        strip = tk.Frame(parent, bg=c["app_bg"])
        strip.grid(row=1, column=0, pady=(18, 16), sticky="ew")
        strip.grid_columnconfigure((0, 1, 2), weight=1, uniform="spotlight")

        self.spotlight_today_title, self.spotlight_today_sub = self._create_spotlight_card(
            strip, column=0, padx=(0, 8), label="TODAY", accent=c["success"]
        )
        self.spotlight_week_title, self.spotlight_week_sub = self._create_spotlight_card(
            strip, column=1, padx=(6, 6), label="THIS WEEK (NEXT 7 DAYS)", accent=c["primary"]
        )
        self.spotlight_milestone_title, self.spotlight_milestone_sub = self._create_spotlight_card(
            strip, column=2, padx=(8, 0), label="NEXT MILESTONE", accent=c["warning"]
        )

    def _create_spotlight_card(
        self,
        parent: tk.Frame,
        column: int,
        padx: tuple[int, int],
        label: str,
        accent: str,
    ) -> tuple[tk.Label, tk.Label]:
        c = self.colors
        card = tk.Frame(
            parent,
            bg=c["surface"],
            highlightbackground=c["border"],
            highlightthickness=1,
        )
        card.grid(row=0, column=column, padx=padx, sticky="nsew")
        tk.Frame(card, height=3, bg=accent).pack(fill="x")

        tk.Label(
            card,
            text=label,
            bg=c["surface"],
            fg=c["muted_text"],
            font=(FONT_FAMILY, 8, "bold"),
        ).pack(anchor="w", padx=16, pady=(10, 4))

        title_lbl = tk.Label(
            card,
            text="—",
            bg=c["surface"],
            fg=c["text"],
            anchor="w",
            font=(FONT_FAMILY, 13, "bold"),
        )
        title_lbl.pack(fill="x", padx=16)

        sub_lbl = tk.Label(
            card,
            text="",
            bg=c["surface"],
            fg=c["muted_text"],
            anchor="w",
            font=(FONT_FAMILY, 9),
        )
        sub_lbl.pack(fill="x", padx=16, pady=(2, 12))
        return title_lbl, sub_lbl

    def _build_main_panel(self, parent: tk.Frame) -> None:
        c = self.colors
        panel = tk.Frame(
            parent,
            bg=c["surface"],
            highlightbackground=c["border"],
            highlightthickness=1,
        )
        panel.grid(row=2, column=0, sticky="nsew")
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(2, weight=1)

        # Row 0: Search, Category filter, Edit/Delete, Count
        toolbar = tk.Frame(panel, bg=c["surface"])
        toolbar.grid(row=0, column=0, padx=18, pady=(14, 8), sticky="ew")
        toolbar.grid_columnconfigure(1, weight=1)

        tk.Label(
            toolbar,
            text="Search:",
            bg=c["surface"],
            fg=c["muted_text"],
            font=(FONT_FAMILY, 9, "bold"),
        ).grid(row=0, column=0, padx=(0, 8), sticky="w")

        self.search_entry = self._text_entry(toolbar, self.search_var)
        self.search_entry.grid(row=0, column=1, padx=(0, 14), ipady=4, sticky="ew")

        tk.Label(
            toolbar,
            text="Category:",
            bg=c["surface"],
            fg=c["muted_text"],
            font=(FONT_FAMILY, 9, "bold"),
        ).grid(row=0, column=2, padx=(0, 8), sticky="w")

        self.filter_combo = ttk.Combobox(
            toolbar,
            textvariable=self.filter_category_var,
            values=("All",) + CATEGORIES,
            state="readonly",
            width=14,
            style="Planner.TCombobox",
            font=(FONT_FAMILY, 10),
        )
        self.filter_combo.grid(row=0, column=3, padx=(0, 14), sticky="w")

        self.edit_button = self._action_button(
            toolbar,
            text="Edit selected",
            command=self._edit_selected_event,
            bg=c["surface_elevated"],
            active_bg=c["border"],
            fg=c["text"],
        )
        self.edit_button.grid(row=0, column=4, padx=(0, 6))

        self.delete_button = self._action_button(
            toolbar,
            text="Delete",
            command=self._delete_selected_event,
            bg=c["surface_elevated"],
            active_bg=c["danger_hover"],
            fg=c["muted_text"],
        )
        self.delete_button.grid(row=0, column=5, padx=(0, 14))

        self.count_label = tk.Label(
            toolbar,
            text="0 dates",
            bg=c["surface"],
            fg=c["muted_text"],
            font=(FONT_FAMILY, 9, "bold"),
        )
        self.count_label.grid(row=0, column=6, sticky="e")

        # Row 1: View switcher + Timeframe filter chips
        subbar = tk.Frame(panel, bg=c["surface"])
        subbar.grid(row=1, column=0, padx=18, pady=(0, 10), sticky="ew")
        subbar.grid_columnconfigure(1, weight=1)

        view_switcher = tk.Frame(
            subbar,
            bg=c["surface_elevated"],
            highlightbackground=c["border"],
            highlightthickness=1,
        )
        view_switcher.grid(row=0, column=0, sticky="w")

        for view_key, view_label in (("list", "Upcoming List"), ("calendar", "Month Grid")):
            btn = tk.Button(
                view_switcher,
                text=view_label,
                command=lambda k=view_key: self._set_view(k),
                relief="flat",
                padx=12,
                pady=4,
                cursor="hand2",
                font=(FONT_FAMILY, 9, "bold"),
            )
            btn.pack(side="left")
            self.view_buttons[view_key] = btn

        self.chips_frame = tk.Frame(subbar, bg=c["surface"])
        self.chips_frame.grid(row=0, column=1, padx=(16, 0), sticky="w")

        for tf_key, tf_label in TIMEFRAME_OPTIONS:
            chip = tk.Button(
                self.chips_frame,
                text=tf_label,
                command=lambda k=tf_key: self._set_timeframe(k),
                relief="flat",
                highlightthickness=1,
                padx=11,
                pady=4,
                cursor="hand2",
                font=(FONT_FAMILY, 9, "bold"),
            )
            chip.pack(side="left", padx=(0, 6))
            self.timeframe_buttons[tf_key] = chip

        # Row 2: Stacked content area (Upcoming List vs Month Grid)
        self.view_host = tk.Frame(panel, bg=c["surface"])
        self.view_host.grid(row=2, column=0, padx=18, pady=(0, 10), sticky="nsew")
        self.view_host.grid_columnconfigure(0, weight=1)
        self.view_host.grid_rowconfigure(0, weight=1)

        self._build_list_view(self.view_host)
        self._build_calendar_view(self.view_host)

        # Row 3: Detail bar
        detail_bar = tk.Frame(panel, bg=c["surface_elevated"])
        detail_bar.grid(row=3, column=0, padx=18, pady=(0, 14), sticky="ew")
        self.detail_bar_label = tk.Label(
            detail_bar,
            text="Tip: Click + Add Date (Ctrl+N) to record a date, or double-click any row to edit.",
            bg=c["surface_elevated"],
            fg=c["muted_text"],
            anchor="w",
            padx=12,
            pady=8,
            font=(FONT_FAMILY, 9),
        )
        self.detail_bar_label.pack(fill="x")

    def _build_list_view(self, parent: tk.Frame) -> None:
        c = self.colors
        self.list_container = tk.Frame(
            parent,
            bg=c["surface"],
            highlightbackground=c["border"],
            highlightthickness=1,
        )
        self.list_container.grid(row=0, column=0, sticky="nsew")
        self.list_container.grid_columnconfigure(0, weight=1)
        self.list_container.grid_rowconfigure(0, weight=1)

        columns = tuple(col for col, _title, _anchor, _sortable in COLUMN_HEADINGS)
        self.events_table = ttk.Treeview(
            self.list_container,
            columns=columns,
            show="headings",
            selectmode="browse",
            style="Calendar.Treeview",
        )
        self._refresh_table_headings()

        self.events_table.column("name", width=195, minwidth=130)
        self.events_table.column("category", width=120, minwidth=100)
        self.events_table.column("date", width=135, minwidth=110)
        self.events_table.column("next_date", width=115, minwidth=95)
        self.events_table.column("days_left", width=105, minwidth=85, anchor="center")
        self.events_table.column("age", width=85, minwidth=70, anchor="center")
        self.events_table.column("notes", width=250, minwidth=140)

        self.events_table.tag_configure("today", background=c["today_bg"], foreground=c["today_fg"])
        self.events_table.tag_configure("soon", background=c["soon_bg"], foreground=c["soon_fg"])
        self.events_table.tag_configure("even", background=c["surface"], foreground=c["text"])
        self.events_table.tag_configure("odd", background=c["stripe_bg"], foreground=c["text"])

        self.events_table.grid(row=0, column=0, padx=(6, 0), pady=6, sticky="nsew")

        scrollbar = ttk.Scrollbar(
            self.list_container,
            orient="vertical",
            command=self.events_table.yview,
            style="Calendar.Vertical.TScrollbar",
        )
        scrollbar.grid(row=0, column=1, padx=(4, 6), pady=6, sticky="ns")
        self.events_table.configure(yscrollcommand=scrollbar.set)

    def _build_calendar_view(self, parent: tk.Frame) -> None:
        c = self.colors
        self.calendar_container = tk.Frame(
            parent,
            bg=c["surface"],
            highlightbackground=c["border"],
            highlightthickness=1,
        )
        self.calendar_container.grid(row=0, column=0, sticky="nsew")
        self.calendar_container.grid_columnconfigure(0, weight=1)
        self.calendar_container.grid_rowconfigure(1, weight=1)

        nav = tk.Frame(self.calendar_container, bg=c["surface_elevated"])
        nav.grid(row=0, column=0, sticky="ew")
        nav.grid_columnconfigure(1, weight=1)

        left_nav = tk.Frame(nav, bg=c["surface_elevated"])
        left_nav.grid(row=0, column=0, padx=12, pady=8, sticky="w")

        self._action_button(
            left_nav,
            text="< Prev",
            command=lambda: self._shift_calendar_month(-1),
            bg=c["surface"],
            active_bg=c["border"],
            fg=c["text"],
        ).pack(side="left", padx=(0, 6))

        self._action_button(
            left_nav,
            text="Today",
            command=self._jump_calendar_today,
            bg=c["surface"],
            active_bg=c["border"],
            fg=c["primary"],
            bold=True,
        ).pack(side="left", padx=(0, 6))

        self._action_button(
            left_nav,
            text="Next >",
            command=lambda: self._shift_calendar_month(1),
            bg=c["surface"],
            active_bg=c["border"],
            fg=c["text"],
        ).pack(side="left")

        self.calendar_month_label = tk.Label(
            nav,
            text="",
            bg=c["surface_elevated"],
            fg=c["text"],
            font=(FONT_FAMILY, 13, "bold"),
        )
        self.calendar_month_label.grid(row=0, column=1)

        cat_legend = tk.Frame(nav, bg=c["surface_elevated"])
        cat_legend.grid(row=0, column=2, padx=12, sticky="e")
        for label_text, bg_key, fg_key in (
            ("● Birthday", "cat_birthday_bg", "cat_birthday_fg"),
            ("◆ Anniversary", "cat_anniversary_bg", "cat_anniversary_fg"),
            ("▪ Other", "cat_other_bg", "cat_other_fg"),
        ):
            self._legend_chip(cat_legend, label_text, c[bg_key], c[fg_key]).pack(
                side="left", padx=(6, 0)
            )

        self.calendar_grid_frame = tk.Frame(self.calendar_container, bg=c["border"])
        self.calendar_grid_frame.grid(row=1, column=0, padx=10, pady=10, sticky="nsew")
        for col_idx in range(7):
            self.calendar_grid_frame.grid_columnconfigure(col_idx, weight=1, uniform="cal_col")
        self.calendar_grid_frame.grid_rowconfigure(0, weight=0)
        for row_idx in range(1, 7):
            self.calendar_grid_frame.grid_rowconfigure(row_idx, weight=1, uniform="cal_row")

    def _bind_widget_events(self) -> None:
        self.filter_combo.bind("<<ComboboxSelected>>", lambda _event: self.refresh_events())
        self.events_table.bind("<<TreeviewSelect>>", self._on_select_row)
        self.events_table.bind("<Double-1>", lambda _event: self._edit_selected_event())
        self.events_table.bind("<Return>", lambda _event: self._edit_selected_event())
        self.events_table.bind("<Delete>", lambda _event: self._delete_selected_event())

    def _set_view(self, view_name: str) -> None:
        if view_name not in ("list", "calendar"):
            return
        self.active_view = view_name
        self._update_view_visibility()
        self.refresh_events()

    def _update_view_visibility(self) -> None:
        c = self.colors
        for key, btn in self.view_buttons.items():
            active = key == self.active_view
            btn.configure(
                bg=c["primary"] if active else c["surface_elevated"],
                fg=c["primary_text"] if active else c["text"],
                activebackground=c["primary_hover"] if active else c["border"],
                activeforeground=c["primary_text"] if active else c["text"],
            )

        if self.active_view == "calendar":
            self.calendar_container.tkraise()
            self.chips_frame.grid_remove()
        else:
            self.list_container.tkraise()
            self.chips_frame.grid()

    def _set_timeframe(self, timeframe_key: str) -> None:
        self.timeframe_filter = timeframe_key
        self._update_timeframe_chip_styles()
        self.refresh_events()

    def _update_timeframe_chip_styles(self) -> None:
        c = self.colors
        for key, chip in self.timeframe_buttons.items():
            active = key == self.timeframe_filter
            chip.configure(
                bg=c["primary_soft"] if active else c["surface"],
                fg=c["primary"] if active else c["muted_text"],
                highlightbackground=c["primary"] if active else c["border"],
                activebackground=c["primary_soft"],
                activeforeground=c["primary"],
            )

    def _refresh_table_headings(self) -> None:
        for col, title, anchor, sortable in COLUMN_HEADINGS:
            display = title
            if sortable and col == self.sort_column:
                arrow = "▼" if self.sort_reverse else "▲"
                display = f"{title} {arrow}"
            if sortable:
                self.events_table.heading(
                    col,
                    text=display,
                    anchor=anchor,
                    command=lambda c=col: self._sort_by_column(c),
                )
            else:
                self.events_table.heading(col, text=display, anchor=anchor)

    def _sort_by_column(self, col: str) -> None:
        if self.sort_column == col:
            self.sort_reverse = not self.sort_reverse
        else:
            self.sort_column = col
            self.sort_reverse = False
        self._refresh_table_headings()
        self.refresh_events()

    def _shift_calendar_month(self, delta: int) -> None:
        total_months = self.calendar_year * 12 + (self.calendar_month - 1) + delta
        self.calendar_year, month_zero = divmod(total_months, 12)
        self.calendar_month = month_zero + 1
        self.refresh_events()

    def _jump_calendar_today(self) -> None:
        today = date.today()
        self.calendar_year = today.year
        self.calendar_month = today.month
        self.refresh_events()

    def _toggle_theme(self) -> None:
        self.theme_name = "dark" if self.theme_name == "light" else "light"
        self._render_ui()
        self.refresh_events()
        self._set_status(f"Switched to {self.colors['label']}")

    def _open_editor_dialog(
        self,
        event_id: int | None = None,
        preset_date: date | None = None,
    ) -> tk.Toplevel:
        if self.editor_dialog is not None and self.editor_dialog.winfo_exists():
            self.editor_dialog.lift()
            self.editor_dialog.focus_force()
            return self.editor_dialog

        c = self.colors
        self.editing_event_id = event_id
        is_edit = event_id is not None

        if is_edit:
            record = self.db.get_event(event_id)
            if record is None:
                self._set_status("Selected date no longer exists.", error=True)
                self.refresh_events()
                raise ValueError("Selected date no longer exists.")
            self.name_var.set(str(record["name"]))
            self.category_var.set(str(record["category"]))
            self.notes_var.set(str(record["notes"]))
            year, month, day = parse_stored_date(str(record["event_date"]))
            self.month_var.set(MONTH_OPTIONS[month - 1])
            self.day_var.set(str(day))
            if year is None:
                self.unknown_year_var.set(True)
                self.year_var.set("")
            else:
                self.unknown_year_var.set(False)
                self.year_var.set(str(year))
        else:
            self._reset_form_vars(preset_date=preset_date)

        dialog = tk.Toplevel(self.root)
        self.editor_dialog = dialog
        dialog.title("Edit Date" if is_edit else "Add Important Date")
        dialog.configure(bg=c["surface"])
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.protocol("WM_DELETE_WINDOW", self._close_editor_dialog)

        dlg_w, dlg_h = 540, 410
        self.root.update_idletasks()
        root_x = self.root.winfo_rootx()
        root_y = self.root.winfo_rooty()
        root_w = max(self.root.winfo_width(), 600)
        root_h = max(self.root.winfo_height(), 450)
        pos_x = max(0, root_x + (root_w - dlg_w) // 2)
        pos_y = max(0, root_y + (root_h - dlg_h) // 2)
        dialog.geometry(f"{dlg_w}x{dlg_h}+{pos_x}+{pos_y}")

        tk.Frame(dialog, height=4, bg=c["primary"]).pack(fill="x")

        body = tk.Frame(dialog, bg=c["surface"])
        body.pack(fill="both", expand=True, padx=24, pady=20)
        body.grid_columnconfigure(0, weight=1)
        body.grid_columnconfigure(1, weight=1)

        tk.Label(
            body,
            text="Edit important date" if is_edit else "Add important date",
            bg=c["surface"],
            fg=c["text"],
            font=(FONT_FAMILY, 15, "bold"),
        ).grid(row=0, column=0, columnspan=2, sticky="w")
        tk.Label(
            body,
            text="Dates are saved locally and sorted automatically by closest countdown.",
            bg=c["surface"],
            fg=c["muted_text"],
            font=(FONT_FAMILY, 9),
        ).grid(row=1, column=0, columnspan=2, pady=(2, 14), sticky="w")

        self._field_label(body, "Name", 2, 0, padx=(0, 8))
        self._field_label(body, "Category", 2, 1, padx=(8, 0))

        self.name_entry = self._text_entry(body, self.name_var)
        self.name_entry.grid(row=3, column=0, padx=(0, 8), pady=(4, 12), ipady=5, sticky="ew")

        self.category_combo = ttk.Combobox(
            body,
            textvariable=self.category_var,
            values=CATEGORIES,
            style="Planner.TCombobox",
            font=(FONT_FAMILY, 10),
        )
        self.category_combo.grid(row=3, column=1, padx=(8, 0), pady=(4, 12), sticky="ew")

        self._field_label(body, "Date (Day / Month / Year)", 4, 0, padx=(0, 0))
        date_frame = tk.Frame(body, bg=c["surface"])
        date_frame.grid(row=5, column=0, columnspan=2, pady=(4, 12), sticky="w")

        self.day_spinbox = tk.Spinbox(
            date_frame,
            from_=1,
            to=31,
            textvariable=self.day_var,
            width=4,
            bg=c["input_bg"],
            fg=c["text"],
            buttonbackground=c["surface_elevated"],
            insertbackground=c["text"],
            relief="flat",
            highlightbackground=c["border"],
            highlightthickness=1,
            font=(FONT_FAMILY, 10),
        )
        self.day_spinbox.pack(side="left", padx=(0, 8), ipady=5)

        self.month_combo = ttk.Combobox(
            date_frame,
            textvariable=self.month_var,
            values=MONTH_OPTIONS,
            state="readonly",
            width=12,
            style="Planner.TCombobox",
            font=(FONT_FAMILY, 10),
        )
        self.month_combo.pack(side="left", padx=(0, 8))

        self.year_entry = tk.Entry(
            date_frame,
            textvariable=self.year_var,
            width=8,
            bg=c["input_bg"],
            fg=c["text"],
            disabledbackground=c["surface_elevated"],
            disabledforeground=c["muted_text"],
            insertbackground=c["text"],
            relief="flat",
            highlightbackground=c["border"],
            highlightthickness=1,
            font=(FONT_FAMILY, 10),
        )
        self.year_entry.pack(side="left", padx=(0, 12), ipady=6)

        self.unknown_year_check = tk.Checkbutton(
            date_frame,
            text="Unknown year",
            variable=self.unknown_year_var,
            command=self._toggle_unknown_year,
            bg=c["surface"],
            fg=c["text"],
            selectcolor=c["surface_elevated"],
            activebackground=c["surface"],
            activeforeground=c["text"],
            highlightthickness=0,
            font=(FONT_FAMILY, 10),
        )
        self.unknown_year_check.pack(side="left")

        self._field_label(body, "Notes (optional)", 6, 0, padx=(0, 0))
        self.notes_entry = self._text_entry(body, self.notes_var)
        self.notes_entry.grid(row=7, column=0, columnspan=2, pady=(4, 8), ipady=5, sticky="ew")

        self.dialog_error_label = tk.Label(
            body,
            text="",
            bg=c["surface"],
            fg=c["error"],
            anchor="w",
            font=(FONT_FAMILY, 9, "bold"),
        )
        self.dialog_error_label.grid(row=8, column=0, columnspan=2, pady=(2, 10), sticky="ew")

        footer = tk.Frame(body, bg=c["surface"])
        footer.grid(row=9, column=0, columnspan=2, pady=(6, 0), sticky="ew")

        if is_edit:
            self._action_button(
                footer,
                text="Delete",
                command=self._delete_from_dialog,
                bg=c["danger"],
                active_bg=c["danger_hover"],
                fg="#FFFFFF",
            ).pack(side="left")

        self._action_button(
            footer,
            text="Save Changes" if is_edit else "Save Date",
            command=self._save_from_dialog,
            bg=c["primary"],
            active_bg=c["primary_hover"],
            fg=c["primary_text"],
            bold=True,
        ).pack(side="right", padx=(8, 0))

        self._action_button(
            footer,
            text="Cancel",
            command=self._close_editor_dialog,
            bg=c["surface_elevated"],
            active_bg=c["border"],
            fg=c["text"],
        ).pack(side="right")

        self._toggle_unknown_year()
        dialog.bind("<Escape>", lambda _event: self._close_editor_dialog())
        dialog.bind("<Return>", lambda _event: self._save_from_dialog())
        self.name_entry.focus_set()

        if self.root.winfo_viewable():
            try:
                dialog.grab_set()
            except tk.TclError:
                pass

        return dialog

    def _close_editor_dialog(self) -> None:
        if self.editor_dialog is not None:
            try:
                self.editor_dialog.grab_release()
            except tk.TclError:
                pass
            if self.editor_dialog.winfo_exists():
                self.editor_dialog.destroy()
        self.editor_dialog = None
        self.editing_event_id = None

    def _save_from_dialog(self) -> None:
        try:
            name, stored_date, category, notes = self._read_form_fields()
            if self.editing_event_id is None:
                target_id = self.db.add_event(name, stored_date, category, notes)
                status_msg = f"Saved '{name}'"
            else:
                target_id = self.editing_event_id
                self.db.update_event(target_id, name, stored_date, category, notes)
                status_msg = f"Updated '{name}'"
        except (ValueError, RuntimeError) as exc:
            if hasattr(self, "dialog_error_label") and self.dialog_error_label.winfo_exists():
                self.dialog_error_label.configure(text=str(exc))
            self._set_status(str(exc), error=True)
            return

        self.selected_event_id = target_id
        self._close_editor_dialog()
        self.refresh_events()
        target_iid = str(target_id)
        if self.events_table.exists(target_iid):
            if self.events_table.selection() != (target_iid,):
                self.events_table.selection_set(target_iid)
            self.events_table.see(target_iid)
        self._update_row_action_states()
        self._set_status(status_msg)

    def _delete_from_dialog(self) -> None:
        if self.editing_event_id is None:
            return
        event_id = self.editing_event_id
        name = self.name_var.get().strip() or "this entry"
        if not messagebox.askyesno("Delete date", f"Delete '{name}'?", parent=self.editor_dialog):
            return
        try:
            self.db.delete_event(event_id)
        except (ValueError, RuntimeError) as exc:
            if hasattr(self, "dialog_error_label") and self.dialog_error_label.winfo_exists():
                self.dialog_error_label.configure(text=str(exc))
            return

        if self.selected_event_id == event_id:
            self.selected_event_id = None
        self._close_editor_dialog()
        self.refresh_events()
        self._update_row_action_states()
        self._set_status(f"Deleted '{name}'")

    def _field_label(
        self,
        parent: tk.Frame,
        text: str,
        row: int,
        column: int,
        padx: tuple[int, int],
    ) -> None:
        c = self.colors
        tk.Label(
            parent,
            text=text,
            bg=c["surface"],
            fg=c["muted_text"],
            font=(FONT_FAMILY, 9, "bold"),
        ).grid(row=row, column=column, padx=padx, sticky="w")

    def _text_entry(self, parent: tk.Frame, variable: tk.StringVar) -> tk.Entry:
        c = self.colors
        return tk.Entry(
            parent,
            textvariable=variable,
            bg=c["input_bg"],
            fg=c["text"],
            insertbackground=c["text"],
            relief="flat",
            highlightbackground=c["border"],
            highlightthickness=1,
            font=(FONT_FAMILY, 10),
        )

    def _sidebar_button(
        self,
        parent: tk.Frame,
        text: str,
        command,
        bg: str,
        active_bg: str,
        fg: str,
        bold: bool = False,
    ) -> tk.Button:
        c = self.colors
        return tk.Button(
            parent,
            text=text,
            command=command,
            bg=bg,
            fg=fg,
            activebackground=active_bg,
            activeforeground=fg,
            relief="flat",
            highlightbackground=c["border"],
            highlightthickness=0 if bold else 1,
            anchor="w",
            padx=14,
            pady=9,
            cursor="hand2",
            font=(FONT_FAMILY, 10, "bold" if bold else "normal"),
        )

    def _action_button(
        self,
        parent: tk.Frame,
        text: str,
        command,
        bg: str,
        active_bg: str,
        fg: str,
        bold: bool = False,
    ) -> tk.Button:
        c = self.colors
        return tk.Button(
            parent,
            text=text,
            command=command,
            bg=bg,
            fg=fg,
            activebackground=active_bg,
            activeforeground=fg,
            disabledforeground=c["muted_text"],
            relief="flat",
            highlightbackground=c["border"],
            highlightthickness=0 if bold else 1,
            padx=14,
            pady=7,
            cursor="hand2",
            font=(FONT_FAMILY, 9, "bold" if bold else "normal"),
        )

    def _toggle_unknown_year(self) -> None:
        if not hasattr(self, "year_entry") or not self.year_entry.winfo_exists():
            return
        if self.unknown_year_var.get():
            self.year_entry.configure(state="disabled")
        else:
            self.year_entry.configure(state="normal")
            if not self.year_var.get().strip():
                self.year_var.set(str(date.today().year))

    def _update_row_action_states(self) -> None:
        c = self.colors
        has_selection = self.selected_event_id is not None
        state = "normal" if has_selection else "disabled"
        self.edit_button.configure(
            state=state,
            bg=c["surface_elevated"],
            fg=c["text"] if has_selection else c["muted_text"],
        )
        self.delete_button.configure(
            state=state,
            bg=c["danger"] if has_selection else c["surface_elevated"],
            fg="#FFFFFF" if has_selection else c["muted_text"],
            highlightthickness=0 if has_selection else 1,
        )

    def _read_form_date(self) -> str:
        month_text = self.month_var.get().strip()
        try:
            month = int(month_text.split("-", 1)[0].strip())
        except (ValueError, IndexError) as exc:
            raise ValueError("Please choose a valid month.") from exc

        try:
            day = int(self.day_var.get().strip())
        except ValueError as exc:
            raise ValueError("Day must be a number between 1 and 31.") from exc

        unknown_year = self.unknown_year_var.get()
        year: int | None = None
        if not unknown_year:
            year_text = self.year_var.get().strip()
            if not year_text:
                raise ValueError("Enter a year or check 'Unknown year'.")
            try:
                year = int(year_text)
            except ValueError as exc:
                raise ValueError("Year must be a valid 4-digit number.") from exc

        return build_stored_date(year=year, month=month, day=day, unknown_year=unknown_year)

    def _read_form_fields(self) -> tuple[str, str, str, str]:
        name = self.name_var.get().strip()
        if not name:
            raise ValueError("Name is required.")
        stored_date = self._read_form_date()
        category = self.category_var.get().strip() or "Other"
        notes = self.notes_var.get().strip()
        return name, stored_date, category, notes

    def _category_palette(self, category: str) -> tuple[str, str, str]:
        c = self.colors
        key = category.strip().lower()
        marker = CATEGORY_MARKERS.get(key, "▪")
        if key == "birthday":
            return marker, c["cat_birthday_bg"], c["cat_birthday_fg"]
        if key == "anniversary":
            return marker, c["cat_anniversary_bg"], c["cat_anniversary_fg"]
        return marker, c["cat_other_bg"], c["cat_other_fg"]

    def _matches_timeframe(self, info: EventDateInfo, today: date) -> bool:
        if self.timeframe_filter == "week":
            return 0 <= info.days_remaining <= 7
        if self.timeframe_filter == "month30":
            return 0 <= info.days_remaining <= 30
        if self.timeframe_filter == "this_month":
            return info.month == today.month
        return True

    def _sort_key(self, pair: tuple[dict[str, object], EventDateInfo]):
        record, info = pair
        name_key = str(record["name"]).lower()
        col = self.sort_column
        if col == "name":
            return (name_key, info.days_remaining)
        if col == "category":
            return (str(record["category"]).lower(), info.days_remaining, name_key)
        if col == "date":
            return (info.month, info.day, info.year or 0, name_key)
        if col == "age":
            return (info.turning_age is None, info.turning_age or 0, name_key)
        return (info.days_remaining, name_key)

    def refresh_events(self, initial: bool = False) -> None:
        """Reload records from SQLite, compute countdowns, and refresh active view."""
        try:
            all_records = self.db.list_events()
            filtered_records = self.db.list_events(
                search_query=self.search_var.get(),
                category_filter=self.filter_category_var.get(),
            )
        except RuntimeError as exc:
            self._set_status(str(exc), error=True)
            return

        today = date.today()
        self._refresh_sidebar_and_spotlight(all_records, today)

        enriched: list[tuple[dict[str, object], EventDateInfo]] = [
            (record, calculate_event_info(str(record["event_date"]), reference_date=today))
            for record in filtered_records
        ]

        list_items = [pair for pair in enriched if self._matches_timeframe(pair[1], today)]
        list_items.sort(key=self._sort_key, reverse=self.sort_reverse)

        for item in self.events_table.get_children():
            self.events_table.delete(item)

        for idx, (record, info) in enumerate(list_items):
            if info.days_remaining == 0:
                tag = "today"
            elif info.days_remaining <= 7:
                tag = "soon"
            else:
                tag = "even" if idx % 2 == 0 else "odd"

            marker, _bg, _fg = self._category_palette(str(record["category"]))
            age_text = str(info.turning_age) if info.turning_age is not None else "—"
            self.events_table.insert(
                "",
                tk.END,
                iid=str(record["id"]),
                values=(
                    record["name"],
                    f"{marker} {record['category']}",
                    info.display_date,
                    info.next_occurrence.strftime("%d/%m/%Y"),
                    info.countdown_label,
                    age_text,
                    record["notes"],
                ),
                tags=(tag,),
            )

        selected_iid = str(self.selected_event_id) if self.selected_event_id is not None else None
        if selected_iid is not None and self.events_table.exists(selected_iid):
            if self.events_table.selection() != (selected_iid,):
                self.events_table.selection_set(selected_iid)
        else:
            self.selected_event_id = None
        self._update_row_action_states()

        self._render_calendar_grid(filtered_records, today)

        shown = len(list_items) if self.active_view == "list" else len(filtered_records)
        total = len(all_records)
        if shown == total:
            self.count_label.configure(text=f"{total} {'date' if total == 1 else 'dates'}")
        else:
            self.count_label.configure(text=f"{shown} of {total} dates")

        if initial:
            self._set_status("Calendar ready")

    def _render_calendar_grid(self, records: list[dict[str, object]], today: date) -> None:
        c = self.colors
        month_title = f"{date(self.calendar_year, self.calendar_month, 1).strftime('%B %Y')}"
        self.calendar_month_label.configure(text=month_title)

        for child in self.calendar_grid_frame.winfo_children():
            child.destroy()

        weekdays = ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat")
        for col_idx, day_name in enumerate(weekdays):
            tk.Label(
                self.calendar_grid_frame,
                text=day_name.upper(),
                bg=c["surface_elevated"],
                fg=c["muted_text"],
                pady=6,
                font=(FONT_FAMILY, 8, "bold"),
            ).grid(row=0, column=col_idx, padx=(0, 1) if col_idx < 6 else 0, pady=(0, 1), sticky="nsew")

        cal = calendar.Calendar(firstweekday=6)
        weeks = cal.monthdatescalendar(self.calendar_year, self.calendar_month)
        while len(weeks) < 6:
            last_day = weeks[-1][-1]
            next_start = date.fromordinal(last_day.toordinal() + 1)
            weeks.append([date.fromordinal(next_start.toordinal() + i) for i in range(7)])

        for row_idx, week in enumerate(weeks[:6], start=1):
            for col_idx, cell_date in enumerate(week):
                in_month = cell_date.month == self.calendar_month
                is_today = cell_date == today
                cell_bg = c["surface"] if in_month else c["out_month_bg"]

                cell = tk.Frame(self.calendar_grid_frame, bg=cell_bg)
                cell.grid(
                    row=row_idx,
                    column=col_idx,
                    padx=(0, 1) if col_idx < 6 else 0,
                    pady=(0, 1) if row_idx < 6 else 0,
                    sticky="nsew",
                )
                cell.grid_propagate(False)

                day_events = [
                    r for r in records if occurs_on_date(str(r["event_date"]), cell_date)
                ]
                day_events.sort(key=lambda r: str(r["name"]).lower())

                top = tk.Frame(cell, bg=cell_bg)
                top.pack(fill="x", padx=6, pady=(5, 2))

                day_lbl = tk.Label(
                    top,
                    text=str(cell_date.day),
                    bg=c["primary"] if is_today else cell_bg,
                    fg=c["primary_text"] if is_today else (c["text"] if in_month else c["out_month_fg"]),
                    padx=6 if is_today else 2,
                    pady=1,
                    font=(FONT_FAMILY, 9, "bold" if (is_today or in_month) else "normal"),
                )
                day_lbl.pack(side="left")

                cell.bind("<Button-1>", lambda _e, d=cell_date, evs=day_events: self._on_select_calendar_day(d, evs))
                cell.bind("<Double-1>", lambda _e, d=cell_date: self._open_editor_dialog(preset_date=d))
                top.bind("<Button-1>", lambda _e, d=cell_date, evs=day_events: self._on_select_calendar_day(d, evs))
                top.bind("<Double-1>", lambda _e, d=cell_date: self._open_editor_dialog(preset_date=d))

                for rec in day_events[:3]:
                    marker, pill_bg, pill_fg = self._category_palette(str(rec["category"]))
                    event_id = int(rec["id"])
                    pill = tk.Label(
                        cell,
                        text=f"{marker} {rec['name']}",
                        bg=pill_bg,
                        fg=pill_fg,
                        anchor="w",
                        padx=6,
                        pady=2,
                        cursor="hand2",
                        font=(FONT_FAMILY, 8, "bold"),
                    )
                    pill.pack(fill="x", padx=5, pady=1)
                    pill.bind("<Button-1>", lambda _e, eid=event_id: self._select_event_by_id(eid))
                    pill.bind("<Double-1>", lambda _e, eid=event_id: self._open_editor_dialog(eid))

                if len(day_events) > 3:
                    extra_lbl = tk.Label(
                        cell,
                        text=f"+{len(day_events) - 3} more",
                        bg=cell_bg,
                        fg=c["muted_text"],
                        anchor="w",
                        padx=6,
                        font=(FONT_FAMILY, 8),
                    )
                    extra_lbl.pack(fill="x", padx=5)
                    extra_lbl.bind("<Button-1>", lambda _e, d=cell_date, evs=day_events: self._on_select_calendar_day(d, evs))

    def _on_select_calendar_day(self, day_date: date, day_events: list[dict[str, object]]) -> None:
        c = self.colors
        date_text = day_date.strftime("%d %b %Y")
        if not day_events:
            self.detail_bar_label.configure(
                text=f"{date_text} — No events on this date. Double-click the cell to add one.",
                fg=c["muted_text"],
            )
            return

        names = ", ".join(f"{r['name']} ({r['category']})" for r in day_events)
        self.detail_bar_label.configure(
            text=f"{date_text}: {names} — Click a pill to select or double-click to edit.",
            fg=c["text"],
        )

    def _select_event_by_id(self, event_id: int, sync_table: bool = True) -> None:
        c = self.colors
        try:
            record = self.db.get_event(event_id)
        except RuntimeError as exc:
            self._set_status(str(exc), error=True)
            return

        if record is None:
            return

        self.selected_event_id = event_id
        target_iid = str(event_id)
        if sync_table and self.events_table.exists(target_iid):
            if self.events_table.selection() != (target_iid,):
                self.events_table.selection_set(target_iid)
        self._update_row_action_states()

        info = calculate_event_info(str(record["event_date"]))
        notes_part = f" — Notes: {record['notes']}" if str(record["notes"]).strip() else ""
        self.detail_bar_label.configure(
            text=f"{record['name']} · {record['category']} · {info.display_date}{notes_part}",
            fg=c["text"],
        )
        self._set_status(f"Selected '{record['name']}'")

    def _refresh_sidebar_and_spotlight(
        self, records: list[dict[str, object]], today: date
    ) -> None:
        c = self.colors
        total = len(records)
        self.summary_total_label.configure(
            text=f"{total} saved {'date' if total == 1 else 'dates'}"
        )

        if not records:
            self.next_up_name_label.configure(text="No dates yet")
            self.next_up_detail_label.configure(
                text="Add a date to start tracking.", fg=c["muted_text"]
            )
            self.summary_soon_label.configure(text="0 within 30 days")

            self.spotlight_today_title.configure(text="Nothing today")
            self.spotlight_today_sub.configure(text="No celebrations scheduled for today.")
            self.spotlight_week_title.configure(text="0 upcoming")
            self.spotlight_week_sub.configure(text="Your next 7 days are clear.")
            self.spotlight_milestone_title.configure(text="None yet")
            self.spotlight_milestone_sub.configure(text="Add a year to track turning ages.")
            return

        upcoming: list[tuple[EventDateInfo, dict[str, object]]] = [
            (calculate_event_info(str(r["event_date"]), reference_date=today), r)
            for r in records
        ]
        upcoming.sort(key=lambda pair: (pair[0].days_remaining, str(pair[1]["name"]).lower()))

        soon_30 = sum(1 for info, _r in upcoming if info.days_remaining <= 30)
        self.summary_soon_label.configure(text=f"{soon_30} within 30 days")

        next_info, next_record = upcoming[0]
        self.next_up_name_label.configure(text=str(next_record["name"]))
        self.next_up_detail_label.configure(
            text=f"{next_info.countdown_label} ({next_info.next_occurrence.strftime('%d/%m/%Y')})",
            fg=c["success"] if next_info.days_remaining <= 7 else c["muted_text"],
        )

        today_events = [(info, r) for info, r in upcoming if info.days_remaining == 0]
        if not today_events:
            self.spotlight_today_title.configure(text="Nothing today")
            self.spotlight_today_sub.configure(
                text=f"Next up: {next_record['name']} ({next_info.countdown_label})"
            )
        elif len(today_events) == 1:
            info0, rec0 = today_events[0]
            age_part = f" · Turns {info0.turning_age}" if info0.turning_age is not None else ""
            self.spotlight_today_title.configure(text=str(rec0["name"]))
            self.spotlight_today_sub.configure(text=f"{rec0['category']}{age_part}")
        else:
            names = ", ".join(str(r["name"]) for _i, r in today_events[:2])
            extra = f" +{len(today_events) - 2} more" if len(today_events) > 2 else ""
            self.spotlight_today_title.configure(text=f"{len(today_events)} celebrations today")
            self.spotlight_today_sub.configure(text=f"{names}{extra}")

        week_events = [(info, r) for info, r in upcoming if 0 <= info.days_remaining <= 7]
        if not week_events:
            self.spotlight_week_title.configure(text="0 upcoming")
            self.spotlight_week_sub.configure(text="No events in the next 7 days.")
        else:
            soon_info, soon_rec = week_events[0]
            self.spotlight_week_title.configure(
                text=f"{len(week_events)} {'date' if len(week_events) == 1 else 'dates'}"
            )
            self.spotlight_week_sub.configure(
                text=f"Closest: {soon_rec['name']} ({soon_info.countdown_label})"
            )

        milestone = self._find_next_milestone(upcoming)
        if milestone is None:
            self.spotlight_milestone_title.configure(text="No milestone upcoming")
            self.spotlight_milestone_sub.configure(
                text="Tracks 18, 21 & 5-year birthdays/anniversaries."
            )
        else:
            m_title, m_sub = milestone
            self.spotlight_milestone_title.configure(text=m_title)
            self.spotlight_milestone_sub.configure(text=m_sub)

    @staticmethod
    def _ordinal(number: int) -> str:
        if 10 <= number % 100 <= 20:
            suffix = "th"
        else:
            suffix = {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
        return f"{number}{suffix}"

    def _find_next_milestone(
        self, upcoming: list[tuple[EventDateInfo, dict[str, object]]]
    ) -> tuple[str, str] | None:
        birthday_milestones = {18, 21}
        for info, record in upcoming:
            age = info.turning_age
            if age is None or age <= 0:
                continue

            category_key = str(record["category"]).strip().lower()
            sub = f"{info.countdown_label} · {info.next_occurrence.strftime('%d/%m/%Y')}"

            if category_key == "birthday" and (age in birthday_milestones or age % 5 == 0):
                return f"{record['name']} turns {age}", sub

            if category_key == "anniversary" and (age == 1 or age % 5 == 0):
                return f"{record['name']} ({self._ordinal(age)} anniversary)", sub

        return None

    def _on_select_row(self, _event=None) -> None:
        selection = self.events_table.selection()
        if not selection:
            self.selected_event_id = None
            self._update_row_action_states()
            return
        self._select_event_by_id(int(selection[0]), sync_table=False)

    def _edit_selected_event(self) -> None:
        if self.selected_event_id is None:
            self._set_status("Select a row to edit.", error=True)
            return
        self._open_editor_dialog(self.selected_event_id)

    def _delete_selected_event(self) -> None:
        if self.selected_event_id is None:
            self._set_status("Select a date from the table first.", error=True)
            return

        record = self.db.get_event(self.selected_event_id)
        name = str(record["name"]) if record is not None else "this entry"
        if not messagebox.askyesno("Delete date", f"Delete '{name}'?"):
            return

        try:
            self.db.delete_event(self.selected_event_id)
        except (ValueError, RuntimeError) as exc:
            self._set_status(str(exc), error=True)
            return

        self.selected_event_id = None
        self.refresh_events()
        self._reset_detail_bar()
        self._set_status(f"Deleted '{name}'")

    def _reset_filters(self) -> None:
        self.search_var.set("")
        self.filter_category_var.set("All")
        self.timeframe_filter = "all"
        self._update_timeframe_chip_styles()
        self.refresh_events()
        self._set_status("Filters cleared")

    def _clear_selection(self) -> None:
        self.selected_event_id = None
        self.events_table.selection_remove(self.events_table.selection())
        self._update_row_action_states()
        self._reset_detail_bar()

    def _reset_detail_bar(self) -> None:
        c = self.colors
        self.detail_bar_label.configure(
            text="Tip: Click + Add Date (Ctrl+N) to record a date, or double-click any row to edit.",
            fg=c["muted_text"],
        )

    def _reset_form_vars(self, preset_date: date | None = None) -> None:
        target = preset_date or date.today()
        self.name_var.set("")
        self.category_var.set(CATEGORIES[0])
        self.month_var.set(MONTH_OPTIONS[target.month - 1])
        self.day_var.set(str(target.day))
        self.unknown_year_var.set(False)
        self.year_var.set(str(target.year))
        self.notes_var.set("")

    def _set_status(self, message: str, error: bool = False) -> None:
        c = self.colors
        self.status_label.configure(
            text=message,
            fg=c["error"] if error else c["success"],
        )

    def _close(self) -> None:
        self._close_editor_dialog()
        self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()
