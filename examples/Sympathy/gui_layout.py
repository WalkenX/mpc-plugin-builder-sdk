#!/usr/bin/env python3
"""gui_layout.py - writes Sympathy's plugin window for the MPC desktop software into assets/:

    GUI-Popout.json   the plugin window: 1720 x 840 design pixels, drawn at half size (860 x 420 on screen)
    gui_bg.png        its background art, drawn here so it matches the layout

    python examples/Sympathy/gui_layout.py     (after a build, so build/params.json exists; needs Pillow)

Effects have no Program Edit panel (that is for instruments), so this is the only desktop layout.

Structure (docs/desktop-gui.md section 2): 18 parameters, 14 in view.
  header    SYMPATHY, Mix and Output
  CHORD     the circle of fifths (follows Root) and the keyboard of chord tones (follows Chord); the Root and
            Chord menus, a Close | Open | Wide switch, Notes and Octave
  STRINGS   the vibrating strings (animated), a String | Hollow | Metal switch, Decay, Brightness, Detune;
            "..." swaps them for Excite, Low Cut, Width and Duck
  CHANGES   the progression chart (follows Progression), its menu, the Change switch and Glide
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
from gui_builder import Layout  # noqa: E402
import skin_art as A           # noqa: E402
from PIL import ImageDraw      # noqa: E402

MINT, INK, DIM = "ff6fe0b4", "ffeaf6f0", "ff86a59a"
ASSETS = os.path.join(HERE, "assets")
PARAMS = os.path.join(HERE, "build", "params.json")


def background(path, w, h, panels):
    c = A.Canvas(w, h)
    c.gradient("ff0d2220", "ff030908")
    c.glow(w * 0.22, h * 0.1, w * 0.45, "ff1a5a4a", 0.9)
    c.glow(w * 0.88, h * 0.95, w * 0.35, "ff4a3a10", 0.7)
    lay = c.layer()
    d = ImageDraw.Draw(lay)
    s = A.SS
    for k in range(18):
        y = 40 + k * 48
        d.line([(0, y * s), (w * s, (y + 8) * s)], fill=(111, 224, 180, 9), width=s)
    c.composite(lay)
    for (x, y, pw, ph, displays) in panels:
        c.panel((x, y, pw, ph), radius=22, fill="b0081614", outline="446fe0b4", width=2, shadow=14, top_light="22ffffff")
        for (dx, dy, dw, dh) in displays:
            c.panel((dx, dy, dw, dh), radius=18, fill="ff040b0a", outline="506fe0b4", width=2)
    c.save(path)


def popout():
    L = Layout(PARAMS, accent=MINT, text=INK, dim=DIM, background="ff061210", panel="00000000", rule="446fe0b4")
    W, H = 1720, 840
    TOP, PH = 104, 712
    CH = (24, TOP, 640, PH)
    ST = (688, TOP, 560, PH)
    CG = (1272, TOP, 424, PH)
    root_disp = (48, TOP + 70, 592, 220)
    chord_disp = (48, TOP + 298, 592, 220)
    str_disp = (712, TOP + 70, 512, 340)
    chg_disp = (1296, TOP + 70, 376, 352)
    background(os.path.join(ASSETS, "gui_bg.png"), W, H,
               [CH + ([root_disp, chord_disp],), ST + ([str_disp],), CG + ([chg_disp],)])
    root = L.image("gui_bg.png", 0, 0, W, H)

    root += L.text("SYMPATHY", 40, 18, 400, 64, 52, MINT, "Bold")
    root += L.text("chord resonator  ·  24 tuned strings", 340, 34, 520, 40, 24, DIM)
    root += L.text("MIX", 1170, 30, 70, 40, 22, DIM, "SemiBold", just="right verticallyCentred")
    root += L.knob("Mix", 1250, 20, "knob_small_uni")
    root += L.value("Mix", 1312, 30, 90, 40, just="left verticallyCentred")
    root += L.text("OUTPUT", 1410, 30, 110, 40, 22, DIM, "SemiBold", just="right verticallyCentred")
    root += L.knob("Output", 1530, 20, "knob_small_uni")
    root += L.value("Output", 1592, 30, 110, 40, just="left verticallyCentred")

    # CHORD
    x, y, w, h = CH
    root += L.text("CHORD", x + 24, y + 14, 150, 40, 24, MINT, "SemiBold")
    root += L.combo("Root", x + w - 400, y + 12, 140, 44)
    root += L.combo("Chord", x + w - 244, y + 12, 220, 44)
    for (dx, dy, dw, dh), strip, frames, param in ((root_disp, "root_strip.png", 12, "Root"),
                                                    (chord_disp, "chord_strip.png", 12, "Chord")):
        sh = dh - 12
        sw = int(sh * 598 / 258)
        root += L.strip(strip, dx + (dw - sw) / 2, dy + 6, sw, sh, frames, param=param)
    root += L.segmented("Voicing", x + 30, y + 536, seg_w=104, label="VOICING")
    root += L.group(L.small_knob_cell("Notes", 0, 0, w=110) + L.small_knob_cell("Octave", 120, 0, w=110),
                    x + 380, y + 524, 240, 180)

    # STRINGS
    x, y, w, h = ST
    root += L.text("STRINGS", x + 24, y + 14, 200, 40, 24, MINT, "SemiBold")
    root += L.more_button("strMore", x + w - 72, y + 18)
    dx, dy, dw, dh = str_disp
    sh = dh - 12
    sw = int(sh * 598 / 559)
    root += L.strip("strings_anim.png", dx + (dw - sw) / 2, dy + 6, sw, sh, 8, animated=True)
    root += L.segmented("Type", x + 36, y + 430, seg_w=160, title=False, when=L.on_tab("strMore", 0))
    main = L.knob_cell("Decay", 0, 0) + L.knob_cell("Brightness", 168, 0) + L.knob_cell("Detune", 336, 0)
    more = (L.knob_cell("Excite", 0, 0, "knob_bi") + L.knob_cell("Low Cut", 128, 0, w=128) +
            L.knob_cell("Width", 256, 0, w=128) + L.knob_cell("Duck", 384, 0, w=128))
    root += L.group(main, x + 24, y + 490, 512, 214, when=L.on_tab("strMore", 0))
    root += L.group(more, x + 24, y + 440, 512, 214, when=L.on_tab("strMore", 1))

    # CHANGES
    x, y, w, h = CG
    root += L.text("CHANGES", x + 24, y + 14, 200, 40, 24, MINT, "SemiBold")
    root += L.combo("Progression", x + w - 234, y + 12, 210, 44)
    dx, dy, dw, dh = chg_disp
    sh = dh - 12
    sw = int(sh * 598 / 559)
    root += L.strip("changes_strip.png", dx + (dw - sw) / 2, dy + 6, sw, sh, 8, param="Progression")
    root += L.segmented("Change", x + 26, y + 446, seg_w=93, labels=["1/2", "1 BAR", "2", "4"], label="CHANGE EVERY")
    root += L.group(L.small_knob_cell("Glide", 0, 0, w=140), x + 142, y + 530, 140, 180)

    L.save(os.path.join(ASSETS, "GUI-Popout.json"), "Sympathy", root, W, H, scale=0.5)


if __name__ == "__main__":
    popout()
