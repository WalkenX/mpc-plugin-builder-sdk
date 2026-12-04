#!/usr/bin/env python3
"""gui_layout.py - writes assets/GUI-Popout.json, SimpleSynth's window in the MPC desktop software.

    python examples/SimpleSynth/gui_layout.py        (after a build, so build/params.json exists)

42 parameters (8 of them MPE settings), but never more than 23 on screen: the window is organised for navigation (docs/desktop-gui.md
section 2), with tools/gui_builder.py:

  header      title and the global Volume (always visible)
  SOURCE      tabs OSC 1 | OSC 2: one oscillator at a time; Pulse Width appears only for the Square wave
  FILTER      the four controls used most (mode, cutoff, resonance, envelope amount); "..." swaps them for
              the rarely used Drive and Key Track
  ENVELOPE    tabs AMP | FILTER: one reusable ADSR section, mapped to either envelope
  LFO         shape, sync, then Rate or Division depending on Sync, and the two destinations
  PLAY        glide, bend range, wheel vibrato
  MPE         a header button opens the MPC's standard MPE settings in a pop-up (gui_builder.mpe_popup()), the
              same names and grouping as the touch UI's MPE pages

Grid (design pixels, drawn at half size by scale 0.5): 24 px margins and gutters, panels 420 tall on the top
row and 290 on the bottom, cells 160 wide. 1660 x 860 -> an 830 x 430 window.
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
from gui_builder import Layout  # noqa: E402

L = Layout(os.path.join(HERE, "build", "params.json"), accent="ffd31145")
W, H = 1660, 860
root = []

# Header: title and the one global control.
root += L.text("SIMPLE SYNTH", 32, 14, 600, 56, 40, weight="Bold")
root += L.text("VOLUME", 1250, 24, 150, 36, 24, L.dim, "SemiBold", just="right verticallyCentred")
root += L.knob("Volume", 1416, 14, "knob_small_uni")
root += L.value("Volume", 1484, 24, 150, 36, just="left verticallyCentred")
root += L.mpe_button(1060, 22)

TOP, TOP_H = 84, 420           # top row of panels
BOT, BOT_H = TOP + TOP_H + 24, 290
SQUARE1, SQUARE2 = L.when("Osc1 Wave", "Square"), L.when("Osc2 Wave", "Square")

# SOURCE: one oscillator at a time (x 24, w 540).
root += L.panel(24, TOP, 540, TOP_H, "SOURCE")
root += L.tabs("osc", ["OSC 1", "OSC 2"], 244, TOP + 4, 150, 48)
osc1 = (L.segmented("Osc1 Wave", 20, 0, label="WAVE") +
        L.knob_cell("Osc1 Octave", 0, 100, label="OCTAVE") + L.knob_cell("Osc1 Level", 170, 100, label="LEVEL") +
        L.knob_cell("Pulse Width", 340, 100, when=SQUARE1))
osc2 = (L.segmented("Osc2 Wave", 20, 0, label="WAVE") +
        L.knob_cell("Osc2 Octave", 0, 100, label="OCTAVE") +
        L.knob_cell("Osc2 Semi", 170, 100, "knob_bi", label="SEMI") +
        L.knob_cell("Osc2 Detune", 340, 100, "knob_bi", label="DETUNE") +
        L.text("LEVEL", 20, 286, 90, 40, 24, L.dim, "SemiBold") + L.knob("Osc2 Level", 110, 278, "knob_small_uni") +
        L.value("Osc2 Level", 174, 286, 90, 40, just="left verticallyCentred") +
        L.text("PW", 290, 286, 50, 40, 24, L.dim, "SemiBold", when=SQUARE2) +
        L.knob("Pulse Width", 340, 278, "knob_small_uni", when=SQUARE2) +
        L.value("Pulse Width", 404, 286, 90, 40, just="left verticallyCentred", when=SQUARE2))
root += L.group(osc1, 44, TOP + 72, 500, TOP_H - 80, when=L.on_tab("osc", 0))
root += L.group(osc2, 44, TOP + 72, 500, TOP_H - 80, when=L.on_tab("osc", 1))

# FILTER: the main four; "..." swaps in the rest, in the same place (x 588, w 520).
root += L.panel(588, TOP, 520, TOP_H, "FILTER")
root += L.more_button("filterMore", 1040, TOP + 12)
main = (L.segmented("Filter Mode", 20, 0, label="MODE") +
        L.knob_cell("Cutoff", 0, 100) + L.knob_cell("Resonance", 160, 100, label="RESO") +
        L.knob_cell("Env Amount", 320, 100, "knob_bi", label="ENV AMT"))
more = (L.text("DRIVE AND KEY TRACKING", 20, 0, 440, 40, 24, L.dim) +
        L.knob_cell("Drive", 0, 100) + L.knob_cell("Key Track", 160, 100))
root += L.group(main, 608, TOP + 72, 480, TOP_H - 80, when=L.on_tab("filterMore", 0))
root += L.group(more, 608, TOP + 72, 480, TOP_H - 80, when=L.on_tab("filterMore", 1))

# ENVELOPE: one reusable ADSR section for the amp or the filter envelope (x 1132, w 504).
adsr = L.define("adsr", L.fader_cell("@A", 0, 0, label="ATTACK", w=110) +
                L.fader_cell("@D", 110, 0, label="DECAY", w=110) +
                L.fader_cell("@S", 220, 0, label="SUSTAIN", w=110) +
                L.fader_cell("@R", 330, 0, label="RELEASE", w=110))
root += L.panel(1132, TOP, 504, TOP_H, "ENVELOPE")
root += L.tabs("env", ["AMP", "FILTER"], 1336, TOP + 4, 140, 48)
root += L.use(adsr, 1164, TOP + 150, 440, 250, {"A": "Amp Attack", "D": "Amp Decay", "S": "Amp Sustain",
                                                 "R": "Amp Release"}, when=L.on_tab("env", 0))
root += L.use(adsr, 1164, TOP + 150, 440, 250, {"A": "Filt Attack", "D": "Filt Decay", "S": "Filt Sustain",
                                                 "R": "Filt Release"}, when=L.on_tab("env", 1))
root += L.group(L.text("VELOCITY", 0, 0, 150, 40, 24, L.dim, "SemiBold") +
                L.knob("Velocity", 150, -8, "knob_small_uni") +
                L.value("Velocity", 216, 0, 120, 40, just="left verticallyCentred"),
                1164, TOP + 76, 440, 48, when=L.on_tab("env", 0))

# LFO: Rate or Division, whichever Sync calls for (x 24, w 1084).
root += L.panel(24, BOT, 1084, BOT_H, "LFO")
lfo = (L.combo_cell("LFO Shape", 0, 0, 200, label="SHAPE") + L.toggle_cell("LFO Sync", 220, 0, label="SYNC") +
       L.knob_cell("LFO Rate", 390, 0, label="RATE", when=L.when("LFO Sync", "Off")) +
       L.combo_cell("LFO Div", 380, 0, 180, label="DIVISION", when=L.when("LFO Sync", "On")) +
       L.knob_cell("LFO>Pitch", 600, 0, "knob_bi", label="TO PITCH") +
       L.knob_cell("LFO>Filter", 780, 0, "knob_bi", label="TO FILTER"))
root += L.group(lfo, 64, BOT + 70, 1020, 210)

# PLAY: performance settings (x 1132, w 504).
root += L.panel(1132, BOT, 504, BOT_H, "PLAY")
root += L.group(L.knob_cell("Glide", 0, 0) + L.knob_cell("Bend Range", 160, 0, label="BEND") +
                L.knob_cell("Wheel Vib", 320, 0, label="WHEEL VIB"), 1144, BOT + 70, 480, 210)

# MPE settings: last, so the pop-up is drawn over everything.
root += L.mpe_popup(W, H)

L.save(os.path.join(HERE, "assets", "GUI-Popout.json"), "Simple Synth", root, W, H, scale=0.5)

# ---- Program Edit panel (GUI-ProgramEdit.json): a compact "front panel" ---------------------------------
# The desktop's Program Edit strip is about 359 px tall (718 design px at 0.5). Without this file it would show
# the four touch pages side by side, 2920 px wide. Instead: the ten controls that shape the sound, in three
# sections; everything else is one click away in the plugin window.
P = Layout(os.path.join(HERE, "build", "params.json"), accent="ffd31145")
pe = []
pe += P.panel(16, 16, 344, 686, "SOURCE")
pe += P.group(P.segmented("Osc1 Wave", 20, 0, label="OSC 1 WAVE", seg_w=72) +
              P.knob_cell("Osc2 Detune", 0, 110, "knob_bi", label="DETUNE") +
              P.knob_cell("Osc2 Level", 150, 110, label="OSC 2") +
              P.knob_cell("Glide", 0, 340) + P.knob_cell("Volume", 150, 340), 32, 86, 320, 600)
pe += P.panel(376, 16, 344, 686, "FILTER")
pe += P.group(P.knob_cell("Cutoff", 0, 0) + P.knob_cell("Resonance", 150, 0, label="RESO") +
              P.knob_cell("Env Amount", 0, 230, "knob_bi", label="ENV AMT") +
              P.knob_cell("LFO>Filter", 150, 230, "knob_bi", label="LFO"), 392, 86, 320, 600)
pe += P.panel(736, 16, 456, 686, "AMP ENVELOPE")
pe += P.group(P.fader_cell("Amp Attack", 0, 0, label="ATTACK", w=110) + P.fader_cell("Amp Decay", 110, 0, label="DECAY", w=110) +
              P.fader_cell("Amp Sustain", 220, 0, label="SUSTAIN", w=110) +
              P.fader_cell("Amp Release", 330, 0, label="RELEASE", w=110), 744, 110, 440, 280)
P.save(os.path.join(HERE, "assets", "GUI-ProgramEdit.json"), "Simple Synth", pe, 1208, 718, scale=0.5)
