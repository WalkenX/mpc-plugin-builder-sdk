#!/usr/bin/env python3
"""gui_layout.py - writes Bloom's plugin window for the MPC desktop software into assets/:

    GUI-Popout.json   the plugin window: 1720 x 840 design pixels, drawn at half size (860 x 420 on screen)
    gui_bg.png        its background art (rounded panels, glows, stars), drawn here so it matches the layout

    python examples/Bloom/gui_layout.py        (after a build, so build/params.json exists; needs Pillow)

Effects have no Program Edit panel (that is for instruments), so this is the only desktop layout.

Structure (docs/desktop-gui.md section 2): 20 parameters, 18 in view.
  header   BLOOM, the FLOW | FREEZE switch, Mix and Output
  CLOUD    the animated grain cloud (the same film strip as the touch UI), Sync, and the five grain controls;
           "..." swaps them for Drift and Width
  PITCH    the harmony flower (follows Harmony), the Harmony menu, Pitch, Pitch Rand, Detune, Reverse
  SPACE    Freeze's picture (flowing or frozen), Diffuse, Feedback, Tone and Duck
"""

import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
from gui_builder import Layout  # noqa: E402
import skin_art as A           # noqa: E402
from PIL import ImageDraw      # noqa: E402

ROSE, INK, DIM = "fff08ad6", "fff4eaf6", "ff9a8aa6"
ASSETS = os.path.join(HERE, "assets")
PARAMS = os.path.join(HERE, "build", "params.json")


def background(path, w, h, panels):
    """Window art at design size: gradient, glows, faint stars, a rounded outlined panel per section."""
    c = A.Canvas(w, h)
    c.gradient("ff1e1030", "ff08050e")
    c.glow(w * 0.22, h * 0.1, w * 0.45, "ff6a2a7a", 0.9)
    c.glow(w * 0.88, h * 0.95, w * 0.35, "ff2a2a8a", 0.8)
    rnd = random.Random(5)
    lay = c.layer()
    d = ImageDraw.Draw(lay)
    for _ in range(160):
        x, y, r = rnd.uniform(0, w) * A.SS, rnd.uniform(0, h) * A.SS, rnd.uniform(0.6, 1.8) * A.SS
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 220, 250, rnd.randint(25, 70)))
    c.composite(lay)
    for (x, y, pw, ph, display) in panels:
        c.panel((x, y, pw, ph), radius=22, fill="b0140a20", outline="44f08ad6", width=2, shadow=14, top_light="22ffffff")
        if display:
            dx, dy, dw, dh = display
            c.panel((dx, dy, dw, dh), radius=18, fill="ff0a0612", outline="50f08ad6", width=2)
    c.save(path)


def popout():
    L = Layout(PARAMS, accent=ROSE, text=INK, dim=DIM, background="ff0c0714", panel="00000000", rule="44f08ad6")
    W, H = 1720, 840
    TOP, PH = 104, 712
    CLD = (24, TOP, 820, PH)
    PIT = (868, TOP, 440, PH)
    SPC = (1332, TOP, 364, PH)
    cld_disp = (48, TOP + 70, 772, 360)
    pit_disp = (892, TOP + 70, 392, 360)
    spc_disp = (1356, TOP + 70, 316, 196)
    background(os.path.join(ASSETS, "gui_bg.png"), W, H,
               [CLD + (cld_disp,), PIT + (pit_disp,), SPC + (spc_disp,)])
    root = L.image("gui_bg.png", 0, 0, W, H)

    # Header: name, the big FLOW | FREEZE switch, Mix and Output.
    root += L.text("BLOOM", 40, 18, 300, 64, 52, ROSE, "Bold")
    root += L.text("granular clouds  ·  freeze  ·  harmony", 236, 34, 560, 40, 24, DIM)
    root += L.segmented("Freeze", 830, 28, seg_w=150, seg_h=48, labels=["FLOW", "FREEZE"], title=False)
    root += L.text("MIX", 1170, 30, 70, 40, 22, DIM, "SemiBold", just="right verticallyCentred")
    root += L.knob("Mix", 1250, 20, "knob_small_uni")
    root += L.value("Mix", 1312, 30, 90, 40, just="left verticallyCentred")
    root += L.text("OUTPUT", 1410, 30, 110, 40, 22, DIM, "SemiBold", just="right verticallyCentred")
    root += L.knob("Output", 1530, 20, "knob_small_uni")
    root += L.value("Output", 1592, 30, 110, 40, just="left verticallyCentred")

    # CLOUD
    x, y, w, h = CLD
    root += L.text("CLOUD", x + 24, y + 14, 200, 40, 24, ROSE, "SemiBold")
    root += L.text("SYNC", x + w - 360, y + 14, 80, 44, 22, DIM, "SemiBold", just="right verticallyCentred")
    root += L.combo("Sync", x + w - 270, y + 12, 180, 44)
    root += L.more_button("cloudMore", x + w - 72, y + 18)
    dx, dy, dw, dh = cld_disp
    sh = dh - 24
    sw = int(sh * 598 / 408)
    root += L.strip("cloud_anim.png", dx + (dw - sw) / 2, dy + 12, sw, sh, 12, animated=True)
    main = (L.knob_cell("Position", 0, 0) + L.knob_cell("Spray", 154, 0) + L.knob_cell("Size", 308, 0) +
            L.knob_cell("Density", 462, 0) + L.knob_cell("Shape", 616, 0))
    more = (L.knob_cell("Drift", 0, 0) + L.knob_cell("Width", 154, 0) +
            L.text("POSITION WANDER, STEREO SPREAD", 330, 70, 440, 40, 22, DIM, "SemiBold"))
    root += L.group(main, x + 22, y + 470, 776, 220, when=L.on_tab("cloudMore", 0))
    root += L.group(more, x + 22, y + 470, 776, 220, when=L.on_tab("cloudMore", 1))

    # PITCH
    x, y, w, h = PIT
    root += L.text("PITCH", x + 24, y + 14, 160, 40, 24, ROSE, "SemiBold")
    root += L.combo("Harmony", x + w - 214, y + 12, 190, 44)
    dx, dy, dw, dh = pit_disp
    sh = dh - 16
    sw = int(sh * 598 / 559)
    root += L.strip("harmony_strip.png", dx + (dw - sw) / 2, dy + 8, sw, sh, 8, param="Harmony")
    root += L.group(L.small_knob_cell("Pitch", 0, 0, bipolar=True, w=100) +
                    L.small_knob_cell("Pitch Rand", 100, 0, w=100, label="RAND") +
                    L.small_knob_cell("Detune", 200, 0, w=100) +
                    L.small_knob_cell("Reverse", 300, 0, w=100),
                    x + 20, y + 480, 400, 200)

    # SPACE
    x, y, w, h = SPC
    root += L.text("SPACE", x + 24, y + 14, 160, 40, 24, ROSE, "SemiBold")
    dx, dy, dw, dh = spc_disp
    sh = dh - 12
    sw = int(sh * 598 / 559)
    root += L.strip("freeze_strip.png", dx + (dw - sw) / 2, dy + 6, sw, sh, 2, param="Freeze")
    root += L.group(L.knob_cell("Diffuse", 0, 0) + L.knob_cell("Feedback", 160, 0) +
                    L.knob_cell("Tone", 0, 214, "knob_bi") + L.knob_cell("Duck", 160, 214),
                    x + 22, y + 270, 320, 430)

    L.save(os.path.join(ASSETS, "GUI-Popout.json"), "Bloom", root, W, H, scale=0.5)


if __name__ == "__main__":
    popout()
