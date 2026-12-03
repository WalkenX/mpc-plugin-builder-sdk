#!/usr/bin/env python3
"""gui_layout.py - writes Cathedral's plugin window for the MPC desktop software into assets/:

    GUI-Popout.json   the plugin window: 1720 x 840 design pixels, drawn at half size (860 x 420 on screen)
    gui_bg.png        its background art (rounded panels, glows, stone courses), drawn here so it matches the layout

    python examples/Cathedral/gui_layout.py    (after a build, so build/params.json exists; needs Pillow)

Effects have no Program Edit panel (that is for instruments), so this is the only desktop layout.

Structure (docs/desktop-gui.md section 2): 17 parameters, 14 in view.
  header    CATHEDRAL, the RING | FREEZE switch, Mix and Output
  HALL      the nave (follows Size), Size, Decay, Pre-Delay, Damping, Diffusion; "..." swaps them for Bass and
            the wet Lo Cut / Hi Cut
  SHIMMER   the rose window (follows Shimmer), the Interval menu, Shimmer, Mod Depth, Mod Rate
  OUTPUT    the Freeze picture, Width and Duck
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
from gui_builder import Layout  # noqa: E402
import skin_art as A           # noqa: E402
from PIL import ImageDraw      # noqa: E402

ICE, INK, DIM = "ff9fd4ff", "ffe8eef8", "ff8a96ac"
ASSETS = os.path.join(HERE, "assets")
PARAMS = os.path.join(HERE, "build", "params.json")


def background(path, w, h, panels):
    c = A.Canvas(w, h)
    c.gradient("ff121a2e", "ff05070d")
    c.glow(w * 0.22, h * 0.1, w * 0.45, "ff22407a", 0.9)
    c.glow(w * 0.88, h * 0.95, w * 0.35, "ff3a1a40", 0.7)
    lay = c.layer()
    d = ImageDraw.Draw(lay)
    s = A.SS
    for row in range(0, h, 60):   # stone courses
        d.line([(0, row * s), (w * s, row * s)], fill=(160, 190, 230, 10), width=s)
        off = 0 if (row // 60) % 2 else 80
        for x in range(off, w, 160):
            d.line([(x * s, row * s), (x * s, (row + 60) * s)], fill=(160, 190, 230, 8), width=s)
    c.composite(lay)
    for (x, y, pw, ph, display) in panels:
        c.panel((x, y, pw, ph), radius=22, fill="b00a1020", outline="449fd4ff", width=2, shadow=14, top_light="22ffffff")
        if display:
            dx, dy, dw, dh = display
            c.panel((dx, dy, dw, dh), radius=18, fill="ff05080f", outline="509fd4ff", width=2)
    c.save(path)


def popout():
    L = Layout(PARAMS, accent=ICE, text=INK, dim=DIM, background="ff080b14", panel="00000000", rule="449fd4ff")
    W, H = 1720, 840
    TOP, PH = 104, 712
    HALL = (24, TOP, 820, PH)
    SHIM = (868, TOP, 440, PH)
    OUTP = (1332, TOP, 364, PH)
    hall_disp = (48, TOP + 70, 772, 360)
    shim_disp = (892, TOP + 70, 392, 360)
    out_disp = (1356, TOP + 70, 316, 300)
    background(os.path.join(ASSETS, "gui_bg.png"), W, H,
               [HALL + (hall_disp,), SHIM + (shim_disp,), OUTP + (out_disp,)])
    root = L.image("gui_bg.png", 0, 0, W, H)

    root += L.text("CATHEDRAL", 40, 18, 420, 64, 52, ICE, "Bold")
    root += L.text("shimmer reverb  ·  8-line FDN", 360, 34, 420, 40, 24, DIM)
    root += L.segmented("Freeze", 830, 28, seg_w=150, seg_h=48, labels=["RING", "FREEZE"], title=False)
    root += L.text("MIX", 1170, 30, 70, 40, 22, DIM, "SemiBold", just="right verticallyCentred")
    root += L.knob("Mix", 1250, 20, "knob_small_uni")
    root += L.value("Mix", 1312, 30, 90, 40, just="left verticallyCentred")
    root += L.text("OUTPUT", 1410, 30, 110, 40, 22, DIM, "SemiBold", just="right verticallyCentred")
    root += L.knob("Output", 1530, 20, "knob_small_uni")
    root += L.value("Output", 1592, 30, 110, 40, just="left verticallyCentred")

    # HALL
    x, y, w, h = HALL
    root += L.text("HALL", x + 24, y + 14, 200, 40, 24, ICE, "SemiBold")
    root += L.more_button("hallMore", x + w - 72, y + 18)
    dx, dy, dw, dh = hall_disp
    sh = dh - 16
    sw = int(sh * 598 / 559)
    root += L.strip("nave_strip.png", dx + (dw - sw) / 2, dy + 8, sw, sh, 16, param="Size")
    main = (L.knob_cell("Size", 0, 0) + L.knob_cell("Decay", 154, 0) + L.knob_cell("Pre-Delay", 308, 0) +
            L.knob_cell("Damping", 462, 0) + L.knob_cell("Diffusion", 616, 0))
    more = (L.knob_cell("Bass", 0, 0) + L.knob_cell("Lo Cut", 154, 0) + L.knob_cell("Hi Cut", 308, 0) +
            L.text("LOW DECAY, WET FILTERS", 490, 70, 300, 40, 22, DIM, "SemiBold"))
    root += L.group(main, x + 22, y + 470, 776, 220, when=L.on_tab("hallMore", 0))
    root += L.group(more, x + 22, y + 470, 776, 220, when=L.on_tab("hallMore", 1))

    # SHIMMER
    x, y, w, h = SHIM
    root += L.text("SHIMMER", x + 24, y + 14, 200, 40, 24, ICE, "SemiBold")
    root += L.combo("Interval", x + w - 214, y + 12, 190, 44)
    dx, dy, dw, dh = shim_disp
    sh = dh - 16
    sw = int(sh * 598 / 559)
    root += L.strip("rose_strip.png", dx + (dw - sw) / 2, dy + 8, sw, sh, 8, param="Shimmer")
    root += L.group(L.knob_cell("Shimmer", 0, 0) +
                    L.small_knob_cell("Mod Depth", 170, 14, w=110, label="MOD DEPTH") +
                    L.small_knob_cell("Mod Rate", 282, 14, w=110, label="MOD RATE"),
                    x + 20, y + 470, 400, 220)

    # OUTPUT
    x, y, w, h = OUTP
    root += L.text("OUTPUT", x + 24, y + 14, 200, 40, 24, ICE, "SemiBold")
    dx, dy, dw, dh = out_disp
    sh = dh - 16
    sw = int(sh * 598 / 559)
    root += L.strip("freeze_strip.png", dx + (dw - sw) / 2, dy + 8, sw, sh, 2, param="Freeze")
    root += L.group(L.knob_cell("Width", 0, 0) + L.knob_cell("Duck", 160, 0), x + 22, y + 470, 320, 220)

    L.save(os.path.join(ASSETS, "GUI-Popout.json"), "Cathedral", root, W, H, scale=0.5)


if __name__ == "__main__":
    popout()
