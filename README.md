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

## Disclaimer

This is just my personal project out of boredom. 
