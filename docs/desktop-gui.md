# Desktop layouts: GUI.json, GUI-Popout.json, GUI-ProgramEdit.json

The MPC desktop software (MPC 3 on macOS and Windows, 3.10.2 or later) draws a plugin's controls from the same
scripted-UI JSON format as the standalone MPC's touch screen, but it reads separate files that are designed for
a mouse and a resizable window. This guide covers those files: what the desktop shows when they are absent, how
to design and write one, how to share images and components with the touch UI, and when a Program Edit layout
is worth making.

You only need this when the plugin runs in the MPC desktop software (built with `--desktop`, see
`building.md`). The standalone MPCs never read these files. Read `ui-reference.md` first: the file format
(`pageData`, `componentDefinitions`, tabs, entries, bounds, handles) is the same, and this guide only covers
what differs.

## 1. What the desktop shows, and where it comes from

The desktop software has two places that show a plugin's controls:

| Place | What it is | Instruments | Effects |
| --- | --- | --- | --- |
| **Plugin window** (the "popout") | The floating window that opens when you open the plugin: an instrument's track, or an insert effect's slot. It has a toolbar with a menu whose **Scale** item zooms the layout from 50 % to 200 % (remembered per plugin). | yes | yes |
| **Program Edit panel** | The strip along the bottom of Program Edit mode when the current track plays a plugin program. | yes | no (effects have no program) |

For each, the software looks in the plugin's `Plugin Skins/` folder and uses the first file that exists:

| | Plugin window | Program Edit panel |
| --- | --- | --- |
| 1 | `GUI-Popout.json` | `GUI-ProgramEdit.json` |
| 2 | `GUI.json` | `GUI.json` |
| 3 | `TUI.json`, scaled to 0.57 | `TUI.json`, scaled to 0.57 |
| 4 | a generic list of parameter sliders | the standard plugin panel (no scripted layout) |

So `GUI.json` is the shared fallback for both places, and the two specific names override it for one place
each. A plugin that opens its own VST editor window would use that instead of any of these, but SDK plugins do
not have one.

When a hardware MPC or Force is connected to the computer in controller mode, each name is first tried with that
product's suffix, most specific first, exactly as for `TUI` and `Q-Links` on the hardware
(`ui-reference.md` 8.4): `GUI-Popout - MPC Live II.json`, `GUI - MPC Live II.json`, `GUI-Popout - MPC.json`,
`GUI - MPC.json`, `GUI-Popout - 4by4.json`, `GUI - 4by4.json`, then the plain names. You will rarely need these.

`TUI.json` and `Q-Links.json` are still loaded on the desktop (they supply the tab names and the Q-Link
mapping of a connected controller), so a desktop layout is always an addition to the touch UI, never a
replacement.

### 1.1 The default: the touch UI, scaled

Every SDK plugin has a `TUI.json` (the build generates one from `ui.json`), so with no GUI files the desktop
shows the touch UI at 0.57 of its size, in both places:

- Each 1280 × 628 touch page becomes a **730 × 358** panel. Text drawn 26 px high on the MPC becomes 15 px.
- There are no function keys on the desktop, so **all pages are laid side by side, left to right**, as one
  long strip. A four-page plugin is a 2920 px strip.
- The plugin window opens at the width of the **first** page with a horizontal scroll bar for the rest, and can
  be widened up to the whole strip. The Program Edit panel shows the whole strip.
- Touch-only behaviour does nothing with a mouse: double-click does not open the knob overlay (and its large
  value readout), touching a control does not select a Q-Link bank, and there is no hardware focus. The menu
  overlay still works: it opens as an ordinary pop-up menu. Knobs, faders and switches respond to dragging and
  clicking.

That is usable for a one- or two-page plugin, and it costs nothing. A desktop layout is worth making when it is
not good enough (section 6 says when).

## 2. Design principles: a desktop layout is not a touch page

| | Touch UI (`TUI.json`) | Desktop layout (`GUI*.json`) |
| --- | --- | --- |
| Input | A finger; big targets; double-tap opens a full-screen overlay to edit precisely. | A mouse pointer; small targets are fine; edit in place. |
| Pages | Tabs on function keys; one page at a time. | **No function keys, so no pages.** Tabs are shown side by side. |
| Size | Fixed: 1280 × 628 per page. | **Whatever suits the content** (`initialSize`), within the limits in section 3. |
| Hardware knobs | Groups of four controls, Q-Link rectangles, focus rings. | None. Lay out by signal flow; `qlinkBoundsData` is `[]`. |
| Values | Shown in the overlay while editing. | Always visible: give each control a value label, or use a widget that shows its own value. |
| Choices | Menu overlay or segmented switch. | A drop-down (`GuiComboBox`), or buttons. |

What follows from that:

1. **One canvas.** Put the whole plugin window on **one tab**. Group controls into labelled sections (headings,
   rules, panel images) instead of pages. If there are too many controls for one window, the layout needs
   editing, not paging: leave rarely used settings out (they are still saved and automatable) or make sections
   smaller. Several tabs only make sense as adjacent panels in the Program Edit strip (section 6).
2. **Size to the content**, not to the MPC screen. Shipping plugin windows are between about 450 × 250 and
   1500 × 900 logical pixels. Stay within about 1200 × 750 so the window fits a laptop screen at 100 %.
3. **Edit in place.** Knobs drag vertically, faders along their length, buttons click, choices drop down,
   numbers can be typed (`EditNumberSlider`). Nothing should need an overlay.
4. **Show values.** A `Label` of type `Value` under each knob, or a widget that displays its own value.
5. **Draw at 2×.** Lay the tab out at twice its on-screen size and set `"scale": 0.5` (section 3). Images then
   stay sharp on high-resolution screens and when the user zooms the window to 200 %.
6. **Keep the plugin's look.** Same colours, kit and fonts as the touch UI, so the plugin is recognisably the
   same on both. Sharing the image files makes this automatic (section 5).
7. **No Q-Link behaviour.** Do not add `Q-Link` actions or `Focus` rings; they do nothing on the desktop.
8. **Same rules for visibility.** Conditional controls (`additionalInvalidatingHandles`, `ui-reference.md`
   7.4) work exactly as on the MPC; a desktop layout should show and hide the same things as the touch UI.

### 2.1 Making it look finished

A desktop window is looked at closely, on a large screen, next to commercial plugins. What separates a
finished-looking layout from a page of controls:

- **A grid.** Pick one cell size and gutter (for example 160 × 200 cells, 16 px gutters, at 2×) and put every
  control on it. Equal spacing between sections, equal margins round the window.
- **Hierarchy.** A title (36 to 44 px at 2×, bold), section headings (24 px, the accent colour or a muted
  tone), control names (24 to 26 px), values (24 to 26 px, the accent colour). Never more than three text sizes
  plus the title.
- **Sections as panels.** A slightly lighter rectangle behind each section (an `Image` with only a `colour`),
  its heading inside the panel's top edge, a hairline rule under the heading. Panels make groups obvious
  without any artwork.
- **The plugin's colours.** The window background and panels from the kit's background, the accent from its
  accent; the same film strips as the touch UI. Do not introduce a second accent.
- **Controls of a kind look alike.** Same knob size for the same role, names and values centred on their
  control, toggles aligned on the same line as the knobs' centres.
- **Optional artwork.** A full-window background image drawn at 2× (a logo, panel textures, printed legends)
  lifts a layout from tidy to polished; draw it in an image editor at exactly `initialSize` and put it first
  in the root's `componentsData`. Keep text that changes (values) as Labels, not in the image.
- **Check it at 100 % and 200 %** with `tools/preview_ui.py` (section 8). Nothing clipped, nothing touching a
  panel edge, text readable at 100 %.

## 3. Size and scale

A desktop layout's tab is a version 3 tab (`ui-reference.md` 3.5) with a named root component:

```json
{
  "version": 3,
  "tabName": "Stereo Delay",
  "fnKeyIndex": 0,
  "fnKeySubIndex": 0,
  "qlinkBoundsData": [],
  "componentName": "Stereo Delay",
  "initialSize": "0 0 1400 400",
  "scale": 0.5
}
```

- `initialSize` is the root component's size in **design pixels**: every bound inside it uses those pixels.
- `scale` multiplies it to give the size on screen. `"0 0 1400 400"` at `0.5` is a 700 × 200 window.
- The window's **Scale** menu multiplies again (50 % to 200 %). With a 0.5 design, 200 % draws your images
  1:1, so they never blur.
- Images are drawn scaled to the bounds you give them, then by the total scale. Draw them at 2× their
  on-screen size and give them bounds equal to their pixel size.
- `fnKeyIndex` / `fnKeySubIndex` still have to be present and unique per tab (`0`, `0` for a one-tab file).
- The plugin window takes its width from the first tab and its height from the tallest. With one tab its size
  is fixed (apart from the Scale menu). With several, the user can widen it to show more tabs.

| Place | Height on screen | Width |
| --- | --- | --- |
| Plugin window | free (aim for 250 to 750) | free (aim for 450 to 1200) |
| Program Edit panel | **about 359** (the touch page's 628 × 0.57); taller is clipped, shorter leaves a gap | free; a wide panel scrolls with the Program Edit area |

For a Program Edit panel use `"0 0 <w> 718"` at `0.5` (or `"0 0 <w> 359"` at `1.0`).

Text sizes at 2×: 24 to 28 for labels and values (12 to 14 on screen), 36 to 44 for a title. The fonts are the
same two as on the MPC: `Titillium Web` and `Roboto` (`ui-reference.md` 1.5).

## 4. Widgets

Every widget in `ui-reference.md` section 6 loads on the desktop. These work well with a mouse:

| Widget | Use on the desktop |
| --- | --- |
| `Label` | Names (`Name`), values (`Value`), headings (`Text`). Same as on the MPC. |
| `Image` | Backgrounds, panels, rules (an `Image` with a colour and no image), film-strip indicators. |
| `Knob`, `Slider` | The touch knob and slider also drag with a mouse; fine to reuse. |
| `Meter`, `Plotter`, `Envelope`, `XYPad` | Displays; `Envelope` and `XYPad` drag with the mouse. |
| `GuiKnob` | Desktop film-strip knob or fader. |
| `GuiButton` | Desktop image button: a toggle, or one button of a radio group. |
| `GuiComboBox` | Desktop drop-down for choice parameters. |
| `EditNumberSlider` | A value you drag up and down or (with `editable`) type into. |
| `Decorator` | A small drop-down arrow drawn beside a value. |

Avoid on the desktop: `Show Overlay` actions other than `"menu overlay"` (ignored), the overlay widgets
themselves (`KnobOverlay`, `NumericOverlay`, `TextEditOverlay`, `EnvelopeOverlay`), `Q-Link` actions, and
`Focus` rings.

The desktop widgets are written like any other component (`{"version": 1, "name": ..., "type": "GuiKnob",
"data": {...}}`), and their `data` keys must be in the order shown.

### 4.0 Two bindings that fail silently

Neither of these produces an error anywhere: the control is simply drawn empty. `validate.py` (run by every
build) warns about both.

1. **Every Label needs a valid handle, even a `Text` heading.** A Label draws nothing while its handle is
   invalid, whatever its type. `"Invalid"` is never valid, and `"Data"` is not a parameter at the root of a
   tab. For a heading or title, set `"handleName": "Data"` and give the entry
   `"handle remapping": {"version": 1, "map": [{"key": "Data", "value": "Parameter 0"}]}` (every SDK plugin
   has parameter 0). Inside a reusable cell whose `Data` is already remapped to a parameter, `"Data"` is fine.
2. **Choices need `replacementStrings` in the same file.** A VST2 parameter is a plain 0 to 1 number with no
   steps, so a `GuiComboBox` lists nothing, and a `GuiButton` radio group has nothing to select, unless the
   file maps that parameter to its choice names (`ui-reference.md` 3.3). Each skin file has its **own**
   `replacementStrings`; they are not shared with `TUI.json`. Copy the array from the touch UI (with `ui.json`,
   from `build/<folder>/Plugin Skins/TUI.json`) into `pageData`, between `componentDefinitions` and `info`.
   Include bool parameters (`["Off", "On"]`) too, so their switches step cleanly.

### 4.1 GuiKnob

```json
{"version": 3, "sliderStyle": "Vertical", "sensitivityScale": 1, "filmStrip": "knob_uni.png",
 "numFrames": 127, "showsTooltip": false, "handleName": "Data"}
```

| Key | Values | Meaning |
| --- | --- | --- |
| `version` | `1` to `3`; use `3` | Version 1 has no `sliderStyle` (vertical drag); version 2 adds `sliderStyle`; version 3 adds `sensitivityScale`. |
| `sliderStyle` | `"Vertical"`, `"Horizontal"`, `"HorizontalVertical"`, `"LinearVertical"`, `"LinearHorizontal"` | How the mouse drags it: up/down, left/right, either, or (the `Linear` ones) jump to where you click along a fader. Knobs: `Vertical`. Horizontal faders: `Horizontal`. |
| `sensitivityScale` | integer, `1` | Multiplies the drag distance for a full turn; `2` makes it twice as fine. |
| `filmStrip` | image path | A vertical strip of frames, first frame = minimum (the kit's `knob_*.png` and `fader_*.png` are). |
| `numFrames` | integer | Number of frames in the strip. |
| `showsTooltip` | bool | Show the value in a tooltip while dragging. Not needed when a value label is beside it. |
| `handleName` | handle | Usually `"Data"`, remapped to `Parameter N` by the entry. |

### 4.2 GuiButton

```json
{"version": 2, "onImage": "toggle_on.png", "offImage": "toggle_off.png", "buttonId": 1,
 "numButtonsInGroup": 1, "handleName": "Data", "gestureBehaviour": "Instant"}
```

| Key | Values | Meaning |
| --- | --- | --- |
| `version` | `1` or `2`; use `2` | Version 2 adds `gestureBehaviour`. |
| `onImage`, `offImage` | image paths | Drawn when the button is on / off, scaled to its bounds. |
| `numButtonsInGroup` | `1`, or the number of choices | `1`: a toggle for a bool parameter (on = 1). More: the parameter is split into that many steps and this button selects one. |
| `buttonId` | `1` for a toggle; `0` to `n - 1` in a group | The step this button selects; it is lit while the parameter is at that step. |
| `gestureBehaviour` | `"Instant"`, `"Hold"` | `Hold` keeps the automation gesture open while the mouse is down. |

A radio group for a three-way `Mode` choice is three `GuiButton` entries bound to the same parameter, with
`numButtonsInGroup: 3` and `buttonId` 0, 1 and 2.

### 4.3 GuiComboBox

```json
{"version": 1,
 "textStyle": {"version": 1, "font": {"version": 1, "name": "Titillium Web", "style": "Regular", "height": 26},
               "colour": "ff19c6e0", "justification": "horizontallyCentred verticallyCentred", "case": "Original"},
 "style": "outlined", "backgroundColour": "0", "gap": 0, "handleName": "Data"}
```

`style` is `"standard"`, `"simple"` or `"outlined"`. Clicking it lists the choices from the file's
`replacementStrings` entry for that parameter; **without one it is empty** (4.0). Use it for choice parameters
with more than about four options.

### 4.4 EditNumberSlider

```json
{"version": 2, "textStyle": { ...TextStyleData... }, "editable": true, "handleName": "Data"}
```

Shows the value as text; dragging up and down changes it; with `editable: true` a double-click lets the user
type a value. Good for numbers that read better than they look (semitones, BPM, steps).

### 4.5 Decorator

```json
{"version": 2, "type": "Down Arrow", "foregroundColour": "ff19c6e0", "backgroundColour": "0", "handleName": "Data"}
```

A small arrow, usually beside a value that opens a menu. Hidden when its handle is invalid.

## 5. Sharing resources with the touch UI

All skin files sit side by side in `Plugin Skins/`, so a desktop layout can use anything the touch UI uses.

**Images.** Refer to the same file names. The touch UI draws kit images at 1:1 on the MPC's screen, so a desktop
layout drawn at 2× (`scale` 0.5) can use exactly the same PNGs at their pixel size and they come out sharp at
half size: the kit's 90 px knob shows as a 45 px knob. This is the simplest and most useful kind of sharing.

**Component definitions.** Put components both files need in their own file, for example
`Plugin Skins/Components.json`, shaped like `componentDefinitions` itself:

```json
{"version": 2, "importFiles": [], "localComponentDefinitions": [ {"key": "logo", "value": { ... }} ]}
```

and list it in each file's `componentDefinitions`: `"version": 2, "importFiles": ["Components.json"]`.
Paths are relative to the importing file, and image paths inside the imported file are relative to that
file. Share what means the same on both: static art, film-strip indicators, labels, panels. Keep touch
controls (with their overlay and Q-Link actions) in `TUI.json`, and mouse controls (`Gui*`) in the GUI
files: the MPC loads everything a `TUI.json` imports, so shared files should stay small and contain nothing
desktop-only.

**Whole touch pages.** A hand-written `TUI.json` that names its pages (version 3 tabs, the root components
defined in `Components.json`) lets a desktop file show a chosen page as a 0.57 panel:
`{"version": 3, "tabName": "Main", ..., "componentName": "mainPage", "initialSize": "0 0 1280 628", "scale": 0.57}`.
That is the quickest custom Program Edit panel: the page you want, not the whole strip. (Pages generated from
`ui.json` are defined inside their tabs and cannot be imported this way; share their images instead.)

### 5.1 Where the files go in a project

| Project uses | Put desktop layouts in | Images available |
| --- | --- | --- |
| `ui.json` (generated touch UI) | `assets/` (copied into `Plugin Skins/` by the build) | the kit PNGs the touch UI uses (see `build/<folder>/Plugin Skins/`), plus anything you put in `assets/` |
| `skins/` (hand-written) | `skins/`, beside `TUI.json` | everything in `skins/` |

The build copies only the kit PNGs that the generated touch UI uses. For other kit pieces (vertical faders, small
knobs, LED buttons) render a kit into `assets/` with `python tools/make_ui_kit.py --out plugins/<Name>/assets
--theme <theme>` and delete what you do not use.

## 6. Program Edit layouts: when one is worth making

On a standalone MPC, a plugin program's edit screen **is** the touch UI. On the desktop, Program Edit shows a
panel at the bottom of the window, and for a plugin it comes from `GUI-ProgramEdit.json`, else `GUI.json`, else
the touch UI at 0.57 with every page side by side (section 1.1). Effects are not programs and have no panel:
an effect only needs `GUI-Popout.json` (or `GUI.json`).

**Leave it to the touch UI** when the instrument has one or two pages, their controls are readable at 0.57, and
nothing important needs an overlay. Most small instruments are in this group.

**Make one** when any of these hold:

- The touch UI has three or more pages: the strip becomes very wide (2190 px for three), and the controls
  people reach for first are spread along it.
- You want a compact "front panel" in Program Edit (the eight or so controls that shape the sound) and the full
  editor in the plugin window.
- The touch UI relies on overlays (envelope editing, knob overlays for fine values) or on small text that
  becomes hard to read at 0.57.
- You already made a `GUI-Popout.json` and the plugin window's design is too large for a 359 px strip.

**How:**

1. Choose the controls: the main page's, or a hand-picked set, by signal flow.
2. Write `GUI-ProgramEdit.json` with one version 3 tab, `"initialSize": "0 0 <w> 718"`, `"scale": 0.5`.
   Width is free; 1000 to 1600 design pixels (500 to 800 on screen) shows well beside the pads.
3. Or, for sections that read better as separate panels, use several tabs of the same height: the desktop
   places them side by side, one after another (this is the one place where several tabs help).
4. Or reuse a touch page directly (section 5, "Whole touch pages").
5. Validate and try it (section 8).

If one design suits both places (a short plugin window), write it once as `GUI.json`. Otherwise write
`GUI-Popout.json` and `GUI-ProgramEdit.json`, and no `GUI.json`.

## 7. Worked example: Stereo Delay

`examples/StereoDelay/assets/GUI-Popout.json` is a complete desktop window for the example effect. Its touch UI
comes from `ui.json`, so the window reuses the kit PNGs the build already copies (`knob_uni.png`,
`fader_h_uni.png`, `toggle_on.png`, `toggle_off.png`) at their pixel size, on a 1400 × 400 design drawn at
`scale` 0.5: a 700 × 200 window with a title, three sections (TIME, TONE, OUTPUT) and one row of controls.

It is drawn as three panels (an `Image` with only a `colour`), each with a heading and a rule, on the kit's
dark background, with the title above. The title and headings are Text labels remapped to `Parameter 0` so
they draw (4.0), and `pageData` has `replacementStrings` for Sync, Division and Ping Pong, copied from the
touch UI, so the Division drop-down lists its choices and the switches step on and off.

It defines four cell components (name on top, control in the middle, value below), each bound to `"Data"`:

```json
{"key": "knobCell", "value": {"version": 2, "actions": [],
  "backgroundData": {"version": 1, "focussed": {"version": 1, "colour": "0", "image": ""},
                     "unfocussed": {"version": 1, "colour": "0", "image": ""}},
  "ignoreMousePresses": false, "disableCoarseDataWheel": false,
  "componentsData": [
    {"version": 2, "componentData": {"version": 1, "name": "name", "type": "Label", "data": {"version": 1,
       "textStyle": {...}, "type": "Name", "handleName": "Data"}},
     "handle remapping": {"version": 1, "map": []},
     "bounds": {"version": 1, "acceptsHWFocus": "No", "showWhenDataModelInvalid": "Show", "whenVisible": "Always",
                "boundsType": "Absolute", "bounds": "0 0 160 36"}},
    {"version": 2, "componentData": {"version": 1, "name": "knob", "type": "GuiKnob", "data": {"version": 3,
       "sliderStyle": "Vertical", "sensitivityScale": 1, "filmStrip": "knob_uni.png", "numFrames": 127,
       "showsTooltip": false, "handleName": "Data"}},
     "handle remapping": {"version": 1, "map": []},
     "bounds": {"version": 1, "acceptsHWFocus": "No", "showWhenDataModelInvalid": "Show", "whenVisible": "Always",
                "boundsType": "Absolute", "bounds": "35 46 90 90"}},
    {"version": 2, "componentData": {"version": 1, "name": "value", "type": "Label", "data": {"version": 1,
       "textStyle": {...}, "type": "Value", "handleName": "Data"}},
     "handle remapping": {"version": 1, "map": []},
     "bounds": {"version": 1, "acceptsHWFocus": "No", "showWhenDataModelInvalid": "Show", "whenVisible": "Always",
                "boundsType": "Absolute", "bounds": "0 150 160 36"}}]}}
```

`toggleCell` has a `GuiButton` in the middle, `menuCell` a `GuiComboBox` (no value label: the box shows the
value), and `faderCell` a horizontal `GuiKnob` on the fader strip. The root component places one cell per
parameter, remapping `Data` to the parameter, and shows Division or Time depending on Sync with the same
`IndexedEnabling` handles the generated touch UI uses:

```json
{"version": 2, "componentData": {"version": 1, "name": "p1", "type": "menuCell", "data": {"version": 1, "handleName": "Data"}},
 "handle remapping": {"version": 1, "map": [{"key": "Data", "value": "Parameter 1"}]},
 "bounds": {"version": 2, "acceptsHWFocus": "No", "showWhenDataModelInvalid": "Hide", "whenVisible": "Always",
            "boundsType": "Absolute", "bounds": "200 160 160 200",
            "additionalInvalidatingHandles": ["IndexedEnabling/1/2/Parameter 0"]}}
```

The build copies `assets/GUI-Popout.json` into `Plugin Skins/`, and `validate.py` reports it as
`GUI-Popout.json: 1 tab, 700 x 200 px on screen (plugin window)`. Stereo Delay is an effect, so it
has no Program Edit panel and needs no other file.

## 8. Checking and trying a layout

- `python tools/build.py plugins/<Name>` validates every `GUI*.json` it finds: the structure, that each tab's
  `componentName` exists (locally or in an import), that imports and images exist, that parameter handles are
  in range, the on-screen size and which place the file is used for, the Program Edit height, actions the
  desktop ignores, Text labels that would be blank, and drop-downs or radio buttons with no `replacementStrings`. Problems in these files are warnings, because the standalone MPCs never read them.
- **Look at it**: `python tools/preview_ui.py plugins/<Name>` draws every skin file of the built plugin to
  `build/preview/`: each touch page, each GUI layout at its on-screen size (all tabs side by side, as the
  desktop places them), and `desktop-fallback.png` (the touch pages at 0.57) for any place that has no GUI
  file. It uses the real fonts, images and film strips, the parameters' default values and display text, and
  the MPC's visibility rules, and it prints what it finds wrong: blank labels, empty drop-downs, missing
  images, text too wide for its box, overlapping controls, controls outside the page. Options:
  `--set Sync=Off` (a choice by name, or any parameter as a 0..1 value) to see conditional controls,
  `--zoom 2` for Retina / the 200 % Scale setting, `--outline` to draw every control's bounds and problems in
  red, `--file GUI-Popout.json` for one file. Generic MPC widgets (generic knobs and sliders, meters,
  envelopes) are drawn as simple stand-ins; everything made of images is drawn as it is.
- Then try it in the MPC software: build with `--desktop`, install with `tools/mpc_local.py` (skill
  `mpc-plugin-local`, only when the user asks), open the plugin window and Program Edit. After changing a
  layout, reinstall and restart the MPC software if the change does not appear.
- Check: the window size at 100 %, the Scale menu at 200 % (images sharp), every control drags or clicks, the
  values update while the plugin plays, conditional controls appear and disappear with their switch, and (for
  instruments) the Program Edit panel fits the strip.

## 9. Checklist

- [ ] `pageData.version` 1, `componentDefinitions.version` 2, version 3 tabs with `componentName`,
      `initialSize` and `scale`; the key order of `ui-reference.md`.
- [ ] Plugin window: one tab, designed at 2× with `scale` 0.5, under about 1200 × 750 on screen.
- [ ] Program Edit (instruments only, when worth it): 718 design pixels tall at 0.5.
- [ ] No pages, no overlays, no Q-Link actions or focus rings; every value visible.
- [ ] Every Text label (title, headings) remapped to `Parameter 0`; `replacementStrings` for every choice and
      bool parameter shown, copied from `TUI.json`.
- [ ] A grid, three text sizes plus a title, sections as panels, the plugin's own colours (2.1).
- [ ] Images shared with the touch UI by file name; shared components in a small imported file.
- [ ] Files in `assets/` (with `ui.json`) or `skins/` (hand-written skins).
- [ ] `validate.py` clean, `preview_ui.py` reports no problems and the PNGs look right (also with `--set` for
      each conditional control and `--zoom 2`), and tried in the MPC software.
