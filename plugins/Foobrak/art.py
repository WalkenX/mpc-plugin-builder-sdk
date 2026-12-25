#!/usr/bin/env python3
"""Draws all of Foobrak's own pictures: page backgrounds, the gannet and voice counter, the sequencer cells, the
Sounds mode tile and the Track Edit icon.

The logo itself is logo/*.png; this script only places it.

    python3 plugins/Foobrak/art.py        (needs Pillow; only after changing the look or the factory patterns)
"""
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gannet as G  # noqa: E402
from gannet import A, BACK, BRICK, CREAM, EDGE, INK, MUSTARD, MUTED, ORANGE, PANEL, STRIPES, TEAL, UNLIT  # noqa: E402

ASSETS = os.path.join(HERE, "assets")
VOICES = 16
LOGO_STRIPES = (70.2, 72.8, 75.45, 77.95, 80.44)      # where the stripes of the logo fall on the Sounds mode tile

# The step editor's grid, also used by make_skin.py: 16 columns, one row per value (top row first).
COL_X, COL_STEP, CELL_W = 116, 72, 64
ROW_Y = 46
SLOT_H = 56
EDITORS = {     # page -> part of the parameter name, row pitch, y of the sequence buttons, rows (value index, label, cell)
    "STEPS":  ("Type", 68, 396, [(2, "ACCENT", "accent"), (1, "NOTE", "note"), (3, "CHORD", "chord"), (4, "HOLD", "hold"), (0, "REST", "rest")]),
    "NOTES":  ("Note", 62, 494, [(6, "6", "6"), (5, "5", "5"), (4, "4", "4"), (3, "3", "3"), (2, "2", "2"), (1, "1", "1"), (0, "AUTO", "auto")]),
    "OCTAVE": ("Oct", 68, 396, [(3, "+2", "+2"), (2, "+1", "+1"), (1, "0", "0"), (0, "-1", "-1")]),
}
RESET_BOX, CLEAR_BOX = (343, 518, 278, 66), (663, 518, 278, 66)


def path(name):
    return os.path.join(ASSETS, name)


def patterns():
    """(name, steps) of the factory patterns, read from the C++ table."""
    with open(os.path.join(HERE, "src", "arp.h"), encoding="utf-8") as f:
        found = re.findall(r'\{"([^"]+)",\s*"([xXoc.\-]{16})"\}', f.read())
    if len(found) != 16:
        sys.exit("art: expected 16 patterns in arp.h, found %d" % len(found))
    return found


# ---- pages ------------------------------------------------------------------------------------------------------
def page(headings, colour=MUSTARD, columns=None):
    """A page background: a panel behind each column, its heading above, and four thin stripes along the bottom."""
    c = A.Canvas(A.PAGE_W, A.PAGE_H, BACK)
    for i, h in enumerate(headings):
        if h is None:
            continue
        c.panel(A.column_rect(i), radius=14, fill=PANEL)
        if h:
            c.heading(h, A.SLOT_X[i] + 4, 6, colour=colour, size=22)
    for k, s in enumerate(STRIPES):
        c.rect((0, 616 + 3 * k, A.PAGE_W, 3), s)
    return c


def sunburst(c, cx, cy, r, step):
    for k, s in enumerate(STRIPES):
        c.dot(cx, cy, r - k * step, s)


def logo(c, name, x, y, w):
    """One of the logo's pictures, w pixels wide."""
    from PIL import Image
    img = Image.open(os.path.join(HERE, "logo", name)).convert("RGBA")
    img = img.resize((round(w * A.SS), round(w * A.SS * img.height / img.width)), Image.LANCZOS)
    c.img.paste(img, (round(x * A.SS), round(y * A.SS)), img)


def timbre_badge(c, number):
    """The free column of a MOD page: 1970s stripes turning a corner, with the timbre's number."""
    x, y, w, h = A.column_rect(3)
    art = A.Canvas(w, h, PANEL)
    for k, s in enumerate(STRIPES):
        r = 236 - 30 * k
        art.dot(w, 250, r, s)
        art.rect((w - r, 250, 30, h - 250), s)
    art.dot(w, 250, 116, PANEL)
    art.rect((w - 116, 250, 116, h - 250), PANEL)
    art.text(str(number), w - 58, h - 26, 130, CREAM, "Bold", "ms")
    paste(c, art, x, y, 14)


def paste(c, art, x, y, radius):
    """Put a drawing on a page with rounded corners."""
    from PIL import Image, ImageDraw
    mask = Image.new("L", art.img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, art.img.width - 1, art.img.height - 1), radius * A.SS, fill=255)
    c.img.paste(art.img, (int(x * A.SS), int(y * A.SS)), mask)


def bird_on_spring(c):
    x, y, w, h = A.column_rect(3)
    art = A.Canvas(w, h, PANEL)
    sunburst(art, w / 2 + 6, 186, 136, 20)
    G.draw(art, 22, 60, 0.92, 0.8)
    art.rect((0, 380, w, h - 380), PANEL)      # the bust stops at the collar the spring is fixed to
    turns = [(w / 2 + 8 + 58 * math.sin(t * math.pi / 12), 388 + t * 1.35) for t in range(0, 121)]
    art.line(turns, INK, 17)
    art.line(turns, "ffcfdcdc", 9)
    art.panel((52, 372, 236, 20), radius=8, fill=TEAL)
    art.panel((56, h - 30, w - 96, 60), radius=10, fill=TEAL)
    paste(c, art, x, y, 14)


def pages():
    page(["MASTER", "TIMBRE 1", "TIMBRE 2", ""]).save(path("bg_main.png"))
    for t, colour in ((1, ORANGE), (2, TEAL)):
        page(["OSC 1", "OSC 2", "OSC 3", "OSC 4"], colour).save(path("bg_osc%d.png" % t))
        page(["FILTER", "RESPONSE", "FILTER ENV", "AMP ENV"], colour).save(path("bg_filt%d.png" % t))
        c = page(["LFO 1", "LFO 2", "TEXTURE", None], colour)
        timbre_badge(c, t)
        c.save(path("bg_mod%d.png" % t))
    for a in (1, 5):
        page(["ROUTE %d" % (a + i) for i in range(4)]).save(path("bg_mtx%d.png" % a))
    c = page(["ARPEGGIO", "TIME", None, None])
    c.heading("SEQUENCES", 659, 6, colour=MUSTARD, size=22)
    c.save(path("bg_arp.png"))
    c = page(["SPRING REVERB", "SENDS", "PLAYING", None])
    bird_on_spring(c)
    c.save(path("bg_fx.png"))
    for name in EDITORS:
        editor_page(name).save(path("bg_%s.png" % name.lower()))


# ---- step editor ------------------------------------------------------------------------------------------------
def editor_page(name):
    _part, pitch, slots_y, rows = EDITORS[name]
    c = page([None] * 4)
    height = pitch * len(rows)
    for beat in range(4):
        c.panel((COL_X - 3 + beat * 4 * COL_STEP, 2, 4 * COL_STEP - 2, ROW_Y + height - 5), radius=10, fill=PANEL)
    for i in range(16):
        c.text(str(i + 1), COL_X + i * COL_STEP + CELL_W / 2, 31, 22, CREAM if i % 4 == 0 else MUTED, "SemiBold", "mm")
    for r, (_v, label, _cell) in enumerate(rows):
        c.text(label, 100, ROW_Y + r * pitch + (pitch - 8) / 2, 23, CREAM, "SemiBold", "rm")
    c.text("SEQ", 100, slots_y + SLOT_H / 2, 23, MUSTARD, "Bold", "rm")
    hint = {"NOTES": ("AUTO follows the arp mode.  1 is the lowest key you hold.", 582),
            "OCTAVE": ("Moves a step up or down by whole octaves.", 500)}.get(name)
    if hint:
        c.text(hint[0], COL_X, hint[1], 24, MUTED, "Regular", "lm")
    return c


def cell(kind, h, on):
    w = CELL_W
    c = A.Canvas(w, h)
    if not on:
        c.panel((0, 0, w, h), radius=9, fill="ff372e29")
        return c
    fill = {"accent": BRICK, "note": ORANGE, "chord": TEAL, "hold": MUSTARD, "rest": UNLIT, "auto": UNLIT, "0": UNLIT}.get(kind, ORANGE)
    if kind in ("+2", "+1"):
        fill = MUSTARD
    if kind == "-1":
        fill = TEAL
    c.panel((0, 0, w, h), radius=9, fill=fill)
    cx, cy = w / 2, h / 2
    if kind == "accent":
        c.line([(cx - 11, cy - 11), (cx + 12, cy), (cx - 11, cy + 11)], CREAM, 6)
    elif kind == "note":
        c.dot(cx, cy, 10, INK)
    elif kind == "chord":
        for k in (-1, 0, 1):
            c.panel((cx - 14, cy - 4 + 13 * k, 28, 8), radius=4, fill=INK)
    elif kind == "hold":
        c.panel((6, cy - 5, w - 12, 10), radius=5, fill=INK)
    elif kind == "rest":
        c.dot(cx, cy, 5, MUTED)
    elif kind == "auto":
        c.text("A", cx, cy, 26, CREAM, "SemiBold", "mm")
    else:
        c.text(kind, cx, cy, 28, CREAM if kind == "0" else INK, "Bold", "mm")
    return c


def label_button(text, w, h, on, size=26):
    c = A.Canvas(w, h)
    c.panel((1, 1, w - 2, h - 2), radius=11, fill=ORANGE if on else "ff372e29", outline=ORANGE if on else "ff5a4d43", width=2)
    c.text(text, w / 2, h / 2, size, INK if on else CREAM, "SemiBold", "mm")
    return c


def editor_parts():
    for _part, pitch, _y, rows in EDITORS.values():
        h = pitch - 8
        cell("", h, False).save(path("cell_off_%d.png" % h))
        for _v, _label, kind in rows:
            cell(kind, h, True).save(path("cell_%s_%d.png" % (kind.replace("+", "p").replace("-", "m"), h)))
    for i, (name, _steps) in enumerate(patterns()):
        for on, state in ((False, "off"), (True, "on")):
            label_button(str(i + 1), CELL_W, SLOT_H, on).save(path("slot%02d_%s.png" % (i, state)))
            c = label_button("", 146, 138, on)
            c.text(str(i + 1), 73, 54, 56, INK if on else (ORANGE if i % 2 == 0 else TEAL), "Bold", "mm")
            c.text(name, 73, 108, 25, INK if on else CREAM, "SemiBold", "mm")
            c.save(path("pat%02d_%s.png" % (i, state)))
    for on, state in ((False, "off"), (True, "on")):
        label_button("Factory pattern", 278, 66, on).save(path("reset_%s.png" % state))
        label_button("Clear all steps", 278, 66, on).save(path("clear_%s.png" % state))
    # The running light: frame 0 dark, frame n lights column n.
    frames = []
    for n in range(17):
        c = A.Canvas(15 * COL_STEP + CELL_W, 10)
        for i in range(16):
            c.panel((i * COL_STEP + 4, 1, CELL_W - 8, 8), radius=4, fill=MUSTARD if i + 1 == n else UNLIT)
        frames.append(c)
    A.film_strip(frames, path("playing.png"))


# ---- MAIN: the gannet sings louder as more voices sound -----------------------------------------------------------
def main_card():
    birds, counts = [], []
    for n in range(VOICES + 1):
        c = A.Canvas(278, 330, PANEL)
        sunburst(c, 146, 150, 130, 18)
        G.draw(c, -6, 12, 1.0, min(1.0, n / 6.0))
        birds.append(c)
        c = A.Canvas(278, 229, PANEL)
        c.rect((0, 0, 278, 4), INK)
        c.text(str(n), 102, 45, 68, ORANGE if n else CREAM, "Bold", "rm")
        c.text("VOICES", 118, 32, 23, CREAM, "SemiBold", "lm")
        c.text("OF %d" % VOICES, 118, 58, 23, MUTED, "SemiBold", "lm")
        for i in range(VOICES):
            c.panel((21 + (i % 8) * 30, 84 + (i // 8) * 30, 25, 23), radius=6, fill=STRIPES[3 - i // 4] if i < n else UNLIT)
        logo(c, "foobrak-logo-fond-fonce.png", 14, 156, 250)
        counts.append(c)
    A.film_strip(birds, path("gannet.png"))
    A.film_strip(counts, path("voices.png"))


# ---- Sounds mode tile and Track Edit icon -------------------------------------------------------------------------
def browser_images():
    from PIL import Image, ImageDraw
    out = os.path.join(HERE, "browser_images")
    os.makedirs(out, exist_ok=True)

    c = A.Canvas(270, 110, BACK)
    logo(c, "foobrak-logo-fond-fonce.png", 12, 25, 252)
    for k, s in enumerate((TEAL, MUSTARD, ORANGE, BRICK)):      # the logo's stripes start at the tile's edge
        c.rect((0, LOGO_STRIPES[k], 13, LOGO_STRIPES[k + 1] - LOGO_STRIPES[k]), s)
    img = c.image()
    mask = Image.new("L", (1080, 440), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, 1079, 439), 16, fill=255)
    img.putalpha(mask.resize((270, 110), Image.LANCZOS))
    img.save(os.path.join(out, "soundsmode.png"))
    icon = A.Canvas(256, 256, BRICK)
    logo(icon, "foobrak-embleme.png", -16, 0, 274)
    _icon, info = A.track_edit_icon(icon, os.path.join(out, "trackedit.png"))
    print("art: icon", {k: v if isinstance(v, bool) else round(v, 1) for k, v in info.items()})


def main():
    if os.path.isdir(ASSETS):
        for f in os.listdir(ASSETS):          # everything in assets/ is drawn by this script
            os.remove(os.path.join(ASSETS, f))
    pages()
    editor_parts()
    main_card()
    browser_images()
    print("art: %d pictures" % len(os.listdir(ASSETS)))


if __name__ == "__main__":
    main()
