---
name: mpc-plugin-ui
description: Design or change an MPC plugin's touch-screen UI and hardware knob (Q-Link) mapping, via the simple ui.json layout (film-strip knobs, faders and switches from the SDK's UI kit) or the full Plugin Skins JSON format (TUI.json, Q-Links.json). Also the MPC desktop software's own layouts (GUI.json, GUI-Popout.json, GUI-ProgramEdit.json) for its plugin window and Program Edit panel. Use when the user wants pages, knobs, faders, switches, layout, labels, themes, conditional controls, images or custom skins for their plugin, or a better-looking plugin window or Program Edit panel in the MPC desktop software.
---

# Plugin UI on the MPC

The MPC draws plugin UIs from JSON skins in `Plugin Skins/`. Two ways to produce them. Use A unless the user asks for something it cannot do.

**MPC Sample**: it ignores skins and `ui.json`. It loads effects only, and an effect's only UI there is 6 Knob FX parameters: `knobs` (knobs 1–3) and `shiftKnobs` (knobs 1–3 with SHIFT held) in `plugin.json`, each `{"parameter": <0-based index>, "label": "<about 8 chars>"}`, plus `shortName` (≤ 12 chars) for the list. See `docs/knob-fx.md`.

**Always look at what you made.** After every UI change and build, run `python tools/preview_ui.py plugins/<Name>` and **open the PNGs it writes to `plugins/<Name>/build/preview/`** (read the image files): one per touch page, one per desktop layout, and `desktop-fallback.png`. Fix every WARN it prints (blank labels, empty drop-downs, missing images, text too wide, overlaps, controls outside the page), and look for what a tool cannot judge: alignment, spacing, hierarchy, colours. For conditional controls preview each state (`--set "Sync=Off"`); for desktop layouts also `--zoom 2`; `--outline` shows every control's bounds. Show the user the preview PNG paths when you hand over a UI. It needs Pillow (`python3 -m pip install pillow`; ask before installing packages if the user has not agreed to it).

## A. The simple way: `ui.json` with the UI kit (default)

Edit `plugins/<Name>/ui.json`; `tools/build.py` turns it into the skin files. Full format: `docs/ui-guide.md`; schema: `schemas/ui.schema.json`. **Never use the generic `slider` in a themed UI. Every parameter you show gets a kit widget (`knob`, `fader` or `switch`).** A bare parameter name in `controls` and `"widget": "slider"` both give the MPC's plain generic bar, which looks out of place beside film-strip knobs; there is no case that needs it (long choice lists use `knob` with `"overlay": "menu"`). The kit graphics live in `ui-kit/` (look at `ui-kit/preview.png`; `ui-kit/README.md` explains them).

```json
{ "kit": "mpc-red",
  "pages": [ { "name": "FILTER", "controls": [
      { "param": "Cutoff",  "widget": "knob" },
      { "param": "Reso",    "widget": "knob" },
      { "param": "Mode",    "widget": "switch" },
      { "param": "Env Amt", "widget": "knob", "polarity": "bipolar" },
      { "param": "Attack",  "widget": "fader" }, { "param": "Decay", "widget": "fader" },
      { "param": "Sustain", "widget": "fader" }, { "param": "Release", "widget": "fader" },
      { "param": "Shape",   "widget": "knob", "overlay": "menu" },
      { "param": "Rate",    "widget": "knob", "visibleWhen": { "param": "Sync", "choice": "Off" } },
      "empty", { "widget": "text", "text": "Modulation" } ] } ] }
```

- Controls are parameter **names** exactly as declared in code (not ids). `build/params.json` lists them after a native build.
- ≤ 16 controls per page, reading order into a 4 × 4 grid that matches the 16 hardware knobs. The MPC itself does not require a grid (hand-written skins place controls freely), but the knobs work in **groups of four** and the focus rectangle wraps a group, so arrange controls as blocks of four in ONE orientation (see "Q-Link groups" below). Each block should be one coherent set, so the interface looks intentionally aligned; page names ≤ 8 characters; ≤ 32 pages.
- Widgets: `knob`, `fader`, `switch` (kit), `text`, `empty`; `slider` (generic bar) exists only for a plugin with no kit widgets at all, so do not use it. `polarity` (`auto` / `unipolar` / `bipolar`) on knobs and faders. `overlay: "menu"` for long choice lists. `visibleWhen` shows a control only for a given choice/bool value.
- `kit`: `mpc-red` (default), `amber`, `cyan`, `lime`, `violet`, `mono`, or `{ "theme": "...", "accent": "AARRGGBB" }`. One theme per plugin. The build renders it (cached in `build/`) and copies only the PNGs the layout uses.
- `switch` needs a bool or a choice parameter with ≤ 4 choices; the generator fails with a hint otherwise.
- Bool and choice parameters automatically get discrete steps and labels.

### Which widget (apply these, in order)

1. **Bool → `switch`.** Choice with 2–4 options → `switch` (captioned segments). Choice with 5+ → `knob` + `"overlay": "menu"` (themed; double-tap lists every choice).
2. **Levels, mix, dry/wet, sends, envelope stages → `fader`.** Put A, D, S, R as four faders in one row or one column.
3. **Anything centred on zero (pan, tune, pitch offset, signed mod amounts) → `knob`, bipolar.** Auto-detection catches centre-zero defaults; set `"polarity": "bipolar"` when the range is signed but the default is not zero.
4. **Every other continuous parameter (cutoff, resonance, drive, time, feedback, rate, depth, width) → `knob`.**
5. Value text is the point (note names, divisions, ratios) or the list is long → still `knob` + `"overlay": "menu"`, never `slider`.
6. **Design in blocks of four.** One related set per group of four in the plugin's `qlinkGroups` orientation (envelope ADSR, filter cutoff/resonance/drive/tracking, delay time/feedback/tone/mix); never split a set across two blocks; use `empty` or a `text` heading rather than a stray control to complete a block. The orientation is per plugin, never per page or mixed (see below).
7. Same role, same widget on every page. Top row of page 1 = the four controls touched first, knobs or faders, never switches. Group by signal flow; keep a section's mode switch beside the knobs it affects. Rarely used settings go on a `MORE` page; leave them out of the UI if they are rarely touched (still saved and automatable).
8. Theme: `mpc-red` unless the plugin has a character (`amber` drums/analogue, `cyan` delay/reverb/digital, `lime`/`violet` playful, `mono` utilities) or the user names a colour (`accent`).

**Q-Link groups and their rectangles.** The 16 knobs work in groups of four, and the MPC draws a rectangle around the active group. `ui.json` has ONE group orientation for the whole plugin, `"qlinkGroups"`: `"columns"` (default: a group is a column of four slots, i.e. controls *n*, *n*+4, *n*+8, *n*+12 in reading order, matching the hardware knob columns) or `"rows"` (a group is a row: four consecutive controls). Pick the orientation first, then design every related set (envelope, filter, delay) as exactly one group in THAT orientation, so the rectangle encloses one coherent set. Never mix orientations (a set laid out as a row under `"columns"` is sliced by four column rectangles). The generator sizes each rectangle to enclose its group's slots with an equal gap on every side, so a rectangle cannot cut into a control; `validate.py` warns ("cuts through", "runs off", "sits unevenly") if one does, which is mainly a risk in hand-written skins and with `background` artwork: keep art out of the gaps between groups, or aligned to them.

Regenerate by rebuilding (`python tools/build.py plugins/<Name>`), or run the generator alone for a quick check:
`python tools/gen_ui.py --params plugins/<Name>/build/params.json --ui plugins/<Name>/ui.json --out "plugins/<Name>/build/<Manufacturer> - VST - <Name>/Plugin Skins" --kit-cache plugins/<Name>/build`. Read its output: **a `WARNING` about generic sliders is a defect: change every control it lists to the widget it suggests and rebuild until it is gone** (the build shows it too). Read its NOTE lines (bipolar auto-detection) and fix any ERROR (it names the control and the allowed values).

## B. Full control: hand-written skins

Create `plugins/<Name>/skins/` containing `TUI.json`, `Q-Links.json` and any images; the build copies it verbatim and does not run the generator. Start from the generated files in `build/<folder>/Plugin Skins/` (they already contain the kit PNGs and the component definitions for knobs, faders, toggles and segments) and edit. `python tools/make_ui_kit.py --out plugins/<Name>/skins --theme cyan` renders a full kit there, including vertical faders, small knobs and LED buttons that `ui.json` does not use; `ui-kit/README.md` gives the TUI.json snippet for each. The complete format, every widget and every key, is in `docs/ui-reference.md`; read the relevant sections before editing. Critical facts:
- Every object has an integer `version` the MPC checks; wrong versions or a missing key make the **whole file fail**, and the plugin then shows no tabs at all.
- `"Parameter N"` handles are 0-based parameter indices; `Q-Links.json` `Tab`/`SubTab` are 1-based; knob values are 0-based indices or -1.
- Overlay widgets need the documented duplicate `version` keys; do not "fix" them.
- Film-strip frames and button images are drawn at their native pixel size, never scaled: size the entry bounds to the asset. Labels do not intercept touches, so captions can sit over buttons.
- Tab area is 1280 × 628; overlays 1280 × 800; fonts Titillium Web / Roboto only; images PNG/JPEG relative to the file; colours `AARRGGBB`.
- Run `python tools/validate.py plugins/<Name>` after editing; it checks versions, indices, image presence and JSON validity.

## C. The MPC desktop software: GUI layouts (plugin window, Program Edit)

Only for plugins built with `--desktop`. Read `docs/desktop-gui.md` before writing one. Facts that decide the design:
- The desktop reads `GUI-Popout.json` (plugin window), `GUI-ProgramEdit.json` (Program Edit panel, **instruments only**: effects have no program) and `GUI.json` (fallback for both). Without them it shows `TUI.json` at **0.57** (each page 730 × 358) with **all pages side by side**, the window opening at the first page's width. The standalone MPCs never read GUI files.
- **Different design rules from the touch UI**: mouse, not finger; **no function keys, so no pages**: the plugin window is ONE tab, one canvas, sections with headings instead of pages; **custom size** chosen for the content (aim 450–1200 × 250–750 on screen); every value visible (value labels; `GuiComboBox` for choices); no overlays (only `"menu overlay"` works, as a pop-up), no Q-Link actions, rectangles or focus rings; group by signal flow, not blocks of four.
- Version 3 tab: `componentName` (a component in `localComponentDefinitions`), `initialSize` in design pixels, `scale`. **Design at 2× with `"scale": 0.5`** so images are sharp on Retina and at the window's 200 % Scale setting; then kit PNGs made for the MPC screen are used at their pixel size (a 90 px knob shows at 45 px).
- Program Edit panel: about **359 px tall on screen** (`"0 0 <w> 718"` at 0.5); width free (it scrolls). Several tabs there sit side by side as adjacent panels, the one place several tabs help.
- **Two silent failures (the control draws empty, no error), both warned about by the build's validation:** (1) every Label needs a valid handle, even a `Text` heading: use `"handleName": "Data"` with the entry's remap `Data` -> `Parameter 0` for titles and headings (never `"Invalid"`, never bare `"Data"` at a tab's root); (2) each GUI file needs its own `replacementStrings` (copy the array from `TUI.json`) for every choice and bool parameter it shows, or `GuiComboBox` lists nothing and radio buttons select nothing.
- **Look finished** (`docs/desktop-gui.md` 2.1): one grid of cells and gutters; title + at most three text sizes; each section a lighter panel (`Image` with only a `colour`) with its heading and a hairline rule inside; the kit's background and accent; same widget and size for the same role; optional full-window 2× background art with values kept as Labels. Check at 100 % and 200 %.
- Mouse widgets: `GuiKnob` (film strip, `sliderStyle` `Vertical` for knobs, `Horizontal` for faders), `GuiButton` (toggle, or radio group via `numButtonsInGroup` / `buttonId` 0..n-1), `GuiComboBox`, `EditNumberSlider`, `Decorator`; plus `Label`, `Image`, `Knob`, `Slider`, `Meter`. Key order as in `docs/desktop-gui.md` section 4.
- **Share with the touch UI**: same image file names (all skin files sit in `Plugin Skins/`); shared component definitions in a small `Components.json` listed in each file's `importFiles` (paths relative to the importing file; keep touch-only and `Gui*` widgets out of shared files). A hand-written TUI with named pages lets a GUI file show one chosen touch page at 0.57.
- Where: with `ui.json`, put GUI files in `plugins/<Name>/assets/` (copied into `Plugin Skins/`; the kit PNGs the touch UI uses are available, render more with `make_ui_kit.py --out plugins/<Name>/assets`); with hand-written skins, in `skins/`.
- **Program Edit layout, when worth it**: offer one for an instrument with 3+ touch pages, a TUI that relies on overlays or small text, or when a compact "front panel" (the 8 or so key controls) in Program Edit plus the full editor in the plugin window suits the plugin. One or two clean pages: leave Program Edit to the scaled TUI. Never for effects.
- Worked example: `examples/StereoDelay/assets/GUI-Popout.json` (one tab, 1400 × 400 at 0.5, reusing the kit PNGs).
- The build's validation checks every `GUI*.json` (components, imports, images, parameter handles, on-screen size, Program Edit height, ignored overlays); fix its warnings. Draw it with `tools/preview_ui.py` and look at the PNG (the host simulator does not draw layouts); to see it for real, install in the MPC software (`mpc-plugin-local`, only when the user says so) to look at it.

When a plugin is built with `--desktop` and has more than one touch page, or the user mentions the desktop window looking small or cramped, offer a desktop layout (plugin window, and for instruments say whether a Program Edit layout is worth it and why).

An instrument's **Sounds mode tile and Track Edit icon** (`browser_images/soundsmode.png`, `trackedit.png`) are not part of the skin: use the `mpc-plugin-images` skill. Keep them in the same colours as the UI; if you change the theme or accent, offer to regenerate them.

Own knob artwork instead of the kit: `python tools/make_knob.py plugins/<Name>/assets/knob.png --frames 127 --size 90` then `"knobImage": "knob.png"` in `ui.json` (files in `assets/` are copied into `Plugin Skins/`).
