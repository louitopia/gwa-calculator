#!/usr/bin/env python3
"""UM GWA Calculator: a desktop app for University of Mindanao students."""

import re
import tkinter as tk
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

INK, PAPER, LINE = "#241110", "#fffaf0", "#eadfca"
MAROON, GOLD = "#b02b26", "#f8d51e"  # from the UM seal
MUTED, CREAM, TRACK = "#7d6b63", "#ffe9c2", "#7f1d1a"
FONT = "Helvetica"


def font(size, bold=False):
    return (FONT, size, "bold" if bold else "normal")


def text(parent, value="", size=11, color=INK, bold=False, **options):
    return tk.Label(parent, text=value, bg=parent["bg"], fg=color,
                    font=font(size, bold), **options)


def button(parent, value, command, bg=MAROON, fg=PAPER, **options):
    # A Label keeps its colors on every OS; tk.Button does not on macOS.
    widget = tk.Label(parent, text=value, bg=bg, fg=fg, cursor="hand2",
                      font=font(11, True), **options)
    widget.bind("<Button-1>", lambda event: command())
    return widget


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


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("UM GWA Calculator")
        self.geometry("900x580")
        self.minsize(860, 540)
        self.configure(bg=PAPER)
        self.subjects = []  # (name, grade, units)
        self.grade = Decimal("4.0")
        self.units = 3
        self.build_score()
        self.build_main()
        self.pick_grade(self.grade)
        self.refresh()

    def build_score(self):
        side = tk.Frame(self, bg=MAROON, width=300, padx=32, pady=24)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        logo_file = Path(__file__).with_name("um_logo_small.png")
        if logo_file.exists():
            self.logo = tk.PhotoImage(file=str(logo_file))
            tk.Label(side, image=self.logo, bg=MAROON, bd=0).pack(anchor="w")
        text(side, "UNIVERSITY OF MINDANAO", 9, GOLD, True).pack(anchor="w", pady=(10, 0))
        text(side, "GWA Calculator", 18, PAPER, True).pack(anchor="w", pady=2)

        self.stats = text(side, size=11, color=CREAM, justify="left")
        self.stats.pack(side="bottom", anchor="w")
        self.meter = tk.Canvas(side, height=8, bg=TRACK, highlightthickness=0)
        self.meter.pack(side="bottom", fill="x", pady=16)
        self.meter.bind("<Configure>", lambda event: self.draw_meter())
        self.score = text(side, size=60, color=GOLD, bold=True)
        self.score.pack(side="bottom", anchor="w")
        text(side, "YOUR GWA", 9, CREAM, True).pack(side="bottom", anchor="w")

    def build_main(self):
        main = tk.Frame(self, bg=PAPER, padx=36, pady=28)
        main.pack(side="left", fill="both", expand=True)

        text(main, "SUBJECT", 9, MUTED, True).pack(anchor="w")
        self.name = tk.Entry(main, font=font(16), bg=PAPER, fg=INK,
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

        header = tk.Frame(main, bg=PAPER)
        header.pack(fill="x")
        text(header, "YOUR SUBJECTS", 9, MUTED, True).pack(side="left")
        button(header, "Clear all", self.clear, PAPER, MUTED).pack(side="right")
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
            chip.config(bg=MAROON if grade == value else LINE,
                        fg=GOLD if grade == value else INK)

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
        self.refresh()

    def remove(self, index):
        del self.subjects[index]
        self.refresh()

    def clear(self):
        self.subjects.clear()
        self.warn("")
        self.refresh()

    def warn(self, value):
        self.message.config(text=value)

    def draw_meter(self):
        self.meter.delete("all")
        if self.subjects:
            gwa = compute_gwa(self.subjects)[0]
            width = self.meter.winfo_width() * float(gwa) / 4
            self.meter.create_rectangle(0, 0, width, 8, fill=GOLD, width=0)

    def refresh(self):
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
            text(line, f"{grade:.1f}", 14, bold=True, width=4).pack(side="right")
            text(line, f"{units} units" if units != 1 else "1 unit",
                 10, MUTED).pack(side="right", padx=16)
            short = name if len(name) <= 28 else name[:27] + "\u2026"
            text(line, short, 12).pack(side="left")
            tk.Frame(row, bg=LINE, height=1).pack(fill="x")

        if not self.subjects:
            text(self.rows, "Nothing yet. Add your first subject.",
                 color=MUTED).pack(anchor="w", pady=14)
            self.score.config(text="-.--")
            self.stats.config(text="Scale: 4.0 is the highest")
        else:
            gwa, total_units, total_points = compute_gwa(self.subjects)
            self.score.config(text=str(gwa))
            count = len(self.subjects)
            self.stats.config(
                text=f"{count} subject{'s' if count != 1 else ''}\n"
                     f"{total_units} units  |  {total_points:.1f} points")
        self.draw_meter()


if __name__ == "__main__":
    App().mainloop()
