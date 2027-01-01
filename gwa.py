#!/usr/bin/env python3
"""UM GWA Calculator: a desktop app for University of Mindanao students."""

import json
import random
import re
import sys
import tkinter as tk
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from tkinter import font as tkfont
from tkinter import messagebox

INK, PAPER, LINE = "#241110", "#fffaf0", "#eadfca"
MAROON, GOLD = "#b02b26", "#f8d51e"  # from the UM seal
MUTED, CREAM, TRACK = "#7d6b63", "#ffe9c2", "#7f1d1a"
FLASH = "#fce88a"

# The first font installed on the computer is used.
HEADING_FONTS = ("Georgia", "DejaVu Serif", "Times New Roman")
BODY_FONTS = ("Poppins", "Trebuchet MS", "DejaVu Sans", "Helvetica")
FONTS = {"heading": HEADING_FONTS[0], "body": BODY_FONTS[-1]}


GRADES = {
    Decimal("4.0"): ("A", "High Distinction"),
    Decimal("3.5"): ("B+", "Distinction"),
    Decimal("3.0"): ("B-", "Very Good"),
    Decimal("2.5"): ("C+", "Good"),
    Decimal("2.0"): ("C-", "Average"),
    Decimal("1.0"): ("F", "Fail"),
}

# PE (including PAHF and GPE), NSTP and CAED 500 are not part of the GWA.
EXCLUDED = re.compile(
    r"^\s*((PE|PAHF|GPE|NSTP)(?![A-Z])|CAED\s*500|PHYSICAL EDUCATION)",
    re.IGNORECASE,
)


def compute_gwa(subjects):
    total_units = sum(u for _, _, u in subjects)
    total_points = sum(g * u for _, g, u in subjects)
    gwa = (total_points / total_units).quantize(Decimal("0.01"), ROUND_HALF_UP)
    return gwa, total_units, total_points


# Grades are saved beside the app (beside the .exe if built with PyInstaller).
APP_FILE = sys.executable if getattr(sys, "frozen", False) else __file__
SAVE_FILE = Path(APP_FILE).resolve().with_name("grades.json")


def load_semesters():
    """Return (semesters, current index). Raises ValueError for a damaged file."""
    if not SAVE_FILE.exists():
        return [[]], 0
    try:
        data = json.loads(SAVE_FILE.read_text(encoding="utf-8"))
        semesters = []
        for saved in data["semesters"]:
            subjects = []
            for name, grade, units in saved:
                grade, units = Decimal(grade), Decimal(units)
                if grade not in GRADES or not 0 < units <= 12:
                    raise ValueError("invalid grade or units")
                subjects.append((str(name), grade, units))
            semesters.append(subjects)
        semesters = semesters or [[]]
        current = min(max(int(data.get("current", 0)), 0), len(semesters) - 1)
    except (KeyError, TypeError, ArithmeticError) as error:
        raise ValueError(error) from error
    return semesters, current


def save_semesters(semesters, current):
    data = {
        "current": current,
        "semesters": [[[n, str(g), str(u)] for n, g, u in subjects]
                      for subjects in semesters],
    }
    # Write a temporary file first so a crash can't leave a half-written save.
    temp = SAVE_FILE.with_suffix(".tmp")
    temp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    temp.replace(SAVE_FILE)


def choose_fonts():
    installed = set(tkfont.families())
    for key, choices in (("heading", HEADING_FONTS), ("body", BODY_FONTS)):
        FONTS[key] = next((f for f in choices if f in installed), choices[-1])


def font(size, bold=False, kind="body"):
    return (FONTS[kind], size, "bold" if bold else "normal")


def blend(start, end, amount):
    """Mix two hex colors. 0 gives start, 1 gives end."""
    a = [int(start[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(end[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * amount):02x}" for x, y in zip(a, b))


def text(parent, value="", size=11, color=INK, bold=False, kind="body", **options):
    return tk.Label(parent, text=value, bg=parent["bg"], fg=color,
                    font=font(size, bold, kind), **options)


def button(parent, value, command, bg=MAROON, fg=PAPER, **options):
    # A Label keeps its colors on every OS; tk.Button does not on macOS.
    widget = tk.Label(parent, text=value, bg=bg, fg=fg, cursor="hand2",
                      font=font(11, True), **options)
    widget.base = bg
    widget.bind("<Enter>", lambda e: widget.config(bg=blend(widget.base, GOLD, 0.25)))
    widget.bind("<Leave>", lambda e: widget.config(bg=widget.base))
    widget.bind("<Button-1>", lambda e: command())
    return widget


class ScorePanel(tk.Canvas):
    """The animated maroon side panel."""

    def __init__(self, parent):
        super().__init__(parent, width=300, bg=MAROON, highlightthickness=0)
        self.shown = self.target = 0.0
        self.final = "-.--"
        self.confetti = []

        # Drawn first so the sparkles float behind everything else.
        self.sparks = []
        for _ in range(28):
            x, y, r = random.uniform(0, 300), random.uniform(0, 600), random.uniform(1, 3)
            item = self.create_oval(x - r, y - r, x + r, y + r, width=0,
                                    fill=blend(MAROON, GOLD, random.uniform(0.2, 0.6)))
            self.sparks.append((item, random.uniform(0.2, 0.9)))

        logo_file = Path(__file__).with_name("um_logo_small.png")
        if logo_file.exists():
            self.logo = tk.PhotoImage(file=str(logo_file))
            seal = self.create_image(32, 24, image=self.logo, anchor="nw")
            self.tag_bind(seal, "<Button-1>", lambda e: self.celebrate())

        def write(y, value, color, size, bold=False, kind="body"):
            return self.create_text(32, y, text=value, fill=color, anchor="nw",
                                    font=font(size, bold, kind))

        write(184, "UNIVERSITY OF MINDANAO", GOLD, 9, True)
        write(206, "GWA Calculator", PAPER, 18, True, "heading")
        self.caption = write(0, "THIS SEMESTER", CREAM, 9, True)
        self.score = write(0, "-.--", GOLD, 54, True, "heading")
        self.mood = write(0, "", PAPER, 11, True)
        self.track = self.create_rectangle(0, 0, 0, 0, fill=TRACK, width=0)
        self.fill = self.create_rectangle(0, 0, 0, 0, fill=GOLD, width=0)
        self.stats = write(0, "", CREAM, 10)
        self.overall = write(0, "", GOLD, 12, True)
        self.bind("<Configure>", self.arrange)
        self.tick()

    def arrange(self, event=None):
        h = self.winfo_height()
        self.coords(self.caption, 32, h - 270)
        self.coords(self.score, 32, h - 248)
        self.coords(self.mood, 32, h - 150)
        self.coords(self.track, 32, h - 120, 268, h - 110)
        self.coords(self.stats, 32, h - 94)
        self.coords(self.overall, 32, h - 40)
        self.draw_meter()

    def draw_meter(self):
        h = self.winfo_height()
        self.coords(self.fill, 32, h - 120, 32 + 236 * self.shown / 4, h - 110)

    def update_score(self, gwa, stats, mood, overall):
        self.target = float(gwa) if gwa is not None else 0.0
        self.final = str(gwa) if gwa is not None else "-.--"
        self.itemconfig(self.stats, text=stats)
        self.itemconfig(self.mood, text=mood)
        self.itemconfig(self.overall, text=overall)

    def celebrate(self):
        for _ in range(70):
            x, y = 150, self.winfo_height() - 190
            item = self.create_rectangle(
                x, y, x + random.randint(4, 8), y + random.randint(4, 10), width=0,
                fill=random.choice((GOLD, PAPER, CREAM, "#ff8a65")))
            self.confetti.append([item, random.uniform(-6, 6), random.uniform(-13, -3)])

    def tick(self):
        height = max(self.winfo_height(), 540)

        for item, speed in self.sparks:
            self.move(item, 0, -speed)
            if self.coords(item)[3] < 0:
                self.move(item, 0, height)

        # Count the number up or down toward the real GWA.
        if abs(self.target - self.shown) > 0.005:
            self.shown += (self.target - self.shown) * 0.15
            self.itemconfig(self.score, text=f"{self.shown:.2f}")
        else:
            self.shown = self.target
            self.itemconfig(self.score, text=self.final)
        self.draw_meter()

        for piece in self.confetti[:]:
            item, dx, dy = piece
            self.move(item, dx, dy)
            piece[2] = dy + 0.5  # gravity
            if self.coords(item)[1] > height:
                self.delete(item)
                self.confetti.remove(piece)

        self.after(30, self.tick)

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("UM GWA Calculator")
        self.geometry("900x640")
        self.minsize(860, 600)
        self.configure(bg=PAPER)
        choose_fonts()
        problem = ""
        try:
            self.semesters, self.current = load_semesters()
        except (OSError, ValueError):
            self.semesters, self.current = [[]], 0
            problem = "Couldn't read grades.json. A copy is kept as grades.bak.json."
            try:
                SAVE_FILE.replace(SAVE_FILE.with_name("grades.bak.json"))
            except OSError:
                problem = "Couldn't read grades.json. Close the app and check the file."
        self.subjects = self.semesters[self.current]  # (name, grade, units)
        self.grade = Decimal("4.0")
        self.units = 3
        self.panel = ScorePanel(self)
        self.panel.pack(side="left", fill="y")
        self.build_main()
        self.pick_grade(self.grade)
        self.refresh()
        self.warn(problem)

    def build_main(self):
        main = tk.Frame(self, bg=PAPER, padx=36, pady=28)
        main.pack(side="left", fill="both", expand=True)

        text(main, "SUBJECT", 9, MUTED, True).pack(anchor="w")
        self.name = tk.Entry(main, font=font(16, kind="heading"), bg=PAPER, fg=INK,
                             insertbackground=MAROON, relief="flat",
                             highlightthickness=0)
        self.name.pack(fill="x", pady=(6, 4))
        self.name.bind("<Return>", lambda event: self.add())
        tk.Frame(main, bg=MAROON, height=2).pack(fill="x")

        controls = tk.Frame(main, bg=PAPER)
        controls.pack(fill="x", pady=(18, 0))
        text(controls, "GRADE", 9, MUTED, True).grid(row=0, column=0, sticky="w")
        text(controls, "UNITS", 9, MUTED, True).grid(row=0, column=1, sticky="w", padx=20)

        chips = tk.Frame(controls, bg=PAPER)
        chips.grid(row=1, column=0, sticky="w", pady=6)
        self.chips = {}
        for value in GRADES:
            chip = button(chips, str(value), lambda v=value: self.pick_grade(v),
                          width=4, pady=7)
            chip.pack(side="left", padx=(0, 4))
            self.chips[value] = chip


        stepper = tk.Frame(controls, bg=LINE)
        stepper.grid(row=1, column=1, padx=20)
        button(stepper, "-", lambda: self.step(-1), LINE, INK,
               width=3, pady=7).pack(side="left")
        self.units_label = text(stepper, self.units, 12, bold=True, width=3)
        self.units_label.pack(side="left")
        button(stepper, "+", lambda: self.step(1), LINE, INK,
               width=3, pady=7).pack(side="left")

        button(main, "Add subject", self.add, pady=10).pack(fill="x", pady=(14, 0))
        self.message = text(main, color=MAROON, size=10)
        self.message.pack(anchor="w", pady=4)

        bar = tk.Frame(main, bg=PAPER)
        bar.pack(fill="x", pady=(0, 10))
        text(bar, "SEMESTER", 9, MUTED, True).pack(side="left", anchor="n", pady=6)
        button(bar, "Delete", self.delete_semester, PAPER, MUTED,
               pady=4).pack(side="right", anchor="n")
        button(bar, "+ New", self.new_semester, LINE, INK,
               padx=8, pady=4).pack(side="right", anchor="n", padx=6)
        self.tabs = tk.Frame(bar, bg=PAPER)
        self.tabs.pack(side="left", padx=10)

        header = tk.Frame(main, bg=PAPER)
        header.pack(fill="x")
        text(header, "YOUR SUBJECTS", 9, MUTED, True).pack(side="left")
        button(header, "Clear semester", self.clear, PAPER, MUTED).pack(side="right")
        tk.Frame(main, bg=LINE, height=1).pack(fill="x", pady=(6, 0))

        self.canvas = tk.Canvas(main, bg=PAPER, highlightthickness=0, height=100)
        self.canvas.pack(fill="both", expand=True)
        self.rows = tk.Frame(self.canvas, bg=PAPER)
        window = self.canvas.create_window(0, 0, window=self.rows, anchor="nw")
        self.canvas.bind("<Configure>",
                         lambda e: self.canvas.itemconfig(window, width=e.width))
        self.rows.bind("<Configure>", lambda e: self.canvas.config(
            scrollregion=(0, 0, e.width, e.height)))
        self.bind_all("<MouseWheel>", lambda e: self.scroll(-1 if e.delta > 0 else 1))
        self.bind_all("<Button-4>", lambda e: self.scroll(-1))
        self.bind_all("<Button-5>", lambda e: self.scroll(1))
        self.name.focus()

    def scroll(self, direction):
        if self.rows.winfo_height() > self.canvas.winfo_height():
            self.canvas.yview_scroll(direction, "units")

    def pick_grade(self, value):
        self.grade = value
        for grade, chip in self.chips.items():
            chip.base = MAROON if grade == value else LINE
            chip.config(bg=chip.base, fg=GOLD if grade == value else INK)

    def step(self, change):
        self.units = min(12, max(1, self.units + change))
        self.units_label.config(text=self.units)

    def add(self):
        name = self.name.get().strip()
        if not name:
            return self.warn("Type a subject name first.")
        if EXCLUDED.match(name):
            return self.warn(f"{name} isn't counted in the GWA, so it wasn't added.")
        self.subjects.append((name, self.grade, Decimal(self.units)))
        self.name.delete(0, "end")
        self.name.focus()
        self.warn("")
        self.save()
        self.refresh()
        newest = self.rows.winfo_children()[-1]
        self.flash(newest)
        self.after(50, lambda: self.canvas.yview_moveto(1) if
                   self.rows.winfo_height() > self.canvas.winfo_height() else None)
        if compute_gwa(self.subjects)[0] >= Decimal("3.5"):
            self.panel.celebrate()

    def flash(self, row, step=0):
        """Highlight a new row, then fade it back to the paper color."""
        if not row.winfo_exists():
            return
        color = blend(FLASH, PAPER, step / 20)
        line = row.winfo_children()[0]
        for widget in (line, *line.winfo_children()):
            widget.config(bg=color)
            if hasattr(widget, "base"):
                widget.base = color
        if step < 20:
            self.after(40, lambda: self.flash(row, step + 1))

    def shake(self, offsets=(12, 0, 9, 0, 5, 0)):
        if offsets:
            self.message.pack_configure(padx=(offsets[0], 0))
            self.after(45, lambda: self.shake(offsets[1:]))

    def remove(self, index):
        del self.subjects[index]
        self.save()
        self.refresh()

    def clear(self):
        if not self.subjects or not messagebox.askyesno(
                "Clear semester",
                f"Remove all subjects in Semester {self.current + 1}?"):
            return
        self.subjects.clear()
        self.warn("")
        self.save()
        self.refresh()

    def show_semester(self, index):
        self.current = index
        self.subjects = self.semesters[index]
        self.warn("")
        self.save()
        self.refresh()

    def new_semester(self):
        if not self.semesters[-1]:  # reuse an empty last semester
            return self.show_semester(len(self.semesters) - 1)
        self.semesters.append([])
        self.show_semester(len(self.semesters) - 1)

    def delete_semester(self):
        if self.subjects and not messagebox.askyesno(
                "Delete semester",
                f"Delete Semester {self.current + 1} and its subjects? "
                "Later semesters will be renumbered."):
            return
        del self.semesters[self.current]
        if not self.semesters:
            self.semesters.append([])
        self.show_semester(min(self.current, len(self.semesters) - 1))

    def draw_tabs(self):
        for child in self.tabs.winfo_children():
            child.destroy()
        for index in range(len(self.semesters)):
            active = index == self.current
            tab = button(self.tabs, str(index + 1),
                         lambda i=index: self.show_semester(i),
                         MAROON if active else LINE, GOLD if active else INK,
                         width=3, pady=4)
            tab.grid(row=index // 6, column=index % 6, padx=(0, 4), pady=(0, 4))

    def save(self):
        try:
            save_semesters(self.semesters, self.current)
        except OSError:
            self.warn("Couldn't save your grades. Check the folder's permissions.")

    def warn(self, value):
        self.message.config(text=value)
        if value:
            self.shake()

    def refresh(self):
        self.draw_tabs()
        for child in self.rows.winfo_children():
            child.destroy()
        self.canvas.yview_moveto(0)

        for index, (name, grade, units) in enumerate(self.subjects):
            row = tk.Frame(self.rows, bg=PAPER)
            row.pack(fill="x")
            line = tk.Frame(row, bg=PAPER, pady=9)
            line.pack(fill="x")
            button(line, "\u00d7", lambda i=index: self.remove(i),
                   PAPER, MUTED, width=2).pack(side="right")
            text(line, f"{grade:.1f}", 14, MAROON, True, "heading", width=4).pack(side="right")
            text(line, f"{units} units" if units != 1 else "1 unit",
                 10, MUTED).pack(side="right", padx=16)
            short = name if len(name) <= 28 else name[:27] + "\u2026"
            text(line, short, 12).pack(side="left")
            tk.Frame(row, bg=LINE, height=1).pack(fill="x")

        every = [subject for semester in self.semesters for subject in semester]
        overall = ""
        if every:
            cumulative = compute_gwa(every)[0]
            overall = f"Cumulative GWA: {cumulative}"

        if not self.subjects:
            text(self.rows, "Nothing yet. Add a subject to this semester.",
                 color=MUTED).pack(anchor="w", pady=14)
            self.panel.update_score(None, "Scale: 4.0 is the highest", "", overall)
        else:
            gwa, total_units, total_points = compute_gwa(self.subjects)
            count = len(self.subjects)
            stats = (f"{count} subject{'s' if count != 1 else ''}\n"
                     f"{total_units} units  |  {total_points:.1f} points")
            self.panel.update_score(gwa, stats, (gwa), overall)


if __name__ == "__main__":
    App().mainloop()