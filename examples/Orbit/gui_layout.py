#!/usr/bin/env python3
"""gui_layout.py - writes Orbit's layouts for the MPC desktop software into assets/:

    GUI-Popout.json       the plugin window: 1720 x 840 design pixels, drawn at half size (860 x 420 on screen)
    GUI-ProgramEdit.json  the Program Edit front panel (1400 x 718, 16 controls)
    gui_bg.png, gui_pe_bg.png   their background art, drawn here so it matches the layout

    python examples/Orbit/gui_layout.py        (after a build, so build/params.json exists; needs Pillow)

Structure (docs/desktop-gui.md section 2): 45 parameters, 21 in view at a time.
  header    ORBIT, and the global Volume
  ORBIT     the animated orrery, Root / Scale / Rate menus, a Transport | Hold Key | Always switch, and Swing,
            Humanize, Accent, Mutate
  RINGS     A | B | C | D tabs, each in its own colour: the ring's voice picture (follows its Voice), its Voice
            menu, and its eight controls in two rows (rhythm: Steps, Hits, Rotate, Chance; sound: Pitch, Level,
            Pan)
  SOUND     the echo and room pictures, Decay, Brightness, Echo, Space
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
from gui_builder import Layout  # noqa: E402
import skin_art as A           # noqa: E402

CORAL, INK, DIM = "ffff6a4d", "ffe8e6f4", "ff8f8ab0"
RING_COL = ["ffff6a4d", "ffffc24d", "ff4de0d0", "ffb08aff"]
ASSETS = os.path.join(HERE, "assets")
PARAMS = os.path.join(HERE, "build", "params.json")


def background(path, w, h, panels, seed=1):
    c = A.Canvas(w, h)
    c.gradient("ff141030", "ff05040e")
    c.glow(w * 0.2, h * 0.12, w * 0.45, "ff3a2a7a", 0.9)
    c.glow(w * 0.9, h * 0.95, w * 0.3, "ff5a2018", 0.6)
    import random
    rnd = random.Random(seed)
    for _ in range(int(w * h / 9000)):
        c.dot(rnd.uniform(0, w), rnd.uniform(0, h), rnd.choice([0.8, 1.0, 1.4]), A.with_alpha(INK, rnd.randint(30, 120)))
    for (x, y, pw, ph, displays) in panels:
        c.panel((x, y, pw, ph), radius=22, fill="b00c0a1e", outline="44ff6a4d", width=2, shadow=14, top_light="22ffffff")
        for (dx, dy, dw, dh) in displays:
            c.panel((dx, dy, dw, dh), radius=18, fill="ff07061a", outline="50ff6a4d", width=2)
    c.save(path)


def popout():
    L = Layout(PARAMS, accent=CORAL, text=INK, dim=DIM, background="ff07061a", panel="00000000", rule="44ff6a4d")
    W, H = 1720, 840
    TOP, PH = 104, 712
    ORB = (24, TOP, 600, PH)
    RNG = (648, TOP, 680, PH)
    SND = (1352, TOP, 344, PH)
    orb_disp = (48, TOP + 76, 552, 386)
    rng_disp = (672, TOP + 76, 632, 262)
    echo_disp = (1376, TOP + 76, 296, 136)
    space_disp = (1376, TOP + 222, 296, 136)
    background(os.path.join(ASSETS, "gui_bg.png"), W, H,
               [ORB + ([orb_disp],), RNG + ([rng_disp],), SND + ([echo_disp, space_disp],)])
    root = L.image("gui_bg.png", 0, 0, W, H)

    # header
    root += L.text("ORBIT", 40, 18, 300, 64, 52, CORAL, "Bold")
    root += L.text("generative polyrhythms  ·  four Euclidean rings of tuned percussion", 230, 34, 900, 40, 24, DIM)
    root += L.text("VOLUME", 1380, 30, 130, 40, 22, DIM, "SemiBold", just="right verticallyCentred")
    root += L.knob("Volume", 1522, 20, "knob_small_uni")
    root += L.value("Volume", 1586, 30, 120, 40, just="left verticallyCentred")

    # ORBIT
    x, y, w, h = ORB
    root += L.text("ORBIT", x + 24, y + 14, 140, 40, 24, CORAL, "SemiBold")
    root += L.combo("Root", x + w - 430, y + 12, 96, 44)
    root += L.combo("Scale", x + w - 324, y + 12, 180, 44)
    root += L.combo("Rate", x + w - 134, y + 12, 110, 44)
    dx, dy, dw, dh = orb_disp
    sh = dh - 12
    sw = int(sh * 598 / 408)
    root += L.strip("orbit_anim.png", dx + (dw - sw) / 2, dy + 6, sw, sh, 12, animated=True)
    root += L.segmented("Play", x + 24, y + 372 + 12 + 90, seg_w=140, labels=["TRANSPORT", "HOLD KEY", "ALWAYS"],
                        label="PLAY")
    knobs = (L.small_knob_cell("Swing", 0, 0, w=136) + L.small_knob_cell("Humanize", 138, 0, w=136) +
             L.small_knob_cell("Accent", 276, 0, w=136) + L.small_knob_cell("Mutate", 414, 0, w=136))
    root += L.group(knobs, x + 25, y + 562, 552, 140)

    # RINGS
    x, y, w, h = RNG
    root += L.text("RING", x + 24, y + 14, 90, 40, 24, CORAL, "SemiBold")
    root += L.tabs("ring", ["A", "B", "C", "D"], x + 110, y + 10, 72, 48)
    dx, dy, dw, dh = rng_disp
    sh = dh - 12
    sw = int(sh * 598 / 258)
    for r, name in enumerate("ABCD"):
        on = L.on_tab("ring", r)
        col = RING_COL[r]
        root += L.combo(name + " Voice", x + w - 254, y + 12, 230, 44, when=on)
        root += L.strip("voice_strip.png", dx + (dw - sw) / 2, dy + 6, sw, sh, 6, param=name + " Voice", when=on)
        rhythm = (L.text("RING %s  ·  RHYTHM" % name, 0, 0, 300, 30, 20, col, "SemiBold") +
                  L.small_knob_cell(name + " Steps", 0, 30, w=150, label="STEPS") +
                  L.small_knob_cell(name + " Hits", 160, 30, w=150, label="HITS") +
                  L.small_knob_cell(name + " Rotate", 320, 30, w=150, label="ROTATE") +
                  L.small_knob_cell(name + " Chance", 480, 30, w=150, label="CHANCE"))
        sound = (L.text("RING %s  ·  SOUND" % name, 0, 0, 300, 30, 20, col, "SemiBold") +
                 L.small_knob_cell(name + " Pitch", 0, 30, bipolar=True, w=150, label="PITCH") +
                 L.small_knob_cell(name + " Level", 160, 30, w=150, label="LEVEL") +
                 L.small_knob_cell(name + " Pan", 320, 30, bipolar=True, w=150, label="PAN"))
        root += L.group(rhythm, x + 24, y + 350, 632, 170, when=on)
        root += L.group(sound, x + 24, y + 526, 632, 170, when=on)

    # SOUND
    x, y, w, h = SND
    root += L.text("SOUND", x + 24, y + 14, 200, 40, 24, CORAL, "SemiBold")
    for (dx, dy, dw, dh), strip, param in ((echo_disp, "echo_strip.png", "Echo"), (space_disp, "space_strip.png", "Space")):
        sh = dh - 8
        sw = int(sh * 598 / 258)
        root += L.strip(strip, dx + (dw - sw) / 2, dy + 4, sw, sh, 8, param=param)
    knobs = (L.small_knob_cell("Echo", 0, 0, w=148) + L.small_knob_cell("Space", 150, 0, w=148) +
             L.small_knob_cell("Decay", 0, 160, w=148) + L.small_knob_cell("Brightness", 150, 160, w=148))
    root += L.group(knobs, x + 23, y + 390, 298, 300)

    L.save(os.path.join(ASSETS, "GUI-Popout.json"), "Orbit", root, W, H, scale=0.5)


def program_edit():
    """The Program Edit strip (1400 x 718 design px at 0.5), 16 controls: the orrery, the key and scale, each ring's
    Voice, Hits and Level, Decay and Volume."""
    P = Layout(PARAMS, accent=CORAL, text=INK, dim=DIM, background="ff07061a", panel="00000000", rule="44ff6a4d")
    W, H = 1400, 718
    ORB, RNG, SND = (16, 16, 520, 686), (552, 16, 600, 686), (1168, 16, 216, 686)
    disp = (36, 70, 480, 330)
    background(os.path.join(ASSETS, "gui_pe_bg.png"), W, H, [ORB + ([disp],), RNG + ([],), SND + ([],)], seed=2)
    pe = P.image("gui_pe_bg.png", 0, 0, W, H)

    x, y, w, h = ORB
    pe += P.text("ORBIT", x + 22, y + 8, 300, 46, 34, CORAL, "Bold")
    sh = disp[3] - 12
    sw = int(sh * 598 / 408)
    pe += P.strip("orbit_anim.png", disp[0] + (disp[2] - sw) / 2, disp[1] + 6, sw, sh, 12, animated=True)
    pe += P.combo_cell("Root", x + 40, y + 430, 160, label="ROOT")
    pe += P.combo_cell("Scale", x + 230, y + 430, 250, label="SCALE")
    pe += P.text("the rest (rhythm, Play, echo, space) is in the plugin window", x + 20, y + 600, 480, 60, 20, DIM,
                 just="horizontallyCentred verticallyCentred")

    x, y, w, h = RNG
    pe += P.text("RINGS", x + 22, y + 12, 300, 40, 24, CORAL, "SemiBold")
    for r, name in enumerate("ABCD"):
        cx = x + 14 + r * 146
        pe += P.text(name, cx, y + 64, 140, 50, 40, RING_COL[r], "Bold", just="horizontallyCentred verticallyCentred")
        pe += P.combo(name + " Voice", cx + 4, y + 124, 132, 44)
        pe += P.small_knob_cell(name + " Hits", cx, y + 230, w=140, label="HITS")
        pe += P.small_knob_cell(name + " Level", cx, y + 450, w=140, label="LEVEL")

    x, y, w, h = SND
    pe += P.text("SOUND", x + 22, y + 12, 200, 40, 24, CORAL, "SemiBold")
    pe += P.small_knob_cell("Decay", x + 38, y + 230, w=140)
    pe += P.small_knob_cell("Volume", x + 38, y + 450, w=140)
    P.save(os.path.join(ASSETS, "GUI-ProgramEdit.json"), "Orbit", pe, W, H, scale=0.5)


if __name__ == "__main__":
    popout()
    program_edit()
