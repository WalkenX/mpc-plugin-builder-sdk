# Changelog

All notable changes to the MPC Plugin SDK are recorded here, newest first.

## Unreleased (will become 1.2)

### New

- **MPE instruments.** An instrument can play MPE: every note with its own pitch bend, pressure and slide,
  from the pads or an MPE controller. One line in the code adds the MPE settings, with the same names and layout as
  the MPC's own MPE synths, and the MPC can set the zone and bend range itself. The MPC marks MPE instruments
  with an MPE badge on their Sounds mode tile and in the plugin browser, from `"supportsMPE": true` in
  `plugin.json`; the tile tool keeps the name clear of the badge. Simple Synth now plays MPE. See `docs/mpe.md`.
- **Plugins for the MPC desktop software.** Plugins can also be built for MPC 3 on Mac and Windows, and
  installed on your own computer to try them. This needs MPC 3.10.2 or later.
- **Desktop plugin windows.** A plugin can have its own window in the MPC desktop software, and its own panel in
  Program Edit.
- **Presets as MPC preset files**, organised in folders, as an alternative to presets built into the plugin.
- **Pictures on plugin screens.** Plugin pages on the MPC can show artwork, including pictures that change with a
  setting and simple animations.
- **A tile and icon for instruments**, shown in the MPC's Sounds browser and on the Track Edit button.
- **Five new example plugins** to learn from and play with. Each has presets, illustrated screens on the MPC and
  its own window in the MPC desktop software.
  - **Modal**: an instrument that sounds like struck bells, wooden bars, glass, metal plates and drums.
  - **Orbit**: an instrument that plays evolving rhythms and melodies by itself, in time with your song.
  - **Bloom**: an effect that turns any sound into a shimmering cloud, and can freeze it.
  - **Cathedral**: a large reverb with an optional shimmering, pitched tail.
  - **Sympathy**: an effect that makes any sound ring with a chord of strings.

  The three effects also work on the MPC Sample.
- **Install on your MPC without typing its IP address.** The SDK now finds the MPCs on your network by itself.
  Ask your AI agent to "install it on my MPC" and it does the rest. If you have more than one MPC, it asks which.
- **See a plugin's screens without an MPC.** A new tool draws them as pictures on your computer and points out
  problems such as overlapping controls.
- **More ways to style a desktop plugin window** without writing the layout by hand: a picture behind the whole
  window, your own images for tabs and "…" buttons, tabs down the side, choice buttons in a column or a grid,
  and bigger knobs (a large knob in the UI kit, or your own knob pictures at any size).
- **Listen to a plugin on your computer** with the settings you choose: the test tool can now save a sound file.
- **Signing for desktop builds**, so they can be shared with other people. Mac notarisation and Windows signing
  have not been tested yet.
- **Works with more AI agents.** As well as Claude Code and Codex, the instructions now work with GitHub
  Copilot, Cursor, Gemini CLI and OpenCode.
- **A version number for the SDK.** Every build shows it, and each new plugin records the version it was made with.
- **UI design guidance.** A new guide, `docs/ui-design.md`, covers how plugin screens should look and behave on
  the MPC and in the desktop software: touch target sizes, text sizes, contrast, states, and how to turn a short
  description into a layout. The build now warns about text that is too small to read, touch controls that are
  too small to hit, and colours with too little contrast.

### Changed

- **Track Edit icons look like the MPC's own.** `tools/make_tile.py` now makes the icon from the tile's picture
  (not a dimmed close-up of a knob): a circle on a transparent background in the tile's colours, with a white
  arrow pointing right that gets a black outer glow only where the picture is light. An icon too grey to stand
  out from the Main mode panel is lit with the accent colour. `skin_art.track_edit_icon()` does the same for art
  scripts, and `tools/validate.py` warns about an icon that is not round, has no arrow, or is too grey (with
  Pillow). The examples' icons follow the new rules (`docs/plugin-images.md`).
- **Easier to read and to touch.** Generated touch screens have larger choice buttons (at least 56 × 56 px) and
  easier-to-grab faders, control names are a lighter grey, and the MPE settings are easier to hit. Desktop
  plugin windows use 12 pt text with controls in proportion, so they stay readable when scaled down; the
  examples' windows are larger to match, and Drum Synth now has a desktop window and Program Edit panel of its
  own. Rebuild a plugin to get the new touch screen; run its `gui_layout.py` again for the new desktop window.
- Your AI agent still asks before installing, updating or removing anything, on your computer, an MPC or an MPC
  Sample.
- Shared zip files leave out desktop builds that are not properly signed, because those would not load on other
  people's computers. They include the preset files, which now work wherever the folder is copied.
- A plugin now uses either built-in presets or preset files, never both.

### Fixed

- Some text on generated plugin screens was blank.
- Tabs and "…" buttons in a desktop plugin window could ignore clicks when the panel they switch was laid
  over them. The guide now explains how to avoid it, and the build checks and the screen preview point it out.
- The screen preview now draws tabs that sit on a second or later page, and its pictures of a desktop window
  with a tab picked (`--local`) no longer overwrite the normal picture.
- The screen preview shows whole-number settings changed with `--set` as numbers (Algorithm 18), not 0.55.
- The guides no longer disagree about putting a label over a button.
- Buttons with a caption on them could be hard or impossible to press, on the MPC and in the desktop software,
  because the caption took the taps. This affected the 2-, 3- and 4-way switches on generated screens and the MPE
  settings (the MPE button, Param Lock, the zone and octave buttons). They now take taps and clicks over their
  whole area, and the MPE button a little beyond it. The build now warns about captions laid over buttons, and
  about buttons with no picture, which the MPC draws as a box with the button's name.
- Pictures in a desktop plugin window could look cut off or out of place, because the desktop software draws
  button pictures at their own size, not stretched to the button. Tabs, choice buttons and the MPE pop-up now use
  pictures made at exactly the size they are shown at, and the build warns about pictures of the wrong size. The
  screen preview now draws pictures as the MPC does, so these problems show there too.
- The MPE settings: MPE on/off now sits in the MIDI Settings section, beside the Param Lock that also keeps it.
  Param Lock switches on and off with a tap, like the other switches.
- The Stereo Delay example had no presets; it now has six.
- A plugin screen whose text settings were incomplete showed as an empty box, on the MPC and in the desktop
  plugin window, with no error. The build now catches it and says which control is wrong.
- A picture with an empty name could crash the MPC when it was drawn. Coloured panels in generated desktop
  windows (the cover over switched-off MPE settings among them) and in the Stereo Delay example had one. They now
  say "no picture" the way the MPC expects. The build now checks the pictures on every screen: it stops on an
  empty picture name, and warns about a knob or slider picture that does not divide evenly into its steps, and
  about a picture so large it takes more than 12 MB of the MPC's memory.
- Smaller fixes to building, presets, packaging and the documentation.

## 1.1

### Added

- **MPC Sample support: ability to build Knob FX.** Effect plugins run on the MPC Sample (firmware
  v1.4.0 or later, *Custom Plug-In Support* on); instruments do not. An effect's `plugin.json`
  gains `shortName`, `knobs` and `shiftKnobs`: the 3 + 3 parameters on the MPC Sample's knobs,
  which are the plugin's whole UI there. The effect template and StereoDelay include a mapping,
  the validator checks and prints it, and the deploy skill installs through the MPC Sample's
  microSD card in SD Card Access mode. See `docs/knob-fx.md`.
- **Optional background image per UI page**: a `ui.json` page can name a PNG (`background`)
  from `assets/`, drawn over the background colour and behind the controls.
- **`ui.json` `qlinkGroups`** (`"columns"` default, or `"rows"`): Q-Link group orientation for
  the whole plugin.
- New validator checks: Q-Link rectangles that cut through a control, run off the tab area or sit
  unevenly (also for hand-written skins).

### Changed

- Q-Link group rectangles are now computed from each group's controls with an equal 10 px gap on
  every side, instead of one fixed tall rectangle on every page that cut into knobs and switches.
- `gen_ui.py` warns, naming each control and the kit widget to use instead, when a UI that uses
  kit widgets still has generic sliders. Long choice lists use `knob` with the overlay `menu`
  (themed). Templates scaffold kit widgets (`knob`, `fader`, `switch`); SimpleSynth and
  StereoDelay no longer use sliders. Guidance now says never to use the plain slider in a themed UI.
- Skills and `AGENTS.md` ask after a clean build whether you want a test install on a standalone MPC,
  and must wait for a yes before installing, updating or removing anything. A clean build or an
  earlier yes is not permission.

### Fixed

- `gen_ui.py` warns when a page `background` image is missing from `assets/`.

## 1.0

First public release. An SDK for building instrument and effect plugins for
Akai MPC standalone hardware from a plain-language description, using an AI coding agent
(Claude Code or Codex), and installing them directly onto the MPC. Requires MPC OS 3.10.1 or
later with *External Plugin Support* enabled. Runs on MPC X, X SE, Live, Live II, One, One+,
Key 61, Key 37, Force (32-bit) and MPC Live III, MPC XL and later (64-bit).

- **Framework** (`framework/`): header-only `mpc_plugin.h` (parameters, MIDI, transport, state,
  programs), `mpc_vst2_abi.h` (clean-room description of the VST 2.4 binary interface),
  `mpc_resources.h`, and `dsp/` building blocks: oscillators, biquad/SVF/one-pole filters, ADSR,
  LFO, delay line, noise, smoothing, voice allocation, tempo helpers, MIDI CC and WAV helpers.
- **Tools** (`tools/`): `build.py` (one-command cross-compile for both MPC CPU families, plus
  native, with Docker support), `host-sim` (command-line host that behaves like the MPC, for
  testing on your computer), `validate.py`, `gen_ui.py` (scripted UI from `ui.json`),
  `package.py`, `mpc_remote.py` (install and manage plugins on an MPC over the network),
  `new_plugin.py`, `make_ui_kit.py` and `make_knob.py` (film-strip knobs, faders, switches).
- **UI**: the `ui.json` scripted UI system with pages, Q-Link mapping and a `ui-kit/` of
  unipolar/bipolar film-strip knobs, faders and switches in several colour themes.
- **Examples** (`examples/`): `SimpleSynth` (8-voice subtractive synth with presets),
  `StereoDelay` (tempo-synced effect) and `DrumSynth` (multi-output drum instrument).
- **Templates** for new instrument and effect projects, and JSON Schemas for `plugin.json` and
  `ui.json`.
- **Docs** (`docs/`): plugin folder format, host contract, building, install and test, DSP
  cookbook, UI guide and reference, presets, troubleshooting, FAQ and legal notes.
- **Agent skills** (`.claude/skills/`, `.agents/skills/`): new, dsp, ui, build, test, package,
  presets, deploy and troubleshoot, plus `AGENTS.md` / `CLAUDE.md`.
