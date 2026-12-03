# Changelog

All notable changes to the MPC Plugin SDK are recorded here, newest first.

## Unreleased (will become 1.2)

### Added

- **One skills tree for every agent.** The skills are written in `.agents/skills/` (read by Codex, GitHub
  Copilot, Cursor, Gemini CLI and OpenCode); `.claude/skills/` is now a generated copy for Claude Code, made by
  `python3 tools/sync_skills.py`, and CI fails if the two differ (`--check`). It stays a real copy, not a symbolic
  link, so it works on Windows checkouts. New `GEMINI.md` points Gemini CLI at `AGENTS.md`, as `CLAUDE.md` does
  for Claude Code.

- **Find MPCs on the network: `tools/mpc_discover.py`.** MPCs announce themselves over mDNS
  (`_inmusic-device._tcp`, the Network MIDI service); the script lists each one's model, host name, address and
  serial number, and whether its SSH server is on (developer mode), in a table or as JSON. Standard library only,
  no admin rights, macOS / Windows / Linux. `mpc_remote.py` uses it: leave the address out to use the only MPC on
  the network, or name it by model, host name or serial (`mpc_remote.py "MPC XL" add ...`); `mpc_remote.py find`
  lists them. Without a terminal and with several drives it now installs to the internal storage (`--drive auto`).
  New `mpc-plugin-find` skill; the deploy, new, local and test skills and AGENTS.md now find the user's MPC and
  offer it by name instead of asking for an IP address, so "install it on my MPC" needs no further input.

- **Five showcase examples**, each with original DSP, 8 built-in programs, illustrated touch pages and desktop
  layouts: `examples/Modal` (modal physical-modelling instrument: bars, bells, glass, plates, strings, drums),
  `examples/Orbit` (generative instrument: four Euclidean rhythm rings of tuned modal percussion, locked to the
  song position), `examples/Bloom` (granular cloud and freeze effect), `examples/Cathedral` (8-line FDN reverb
  with shimmer and freeze) and `examples/Sympathy` (a chord resonator of 24 tuned strings, with progressions).
  The effects ship MPC Sample Knob FX mappings.
- **Pictures on touch pages**: a page in `ui.json` can have `"art"`, pictures placed anywhere over its background:
  still images, film strips whose frame follows a parameter (an illustration of the current mode, a display that
  follows a value) and animated film strips, with optional `visibleWhen`. See "Pictures on a page" in
  `docs/ui-guide.md`; `schemas/ui.schema.json` describes it. `gui_builder.py` gains `strip()` for the same
  pictures in desktop layouts.
- **`tools/skin_art.py`**: draw skin artwork in Python (supersampled gradients, glows, panels, line art, text in
  the MPC's font, the touch page's slot geometry and `film_strip()`). The showcase examples' `art.py` files use it.
- **`host_sim render`** plays a plugin with chosen settings and writes a WAV, for listening and level checks:
  `--program`, `--set Name=V` (screen names, choice labels), `--at t:Name=V` (a change during the render),
  `--notes`/`--cc`/`--bend` for instruments, `--input drums|pluck|pad|tone|noise|silence|file.wav` for effects,
  `--bpm`, `--stopped`, `--sr`, `--block`, `--24bit`. It prints peak and RMS per second and the CPU used.

- **`VERSION` file** at the SDK root holding the SDK version. `python tools/build.py --version`
  prints it, and every build logs it, so you can tell which SDK a plugin was built with.
  `tools/new_plugin.py` also records it as `"sdk-version"` in a new project's `plugin.json`, so
  you can tell which SDK a plugin was created with.
- **`tools/preview_ui.py`** draws a plugin's skins to PNG files: every touch page, every desktop layout at its
  on-screen size (or `--zoom 2`), and what the desktop shows where there is no layout. It uses the real
  fonts (Titillium Web and Roboto, now bundled in `tools/fonts/` under the SIL Open Font License), images,
  film strips and default values, follows the MPC's visibility rules (`--set` changes a parameter first), and
  reports blank labels, empty drop-downs, missing images, text too wide for its box, overlapping controls and
  controls outside the page. `--outline` draws every control's bounds. Needs Pillow. The `mpc-plugin-ui`
  skill now looks at the previews after every UI change.
- **`tools/gui_builder.py`** writes structured desktop layouts from a short Python script: panels, control
  cells, segmented switches, tabbed sections and pages, "…" detail panels, content that follows a mode and
  reusable sections, with valid label bindings and `replacementStrings` filled in. `examples/SimpleSynth`
  ships `gui_layout.py`, a plugin window (34 parameters, at most 23 in view) and a 13-control Program Edit
  front panel. The UI kit (version 2) adds `tab_on/off` and `more_on/off`. `preview_ui.py` draws every
  tab and "…" state, reports how many parameters each view shows and warns above 30 (16 for Program Edit);
  `--local` picks a selector state. `validate.py` checks selectors: content no button can show, mismatched
  sizes and step counts. The UI skill and guides now say not to cram a screen: one task per view or page.
- **Desktop layouts** for the MPC software's plugin window and Program Edit panel. New
  `docs/desktop-gui.md` covers `GUI-Popout.json`, `GUI-ProgramEdit.json` and `GUI.json`: which file
  each place uses and the fallbacks (the touch UI at 0.57 with all pages side by side), the design
  rules (structure first: at most about 24 parameters per view, navigation with tabs, "…" detail panels
  and pages built from UI-only selectors; mouse, custom size, drawn at 2× with `scale` 0.5), the desktop
  widgets (`GuiKnob`, `GuiButton`, `GuiComboBox`, `EditNumberSlider`, `Decorator`), sharing images
  and components with the touch UI, and when a Program Edit layout is worth making.
  `validate.py` checks every `GUI*.json`. `examples/StereoDelay` ships a plugin window
  (`assets/GUI-Popout.json`). The `mpc-plugin-ui` skill has a new desktop section.
- **Sounds mode tile and Track Edit icon for instruments.** A project's `browser_images/`
  folder (`soundsmode.png`, 270 × 110; `trackedit.png`, 64 × 64) is copied into
  `Plugin Skins/browser_images/`, where the MPC picks up the plugin's tile in the Sounds mode
  browser and its icon on the Main mode TRACK EDIT button. New `tools/make_tile.py` draws both in
  the plugin's own look (a slice of UI page 1 in its kit colours, or a gradient, or your own
  picture) with the name bold and centred, plus a mock 4 × 4 grid preview; it needs Pillow. The
  validator checks names and sizes. New `docs/plugin-images.md` and skill `mpc-plugin-images`;
  SimpleSynth and DrumSynth ship a tile and icon.
- **Desktop builds for the MPC software.** `build.py --desktop` cross-compiles a plugin for
  macOS (arm64, Intel) and Windows (Intel, ARM) with zig, from any computer, alongside the
  standalone ARM builds. The libraries are listed in the output `plugin.json` as
  `macOS-arm64`, `macOS-intel64`, `windows-intel64` and `windows-arm64`. This replaces the old
  generic `--target desktop`. The MPC desktop software must be 3.10.2 or later.
- **`tools/mpc_local.py`**: install, list and remove plugins in the MPC desktop software's
  `VST2 Plugins` folder (`Documents/MPC 3` first). It tells you to use *Tools > Rescan 'External'
  Plugins* (or that the plugin appears on next start), repairs a missing macOS signature and
  clears the download flag. New `mpc-plugin-local` skill.
- **Code signing** (`tools/signing.py`; `build.py --mac-sign`, `--notarize`, `--win-sign`).
  Ad-hoc signing is automatic; a certificate is used only when exactly one exists. The build
  summary says whether the plugin will work on this computer. Notarization and Windows
  `signtool` signing are untested.
- **MPC preset files (`.xpl`)**: plugins can ship organised factory presets in the plugin
  folder's `Presets/`, authored in a simple `presets/presets.json` (new
  `schemas/presets.schema.json`; example added to SimpleSynth).
  - `tools/presets.py` with `init`, `build`, `list`, `check`, `import` and `retarget`. Values are
    keyed by parameter id, checked against the plugin, run through the compiled plugin to make
    its real state, wrapped the way the MPC stores them, and read back to verify.
  - Each file carries a fingerprint of the plugin, so `check` reports stale files, a different
    plugin or a wrong library path. `validate.py` runs a lighter check.
  - The MPC only loads a preset whose file path is the library's exact path, so `build.py`
    leaves a marker and `mpc_local.py` / `mpc_remote.py` fill in the real path on install.
  - Framework: an SDK-only `effVendorSpecific` query (describe, set and read plain values),
    plus `host_sim` `describe` / `state` commands.
- New validator checks: desktop library keys; presets.

### Changed

- `package.py` leaves `Presets/` out of zips unless `--include-presets` is given, and leaves
  desktop libraries out unless they are properly signed (macOS Developer ID and notarized;
  Windows Authenticode). `--allow-unsigned-desktop` overrides. It also writes desktop install
  and unblock instructions.
- Skills and `AGENTS.md` also offer a local install/update in the MPC desktop software (when built
  with `--desktop`), alongside the standalone MPC and MPC Sample installs, and still ask and wait
  for a yes before installing, updating or removing anything.
- A plugin ships either built-in programs (`addProgram`) or MPC preset files, never both; the presets skill, `docs/presets.md` and `AGENTS.md` now say so.
- `mpc_resources.h` finds `Content/` for a library inside a `.vst` bundle.

### Fixed

- Bool parameters now also accept the words they display, "On" and "Off", as text from the host
  (`effString2Parameter`), so `host_sim render --set Freeze=On` and hosts that type values work.
- **Blank text in generated touch UIs.** A Label draws nothing while its handle is invalid, even a fixed
  `Text` label, and `gen_ui.py` bound `text` widgets and the captions of 3- and 4-way `switch` segments to an
  unremapped `"Data"`, which is no parameter at a page's root. Text widgets are now bound to `Parameter 0`
  and segment captions to their switch's parameter; rebuild to pick it up. `ui-reference.md` 6.3 no longer
  suggests `"Invalid"` for fixed text, and `validate.py` warns about labels that would be blank and about
  drop-downs or radio buttons whose parameter has no `replacementStrings`.
- `examples/StereoDelay` had no built-in programs; it now has six.
- `build.py` warns when `--notarize` cannot take effect (no Developer ID signing, no macOS build, or no `--desktop`), says when it removes an earlier desktop build, and survives a Windows import library it cannot delete.
- `presets.py` reports a damaged saved state as an error instead of crashing, and fails if the read-back check cannot be completed.
- `package.py` warns when the built `plugin.json` cannot be read; `mpc_local.py` reuses `validate.inside` for its path check.
- The framework's SDK-only tools call accepts a parameter set only when it holds exactly one value per parameter.
- `docs/presets.md` and the presets skill had the preset uid encoding wrong and claimed the MPC
  does not browse presets in a plugin folder; both rewritten.
- `docs/ui-reference.md` and the UI skill listed `Nexa` as a skin font. It is not available to
  plugins; the fonts are `Titillium Web` and `Roboto`.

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
