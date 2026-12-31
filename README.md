# UM GWA Calculator

A desktop app that computes your General Weighted Average (GWA) at the University of Mindanao.

## Features

- Two-panel layout with a large live GWA
- One-click grade buttons
- Add and remove subjects in one click
- Skips PE, PAHF, GPE, NSTP and CAED 500 automatically
- Checks for missing subject names

## Run it

```bash
python gwa.py
```

It uses Tkinter, which comes with most Python installs. On Ubuntu or Debian, install it with `sudo apt install python3-tk` if needed.

## Formula

`GWA = sum(grade x units) / sum(units)`

## Grading scale

| Percentage | Grade | Letter |
|---|---|---|
| 96-100 | 4.0 | A |
| 90-95 | 3.5 | B+ |
| 85-89 | 3.0 | B- |
| 80-84 | 2.5 | C+ |
| 75-79 | 2.0 | C- |
| Below 75 | 1.0 | F |

## Disclaimer

This is just my personal project out of boredom. The University of Mindanao seal belongs to the university. Confirm your official GWA with the university registrar.
