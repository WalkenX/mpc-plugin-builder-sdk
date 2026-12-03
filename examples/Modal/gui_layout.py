#!/usr/bin/env python3
"""gui_layout.py - writes Modal's layouts for the MPC desktop software into assets/:

    GUI-Popout.json       the plugin window: 1720 x 900 design pixels, drawn at half size (860 x 450 on screen)
    GUI-ProgramEdit.json  the Program Edit front panel (the 12 controls that shape the sound)
    gui_bg.png, gui_pe_bg.png   their background art (rounded panels, glows), drawn here so it matches the layout

    python examples/Modal/gui_layout.py        (after a build, so build/params.json exists; needs Pillow)

Structure (docs/desktop-gui.md section 2): 24 parameters, at most 17 in view.
  header    MODAL, and the global Volume
  OBJECT    the picture of the current Model (the same film strip as the touch UI) and its main four controls;
            "..." swaps them for Inharmonic, Damping and Partials
  STRIKE    the picture of the current Exciter, the Exciter switch and its three controls; "..." swaps them for
            the velocity and mod wheel amounts
  PITCH | SPACE   tabs: tuning and Pitch Drop, or the room (with its ripple picture) and stereo spread
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
from gui_builder import Layout  # noqa: E402
import skin_art as A           # noqa: E402

GOLD, INK, DIM = "ffe9b44c", "fff2f0ea", "ff8d93a6"
ASSETS = os.path.join(HERE, "assets")
PARAMS = os.path.join(HERE, "build", "params.json")


def background(path, w, h, panels):
    """Window art at design size: gradient, glows and a rounded, outlined panel per section."""
    c = A.Canvas(w, h)
    c.gradient("ff141c2e", "ff070a12")
    c.glow(w * 0.25, h * 0.15, w * 0.45, "ff2a4a8a", 0.9)
    c.glow(w * 0.85, h * 0.9, w * 0.35, "ff3a2a10", 0.7)
    for (x, y, pw, ph, display) in panels:
        c.panel((x, y, pw, ph), radius=22, fill="b00c1220", outline="40e9b44c", width=2, shadow=14, top_light="22ffffff")
        if display:
            dx, dy, dw, dh = display
            c.panel((dx, dy, dw, dh), radius=18, fill="ff070a12", outline="50e9b44c", width=2)
    c.save(path)


def popout():
    L = Layout(PARAMS, accent=GOLD, text=INK, dim=DIM, background="ff0a0e18", panel="00000000", rule="40e9b44c")
    W, H = 1720, 840
    TOP, PH = 104, 712
    OBJ = (24, TOP, 660, PH)
    STR = (708, TOP, 500, PH)
    PLY = (1232, TOP, 464, PH)
    obj_disp = (48, TOP + 76, 612, 420)
    str_disp = (732, TOP + 76, 452, 300)
    background(os.path.join(ASSETS, "gui_bg.png"), W, H,
               [OBJ + (obj_disp,), STR + (str_disp,), PLY + (None,)])
    root = L.image("gui_bg.png", 0, 0, W, H)

    # Header
    root += L.text("MODAL", 40, 18, 400, 64, 52, GOLD, "Bold")
    root += L.text("modal synthesis  ·  struck, plucked and bowed objects", 248, 34, 700, 40, 24, DIM)
    root += L.text("VOLUME", 1380, 30, 130, 40, 22, DIM, "SemiBold", just="right verticallyCentred")
    root += L.knob("Volume", 1522, 20, "knob_small_uni")
    root += L.value("Volume", 1586, 30, 120, 40, just="left verticallyCentred")

    # OBJECT: the model picture, the Model menu, four main controls; "..." for the rest.
    x, y, w, h = OBJ
    root += L.text("OBJECT", x + 24, y + 14, 200, 40, 24, GOLD, "SemiBold")
    root += L.combo("Model", x + w - 300, y + 12, 210, 44)
    root += L.more_button("objMore", x + w - 72, y + 18)
    dx, dy, dw, dh = obj_disp
    # the strip's frames are 598 x 559: keep their shape inside the display
    sw = int(dh * 598 / 559) - 24
    root += L.strip("model_strip.png", dx + (dw - sw) / 2, dy + 12, sw, dh - 24, 7, param="Model")
    main = (L.knob_cell("Material", 0, 0) + L.knob_cell("Decay", 152, 0) +
            L.knob_cell("Brightness", 304, 0) + L.knob_cell("Position", 456, 0))
    more = (L.knob_cell("Inharmonic", 0, 0, "knob_bi") + L.knob_cell("Damping", 152, 0) +
            L.knob_cell("Partials", 304, 0))
    root += L.group(main, x + 22, y + 530, 616, 210, when=L.on_tab("objMore", 0))
    root += L.group(more, x + 22, y + 530, 616, 210, when=L.on_tab("objMore", 1))

    # STRIKE: the exciter picture, a segmented Exciter switch, three controls; "..." for velocity and wheel.
    x, y, w, h = STR
    root += L.text("STRIKE", x + 24, y + 14, 200, 40, 24, GOLD, "SemiBold")
    root += L.more_button("strMore", x + w - 72, y + 18)
    dx, dy, dw, dh = str_disp
    sw = int(dh * 598 / 559) - 20
    root += L.strip("exciter_strip.png", dx + (dw - sw) / 2, dy + 10, sw, dh - 20, 4, param="Exciter")
    root += L.segmented("Exciter", x + 30, y + 396, seg_w=110, title=False)
    strike = (L.knob_cell("Hardness", 0, 0) + L.knob_cell("Noise", 152, 0) + L.knob_cell("Exc Time", 304, 0))
    vel = (L.knob_cell("Vel>Bright", 0, 0, label="VEL > BRIGHT") + L.knob_cell("Vel>Level", 152, 0, label="VEL > LEVEL") +
           L.text("VELOCITY", 304, 70, 150, 40, 22, DIM, "SemiBold", just="horizontallyCentred verticallyCentred"))
    root += L.group(strike, x + 18, y + 530, 464, 210, when=L.on_tab("strMore", 0))
    root += L.group(vel, x + 18, y + 530, 464, 210, when=L.on_tab("strMore", 1))

    # PITCH | SPACE
    x, y, w, h = PLY
    root += L.tabs("play", ["PITCH", "SPACE"], x + w - 300, y + 10, 140, 48)
    pitch = (L.knob_cell("Coarse", 0, 0, "knob_bi") + L.knob_cell("Fine", 150, 0, "knob_bi") +
             L.knob_cell("Bend Range", 300, 0, label="BEND") +
             L.knob_cell("Pitch Drop", 0, 230, label="DROP") + L.knob_cell("Drop Time", 150, 230, label="DROP TIME") +
             L.knob_cell("Wheel>Bright", 300, 230, label="WHEEL"))
    root += L.text("TUNING, PITCH DROP, MOD WHEEL", x + 24, y + 80, 420, 36, 20, DIM, "SemiBold", when=L.on_tab("play", 0))
    root += L.group(pitch, x + 8, y + 150, 450, 420, when=L.on_tab("play", 0))
    space = (L.strip("room_strip.png", 0, 0, 200, 402, 16, param="Room Size") +
             L.knob_cell("Space", 230, 0) + L.knob_cell("Room Size", 230, 200, label="ROOM SIZE") +
             L.knob_cell("Spread", 230, 400))
    root += L.group(space, x + 24, y + 84, 420, 600, when=L.on_tab("play", 1))

    L.save(os.path.join(ASSETS, "GUI-Popout.json"), "Modal", root, W, H, scale=0.5)


def program_edit():
    """The Program Edit strip is about 359 px tall (718 design px at 0.5): a front panel."""
    P = Layout(PARAMS, accent=GOLD, text=INK, dim=DIM, background="ff0a0e18", panel="00000000", rule="40e9b44c")
    W, H = 1400, 718
    OBJ, STR, OUT = (16, 16, 560, 686), (592, 16, 480, 686), (1088, 16, 296, 686)
    disp = (36, 70, 360, 336)
    background(os.path.join(ASSETS, "gui_pe_bg.png"), W, H, [OBJ + (disp,), STR + (None,), OUT + (None,)])
    pe = P.image("gui_pe_bg.png", 0, 0, W, H)
    x, y, w, h = OBJ
    pe += P.text("MODAL", x + 22, y + 8, 300, 46, 34, GOLD, "Bold")
    pe += P.strip("model_strip.png", disp[0] + 4, disp[1] + 6, 352, 324, 7, param="Model")
    pe += P.combo_cell("Model", x + 396, y + 60, 150, label="MODEL")
    pe += P.group(P.knob_cell("Material", 0, 0) + P.knob_cell("Decay", 0, 220), x + 390, y + 196, 160, 440)
    pe += P.group(P.knob_cell("Brightness", 0, 0) + P.knob_cell("Position", 170, 0), x + 30, y + 440, 340, 220)
    x, y, w, h = STR
    pe += P.text("STRIKE", x + 22, y + 12, 300, 40, 24, GOLD, "SemiBold")
    pe += P.segmented("Exciter", x + 20, y + 70, seg_w=110, title=False)
    pe += P.group(P.knob_cell("Hardness", 0, 0) + P.knob_cell("Noise", 150, 0) + P.knob_cell("Exc Time", 300, 0) +
                  P.knob_cell("Damping", 0, 250) + P.knob_cell("Vel>Bright", 150, 250, label="VEL > BRIGHT"),
                  x + 10, y + 160, 460, 480)
    x, y, w, h = OUT
    pe += P.text("SPACE", x + 22, y + 12, 200, 40, 24, GOLD, "SemiBold")
    pe += P.group(P.knob_cell("Space", 0, 0) + P.knob_cell("Volume", 0, 250), x + 68, y + 160, 160, 480)
    P.save(os.path.join(ASSETS, "GUI-ProgramEdit.json"), "Modal", pe, W, H, scale=0.5)


if __name__ == "__main__":
    popout()
    program_edit()
