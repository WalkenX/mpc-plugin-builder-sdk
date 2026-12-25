#!/usr/bin/env python3
"""Draws MaKack's own pictures into assets/: the voice counter and the 16 arpeggiator pattern buttons.

    python3 plugins/MaKack/art.py        (needs Pillow; only after changing the look or the patterns)
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
import skin_art as A  # noqa: E402

ASSETS = os.path.join(HERE, "assets")
ACCENT, TEXT, MUTED = "ffffa21a", "ffffffff", "ffb0b0b4"
PANEL, EDGE, UNLIT = "ff29292c", "ff3c3c40", "ff4a4a4f"
VOICES = 16
BUTTON_W, BUTTON_H = 146, 138           # also used by make_skin.py


def patterns():
    """(name, steps) of every pattern, read from the C++ table so that picture and sound always agree."""
    with open(os.path.join(HERE, "src", "arp.h"), encoding="utf-8") as f:
        found = re.findall(r'\{"([^"]+)",\s*"([xXoc.\-]{16})"\}', f.read())
    if len(found) != 16:
        sys.exit("art: expected 16 patterns in arp.h, found %d" % len(found))
    return found


def voice_frame(n):
    c = A.Canvas(278, 258)
    c.panel((0, 0, 278, 258), radius=14, fill=PANEL, outline=EDGE)
    c.text("VOICES", 139, 14, 24, MUTED, "SemiBold", "ma", spacing=2)
    c.text(str(n), 139, 100, 84, ACCENT if n else TEXT, "Bold", "mm")
    c.text("of %d" % VOICES, 139, 162, 24, MUTED, "Regular", "mm")
    for i in range(VOICES):                          # one light per voice, two rows of eight
        x, y = 22 + (i % 8) * 30, 186 + (i // 8) * 30
        c.panel((x, y, 24, 22), radius=5, fill=ACCENT if i < n else UNLIT)
    return c


def pattern_button(name, steps, on):
    c = A.Canvas(BUTTON_W, BUTTON_H)
    c.panel((1, 1, BUTTON_W - 2, BUTTON_H - 2), radius=12, fill=ACCENT if on else PANEL, outline=ACCENT if on else EDGE, width=2)
    ink, faint = ("ff1a1208", "50000000") if on else (TEXT, UNLIT)
    c.text(name, BUTTON_W / 2, 14, 25, ink, "SemiBold", "ma")
    # The 16 steps in two rows of eight: tall = accent, wide = held, double = chord, raised = octave up.
    for i, s in enumerate(steps):
        x, base = 10 + (i % 8) * 16, 88 + (i // 8) * 36
        h = {"X": 26, "x": 17, "o": 17, "c": 26}.get(s, 0)
        if s == ".":
            c.panel((x + 3, base - 6, 7, 5), radius=2, fill=faint)
        elif s == "-":
            c.panel((x - 6, base - 8, 19, 7), radius=2, fill=ink)
        elif s == "c":
            for k in range(3):
                c.panel((x, base - 26 + k * 9, 13, 7), radius=2, fill=ink)
        else:
            c.panel((x, base - h - (9 if s == "o" else 0), 13, h), radius=3, fill=ink)
    return c


def main():
    A.film_strip([voice_frame(n) for n in range(VOICES + 1)], os.path.join(ASSETS, "voices.png"))
    for i, (name, steps) in enumerate(patterns()):
        for on in (False, True):
            pattern_button(name, steps, on).save(os.path.join(ASSETS, "pat%02d_%s.png" % (i, "on" if on else "off")))
    print("art: voice counter and %d pattern buttons" % len(patterns()))


if __name__ == "__main__":
    main()
