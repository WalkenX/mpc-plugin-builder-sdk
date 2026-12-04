#!/usr/bin/env python3
"""gui_builder.py - build structured desktop layouts (GUI-Popout.json, GUI-ProgramEdit.json) in a few lines.

Writing a scripted layout by hand is hundreds of lines of nested JSON, which pushes layouts towards one flat page
of knobs. This module gives the building blocks of a navigable layout instead (docs/desktop-gui.md section 2):

    panels with headings          panel(), text()
    artwork                       image(), strip() (a picture that follows a parameter, or animates)
    standard control cells        knob_cell(), large_knob_cell(), fader_cell(), toggle_cell(), combo_cell(),
                                  segmented() (a row, a column or a grid of choices)
    your own knob or fader art    add_strip("dial", "dial.png", 180, 180) then knob_cell(..., kind="dial")
    tabs that switch content      tabs() + group(..., when=L.on_tab(id, i))         (pages, tabbed sections)
    "..." detail panels           more_button() + group(..., when=L.on_tab(id, 0/1))
                                  (both take on_image= / off_image= for your own button art)
    a picture behind everything   save(..., background_image="panel.png")
    MPE settings (MPE plugins)    mpe_button() + mpe_popup(): the MPC's standard MPE settings in a pop-up
    content that follows a mode   group(..., when=L.when(param, choice))
    reusable sections             define() + use(name, rect, handles={"Rate": "LFO Rate", ...})

Every function returns a LIST of pieces: combine them with + and collect them in one list for save().
Parameters are given by NAME (from build/params.json), every bound Label gets a valid handle, and the file's
replacementStrings are filled in for every choice and bool parameter it shows (so drop-downs, segmented switches
and switches work). Coordinates are design pixels; save(..., scale=0.5) draws the window at half size (the 2x rule).

Example (examples/SimpleSynth/gui_layout.py is a complete one):

    import sys; sys.path.insert(0, "tools")
    from gui_builder import Layout
    L = Layout("plugins/MyPlugin/build/params.json", accent="ffd31145")
    root = []
    root += L.panel(24, 24, 600, 400, "OSCILLATOR")
    root += L.tabs("osc", ["OSC 1", "OSC 2"], 360, 32, 120, 44)
    root += L.group(L.knob_cell("Osc1 Level", 0, 0), 40, 100, 160, 200, when=L.on_tab("osc", 0))
    root += L.group(L.knob_cell("Osc2 Level", 0, 0), 40, 100, 160, 200, when=L.on_tab("osc", 1))
    L.save("plugins/MyPlugin/assets/GUI-Popout.json", "My Plugin", root, 1400, 900, scale=0.5)

Then build and look at it: python tools/preview_ui.py plugins/MyPlugin (it also draws every tab state).
Standard library only. Python 3.9+.
"""

import json
import os

KIT = {   # UI kit images (tools/make_ui_kit.py): file, frame size, frames
    "knob_uni": ("knob_uni.png", (90, 90), 127), "knob_bi": ("knob_bi.png", (90, 90), 127),
    "knob_small_uni": ("knob_small_uni.png", (56, 56), 127), "knob_small_bi": ("knob_small_bi.png", (56, 56), 127),
    "knob_large_uni": ("knob_large_uni.png", (140, 140), 127), "knob_large_bi": ("knob_large_bi.png", (140, 140), 127),
    "fader_h_uni": ("fader_h_uni.png", (248, 36), 127), "fader_h_bi": ("fader_h_bi.png", (248, 36), 127),
    "fader_v_uni": ("fader_v_uni.png", (36, 160), 127), "fader_v_bi": ("fader_v_bi.png", (36, 160), 127),
}


class Layout:
    def __init__(self, params_json, accent="ffd31145", text="ffe6e6e6", dim="ff9a9a9e", background="ff141415",
                 panel="ff232325", rule="ff3a3a3c", font="Titillium Web", kit=None):
        """accent: headings, selected tabs and segments, the kit's arcs; text: values; dim: control names.
        kit: the UI kit colours for the tab, "..." and button art made at other sizes (_art()): a theme name or
        {"theme": .., "accent": ..} as in ui.json. By default the project's own: the "kit" of its ui.json (or
        mpe_ui.json), found from params_json (<project>/build/params.json); without one, `accent`."""
        with open(params_json, encoding="utf-8") as f:
            self.params = json.load(f)["params"]
        self.by_name = {p["name"]: p for p in self.params}
        self.accent, self.text_colour, self.dim, self.background = accent, text, dim, background
        self.panel_colour, self.rule_colour, self.font = panel, rule, font
        self.defs = {}          # component name -> definition
        self.used = set()       # parameter indices shown
        self.locals = {}        # selector id -> number of states
        self.images = set()
        self.kit = dict(KIT)    # film strips by kind; add_strip() adds your own
        self.stepped = {}       # parameter index -> value names, for whole-number parameters shown as drop-downs
        self.sized = {}         # image file -> (kit art, on, w, h): kit button art drawn by save() at a size of its own
        self.kit_spec = kit if kit is not None else self._project_kit(params_json)
        self._n = 0

    # ---- kit button art at the size it is used ---------------------------------------------
    # The desktop draws a button's images at their own size, not scaled to the button (the "on" image centred, the
    # "off" image from the top-left corner), so a picture that is not exactly the button's size looks cut off or
    # out of place. Kit art (tabs, "..." buttons, plain buttons) is therefore made at the size each button is placed
    # at: the kit's own file at its own size, otherwise <art>_<on|off>_<w>x<h>.png, which save() draws next to the
    # layout file in the project's kit colours (Layout(kit=...)).
    KIT_ART = {"tab": (160, 56), "more": (48, 32), "button": None}

    def _art(self, art, on, w, h):
        w, h = int(round(w)), int(round(h))
        state = "on" if on else "off"
        if self.KIT_ART.get(art) == (w, h):
            return "%s_%s.png" % (art, state)
        name = "%s_%s_%dx%d.png" % (art, state, w, h)
        self.__dict__.setdefault("sized", {})[name] = (art, on, w, h)     # (layout subclasses made before "sized")
        return name

    @staticmethod
    def _project_kit(params_json):
        """The "kit" of the project's ui.json, or of mpe_ui.json (a hand-written skin), or None."""
        project = os.path.dirname(os.path.dirname(os.path.abspath(params_json)))
        for name in ("ui.json", "mpe_ui.json"):
            try:
                with open(os.path.join(project, name), encoding="utf-8") as f:
                    spec = json.load(f)
            except (OSError, ValueError):
                continue
            if isinstance(spec, dict) and spec.get("kit") is not None:
                return spec["kit"]
        return None

    def write_art(self, out_dir, only=None):
        """Draw the kit art this layout made at sizes of its own (tab_on_120x48.png, ...) into out_dir. save() does
        this by itself; call it when you write the layout JSON yourself (pieces of this layout in a hand-written
        file). only: the image names to draw (by default all)."""
        self._render_sized(out_dir, only)

    def _render_sized(self, out_dir, only=None):
        if not getattr(self, "sized", None):
            return
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "_gui_builder_kit", os.path.join(os.path.dirname(os.path.abspath(__file__)), "make_ui_kit.py"))
        kit = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(kit)
        spec = getattr(self, "kit_spec", None)
        spec = {"theme": spec} if isinstance(spec, str) else (spec if isinstance(spec, dict) else {})
        theme = spec.get("theme") if spec.get("theme") in kit.THEMES else "mpc-red"
        accent = spec.get("accent") or (kit.THEMES[theme] if spec.get("theme") in kit.THEMES else self.accent)
        th = kit.make_theme(theme, accent=accent)
        for name, (art, on, w, h) in sorted(self.sized.items()):
            if only is not None and name not in only:
                continue                    # replaced by the layout's own art after it was placed
            if art == "tab":
                rows = kit.render_tab(th, on, w, h)[0]
            elif art == "more":
                rows = kit.render_more(th, on, w, h)[0]
            else:
                rows = kit.render_button(th, on, w, h, led=False)[0]
            kit.write_png(os.path.join(out_dir, name), w, rows)

    def add_strip(self, kind, path, w, h, frames=127):
        """Register your own knob or fader film strip (vertical, frame 0 = minimum at the top, each frame w x h,
        drawn at that size: make it at the size you want it shown, e.g. tools/make_knob.py --size 180). Then use it
        anywhere a kind is taken: knob(..., kind="dial"), knob_cell(..., kind="dial"), fader(..., kind=...)."""
        self.kit[kind] = (path, (int(w), int(h)), int(frames))
        return kind

    def _strip(self, kind):
        if kind not in self.kit:
            raise KeyError("no film strip %r: use one of %s, or add_strip() your own" % (kind, ", ".join(sorted(self.kit))))
        return self.kit[kind]

    # ---- handles -------------------------------------------------------------------------
    def handle(self, param):
        """'Cutoff' or 'Parameter 11' or 11 -> 'Parameter 11' (and remember it is shown)."""
        if isinstance(param, int):
            idx = param
        elif isinstance(param, str) and param.startswith("Parameter "):
            idx = int(param.split()[1])
        elif param in self.by_name:
            idx = self.by_name[param]["index"]
        else:
            raise KeyError("no parameter named %r (names are in build/params.json)" % param)
        self.used.add(idx)
        return "Parameter %d" % idx

    def choices(self, param):
        p = self.params[int(self.handle(param).split()[1])]
        return p.get("choices") or []

    def _steps(self, param):
        """A whole-number parameter (kind "int", with "min" and "max" in params.json) shown as a drop-down needs its
        values as replacementStrings, like a choice parameter; remember them for save()."""
        if isinstance(param, str) and param.startswith("@"):
            return
        p = self.params[int(self.handle(param).split()[1])]
        if not p.get("choices") and p.get("kind") == "int" and isinstance(p.get("min"), int) \
                and isinstance(p.get("max"), int) and 2 <= p["max"] - p["min"] + 1 <= 128:
            self.stepped[p["index"]] = [str(v) for v in range(p["min"], p["max"] + 1)]

    def when(self, param, choice):
        """Visibility: only while a choice/bool parameter is at `choice` (a name or an index)."""
        ch = self.choices(param)
        i = ch.index(choice) if isinstance(choice, str) else int(choice)
        return "IndexedEnabling/%d/%d/%s" % (i, max(2, len(ch)), self.handle(param))

    def on_tab(self, selector, index):
        """Visibility: only while UI selector `selector` (made by tabs() or more_button()) is at `index`."""
        n = self.locals.get(selector)
        if n is None:
            raise KeyError("selector %r is not defined yet: call tabs() or more_button() first" % selector)
        return "IndexedEnabling/%d/%d/Local/%d/%s" % (index, n, n, selector)

    # ---- JSON shapes ---------------------------------------------------------------------
    def _style(self, size, colour, weight="Regular", just="horizontallyCentred verticallyCentred", case="Original"):
        return {"version": 1, "font": {"version": 1, "name": self.font, "style": weight, "height": float(size)},
                "colour": colour, "justification": just, "case": case}

    @staticmethod
    def _entry(name, type_, data, rect, remap=None, when=None, hide_invalid=False):
        x, y, w, h = rect
        bounds = {"version": 2 if when else 1, "acceptsHWFocus": "No",
                  "showWhenDataModelInvalid": "Hide" if hide_invalid else "Show", "whenVisible": "Always",
                  "boundsType": "Absolute", "bounds": "%g %g %g %g" % (x, y, w, h)}
        if when:
            bounds["additionalInvalidatingHandles"] = list(when) if isinstance(when, (list, tuple)) else [when]
        return {"version": 2, "componentData": {"version": 1, "name": name, "type": type_, "data": data},
                "handle remapping": {"version": 1, "map": [{"key": k, "value": v} for k, v in (remap or {}).items()]},
                "bounds": bounds}

    @staticmethod
    def _definition(children, colour="0"):
        side = {"version": 1, "colour": colour, "image": ""}
        return {"version": 2, "actions": [], "backgroundData": {"version": 1, "focussed": dict(side), "unfocussed": dict(side)},
                "ignoreMousePresses": False, "disableCoarseDataWheel": False, "componentsData": children}

    def _bound(self, param):
        """remap for a widget bound to a parameter, or to 'Data' of the enclosing reusable section."""
        if isinstance(param, str) and param.startswith("@"):
            return {"Data": param[1:]}           # a named handle of a reusable section (see define())
        return {"Data": self.handle(param)}

    # ---- basic pieces --------------------------------------------------------------------
    def text(self, text, x, y, w, h, size=26, colour=None, weight="Regular", just="left verticallyCentred",
             case="Original", when=None):
        """Fixed text. Bound to Parameter 0 so it draws (a Label shows nothing while its handle is invalid)."""
        data = {"version": 1, "textStyle": self._style(size, colour or self.text_colour, weight, just, case),
                "type": "Text", "handleName": "Data", "text": text}
        return [self._entry("text " + text, "Label", data, (x, y, w, h), {"Data": "Parameter 0"}, when)]

    def name(self, param, x, y, w, h, size=24, colour=None, just="horizontallyCentred verticallyCentred", when=None):
        data = {"version": 1, "textStyle": self._style(size, colour or self.dim, "SemiBold", just, "Upper Case"),
                "type": "Name", "handleName": "Data"}
        return [self._entry("name", "Label", data, (x, y, w, h), self._bound(param), when, True)]

    def value(self, param, x, y, w, h, size=24, colour=None, just="horizontallyCentred verticallyCentred", when=None):
        data = {"version": 1, "textStyle": self._style(size, colour or self.text_colour, "Regular", just),
                "type": "Value", "handleName": "Data"}
        return [self._entry("value", "Label", data, (x, y, w, h), self._bound(param), when, True)]

    def rect(self, x, y, w, h, colour, when=None):
        return [self._entry("rect", "Image", {"version": 2, "imageType": "Regular", "colour": colour, "image": "Invalid"},
                           (x, y, w, h), None, when)]

    def image(self, path, x, y, w, h, when=None):
        self.images.add(path)
        return [self._entry(path, "Image", {"version": 2, "imageType": "Regular", "colour": "0", "image": path},
                           (x, y, w, h), None, when)]

    def strip(self, path, x, y, w, h, frames, param=None, animated=False, when=None):
        """A picture from a vertical film strip: the frame follows `param` (an illustration per mode, a display
        that follows a value), or cycles by itself with animated=True. Not a control: it takes no clicks."""
        self.images.add(path)
        data = {"version": 2, "imageType": "FilmStrip", "colour": "0", "image": path, "numFrames": int(frames),
                "handleName": "Data"}
        if animated:
            data["animated"] = True
        remap = self._bound(param) if param is not None else {"Data": "Parameter 0"}
        return [self._entry(path, "Image", data, (x, y, w, h), remap, when)]

    def knob(self, param, x, y, kind="knob_uni", when=None):
        f, (w, h), frames = self._strip(kind)
        self.images.add(f)
        data = {"version": 3, "sliderStyle": "Vertical", "sensitivityScale": 1, "filmStrip": f, "numFrames": frames,
                "showsTooltip": False, "handleName": "Data"}
        return [self._entry("knob", "GuiKnob", data, (x, y, w, h), self._bound(param), when, True)]

    def fader(self, param, x, y, kind="fader_h_uni", when=None):
        f, (w, h), frames = self._strip(kind)
        self.images.add(f)
        data = {"version": 3, "sliderStyle": "Vertical" if w < h else "Horizontal", "sensitivityScale": 1,
                "filmStrip": f, "numFrames": frames, "showsTooltip": False, "handleName": "Data"}
        return [self._entry("fader", "GuiKnob", data, (x, y, w, h), self._bound(param), when, True)]

    def toggle(self, param, x, y, when=None):
        self.images.update(("toggle_on.png", "toggle_off.png"))
        data = {"version": 2, "onImage": "toggle_on.png", "offImage": "toggle_off.png", "buttonId": 1,
                "numButtonsInGroup": 1, "handleName": "Data", "gestureBehaviour": "Instant"}
        return [self._entry("toggle", "GuiButton", data, (x, y, 64, 32), self._bound(param), when, True)]

    def combo(self, param, x, y, w=200, h=44, when=None, colour=None, style="outlined", just=None):
        """A drop-down. A whole-number parameter (1 to 15 channels, 0 to 96 semitones) lists its values."""
        self._steps(param)
        data = {"version": 1, "textStyle": self._style(24, colour or self.text_colour,
                                                       just=just or "horizontallyCentred verticallyCentred"),
                "style": style, "backgroundColour": "0", "gap": 0, "handleName": "Data"}
        return [self._entry("menu", "GuiComboBox", data, (x, y, w, h), self._bound(param), when, True)]

    # ---- cells: name on top, control, value below (160 wide, 200 tall unless stated) ----------
    # label="ATTACK" shows fixed text instead of the parameter's own name (when a tab or heading already says
    # what the control belongs to, e.g. "AMP" + "ATTACK" rather than "AMP ATTACK").
    def _title(self, param, label, x, y, w, when, just="horizontallyCentred verticallyCentred"):
        if label is None:
            return self.name(param, x, y, w, 34, just=just, when=when)
        return self.text(label, x, y, w, 34, 24, self.dim, "SemiBold", just=just, case="Upper Case", when=when)

    def knob_cell(self, param, x, y, kind="knob_uni", w=None, when=None, label=None):
        """kind: a kit knob (knob_uni, knob_bi, knob_small_*, knob_large_*) or one added with add_strip().
        The cell is 160 wide, or the knob's width + 40 for a bigger knob; it is knob height + 86 tall."""
        f, (kw, kh), _ = self._strip(kind)
        w = w or max(160, kw + 40)
        return (self._title(param, label, x, y, w, when) + self.knob(param, x + (w - kw) / 2, y + 40, kind, when) +
                self.value(param, x, y + 46 + kh, w, 32, when=when))

    def small_knob_cell(self, param, x, y, bipolar=False, w=120, when=None, label=None):
        return self.knob_cell(param, x, y, "knob_small_bi" if bipolar else "knob_small_uni", w, when, label)

    def large_knob_cell(self, param, x, y, bipolar=False, w=None, when=None, label=None):
        """A 140 px kit knob for a front panel (180 x 226). Render it with make_ui_kit.py --only knob_large_uni,..."""
        return self.knob_cell(param, x, y, "knob_large_bi" if bipolar else "knob_large_uni", w, when, label)

    def fader_cell(self, param, x, y, vertical=True, bipolar=False, w=None, when=None, label=None):
        kind = ("fader_v_" if vertical else "fader_h_") + ("bi" if bipolar else "uni")
        f, (fw, fh), _ = self._strip(kind)
        w = w or (max(fw, 90) if vertical else fw)
        return (self._title(param, label, x, y, w, when) + self.fader(param, x + (w - fw) / 2, y + 40, kind, when) +
                self.value(param, x, y + 46 + fh, w, 32, when=when))

    def toggle_cell(self, param, x, y, w=160, when=None, label=None):
        return (self._title(param, label, x, y, w, when) + self.toggle(param, x + (w - 64) / 2, y + 70, when) +
                self.value(param, x, y + 136, w, 32, when=when))

    def combo_cell(self, param, x, y, w=200, when=None, label=None):
        return self._title(param, label, x, y, w, when) + self.combo(param, x, y + 64, w, 44, when)

    def segmented(self, param, x, y, seg_w=None, seg_h=40, labels=None, when=None, title=True, label=None,
                  columns=None, gap=0, on_image=None, off_image=None):
        """A choice/bool parameter as segments: click one to select it. In a row by default (2 to 5 choices);
        columns=1 stacks them in a column and columns=2, 3, ... makes a grid, which takes up to 12 choices
        (a waveform or filter-type picker). gap: pixels between segments. on_image/off_image: your own button
        art (drawn at its own size: make it seg_w x seg_h; the off image should be transparent where the
        choice's name shows through). By default the kit's tab art, made at seg_w x seg_h."""
        ch = labels or self.choices(param)
        n = len(ch)
        cols = n if columns is None else max(1, min(int(columns), n))
        if columns is None and not 2 <= n <= 5:
            raise ValueError("segmented() needs 2 to 5 choices in a row; %r has %d (use columns= for a grid of up "
                             "to 12, or combo())" % (param, n))
        if not 2 <= n <= 12:
            raise ValueError("segmented() needs 2 to 12 choices; %r has %d (use combo())" % (param, n))
        rows = (n + cols - 1) // cols
        seg_w = seg_w or ({2: 122, 3: 80, 4: 66, 5: 56}[n] if columns is None else 122)
        width, height = cols * seg_w + (cols - 1) * gap, rows * seg_h + (rows - 1) * gap
        on_image = on_image or self._art("tab", True, seg_w, seg_h)
        off_image = off_image or self._art("tab", False, seg_w, seg_h)
        self.images.update((on_image, off_image))
        out = self._title(param, label, x, y, width, when, "left verticallyCentred") if title else []
        top = y + (40 if title else 0)
        if not gap:
            out += self.rect(x, top, width, height, "ff2a2a2d", when)
        for i, c in enumerate(ch):
            sx, sy = x + (i % cols) * (seg_w + gap), top + (i // cols) * (seg_h + gap)
            if gap:
                out += self.rect(sx, sy, seg_w, seg_h, "ff2a2a2d", when)
            out += self.text(c, sx, sy, seg_w, seg_h, 22, self.text_colour,
                             just="horizontallyCentred verticallyCentred", when=when)
            data = {"version": 2, "onImage": on_image, "offImage": off_image, "buttonId": i,
                    "numButtonsInGroup": n, "handleName": "Data", "gestureBehaviour": "Instant"}
            out.append(self._entry("segment %s" % c, "GuiButton", data, (sx, sy, seg_w, seg_h),
                                   self._bound(param), when, True))
        return out

    # ---- structure -----------------------------------------------------------------------
    def panel(self, x, y, w, h, title=None, when=None, colour=None):
        """A section: a lighter rectangle, its heading inside the top edge and a hairline rule under it."""
        out = self.rect(x, y, w, h, colour or self.panel_colour, when)
        if title:
            out += self.text(title, x + 20, y + 10, w - 40, 36, 24, self.accent, "SemiBold", when=when)
            out += self.rect(x + 20, y + 52, w - 40, 2, self.rule_colour, when)
        return out

    def tabs(self, selector, labels, x, y, w=160, h=56, when=None, on_image=None, off_image=None,
             vertical=False, gap=0):
        """Tab buttons that switch content: a UI-only selector Local/<n>/<selector> (not saved, not automatable).
        Show content per tab with group(..., when=L.on_tab(selector, i)). on_image/off_image: your own tab art,
        w x h (the off image transparent where the caption shows through); by default the kit's, made at w x h.
        A label of None draws no caption, for tab images that carry their own text or icon. vertical=True stacks
        the tabs down the left of a section."""
        n = len(labels)
        self.locals[selector] = n
        on_image = on_image or self._art("tab", True, w, h)
        off_image = off_image or self._art("tab", False, w, h)
        self.images.update((on_image, off_image))
        out = []
        for i, lab in enumerate(labels):
            tx, ty = (x, y + i * (h + gap)) if vertical else (x + i * (w + gap), y)
            if lab is not None:
                out += self.text(lab, tx, ty, w, h, 24, self.text_colour, "SemiBold",
                                 just="horizontallyCentred verticallyCentred", when=when)
            data = {"version": 2, "onImage": on_image, "offImage": off_image, "buttonId": i,
                    "numButtonsInGroup": n, "handleName": "Local/%d/%s" % (n, selector), "gestureBehaviour": "Instant"}
            out.append(self._entry("tab %s" % (lab if lab is not None else i), "GuiButton", data, (tx, ty, w, h),
                                   None, when))
        return out

    def more_button(self, selector, x, y, when=None, on_image=None, off_image=None, w=48, h=32):
        """A '...' toggle (selector with 2 states): show the compact content with on_tab(selector, 0) and the
        detail content with on_tab(selector, 1), in the same area. on_image/off_image: your own art, w x h
        (by default the kit's, made at w x h)."""
        self.locals[selector] = 2
        on_image = on_image or self._art("more", True, w, h)
        off_image = off_image or self._art("more", False, w, h)
        self.images.update((on_image, off_image))
        data = {"version": 2, "onImage": on_image, "offImage": off_image, "buttonId": 1,
                "numButtonsInGroup": 1, "handleName": "Local/2/%s" % selector, "gestureBehaviour": "Instant"}
        return [self._entry("more " + selector, "GuiButton", data, (x, y, w, h), None, when)]

    def group(self, children, x, y, w, h, when=None, name=None, colour="0"):
        """Wrap pieces (positioned relative to the group) into one component placed at x, y; `when` hides the whole
        group (a tab's or detail panel's content). A non-transparent `colour` covers whatever is underneath."""
        self._n += 1
        cname = name or "group%d" % self._n
        self.defs[cname] = self._definition(list(children), colour)
        return [self._entry(cname, cname, {"version": 1, "handleName": "Data"}, (x, y, w, h), None, when)]

    def define(self, name, children, colour="0"):
        """A reusable section. Inside it, bind widgets to named handles with '@Name' instead of a parameter:
        L.define("adsr", L.fader_cell("@A", 0, 0) + ...); then place it with use()."""
        self.defs[name] = self._definition(list(children), colour)
        return name

    def use(self, name, x, y, w, h, handles, when=None):
        """Place a reusable section, mapping its named handles to parameters: handles={"A": "Amp Attack", ...}."""
        remap = {k: self.handle(v) for k, v in handles.items()}
        return [self._entry(name, name, {"version": 1, "handleName": next(iter(remap))}, (x, y, w, h), remap, when)]

    # ---- MPE settings (plugins that call enableMpe()) ---------------------------------------------
    # The touch UI gets the MPE settings as a sub-page (tools/gen_ui.py). A desktop layout shows the same settings,
    # with the same names, grouping and arrangement, in a pop-up: mpe_button() somewhere in the window opens it, mpe_popup() (the
    # last thing in the root list, so it is drawn over everything) is the pop-up. Images: toggle_on/off from the kit
    # and the MPE pieces: python tools/make_ui_kit.py --out <project>/assets --only mpe,toggle_on,toggle_off
    MPE = {"lock": "MPE Parameter Lock", "on": "MPE On", "zone": "MPE Zone", "channels": "MPE Channels",
           "bend": "MPE Bend Range", "perfLock": "MPE Perf Param Lock", "arpBend": "MPE Arp Bend to Oct"}
    MPE_ROWS = (("Press", "MPE Press", True), ("Slide", "MPE Slide", True), ("Arp Press", "MPE Arp Press", False),
                ("Arp Slide", "MPE Arp Slide", False))

    def _mpe_check(self):
        missing = [n for k, n in self.MPE.items() if k != "arpBend" and n not in self.by_name]
        if missing:
            raise KeyError("the plugin has no MPE parameters (%s): call enableMpe() in its constructor and rebuild"
                           % ", ".join(missing))

    def _button(self, name, param_or_handle, x, y, w, h, on_image, off_image, button_id=1, n=1, when=None):
        """A GuiButton bound to a parameter (by name) or to a handle string ("Local/2/mpe")."""
        self.images.update(i for i in (on_image, off_image) if i)
        data = {"version": 2, "onImage": on_image, "offImage": off_image, "buttonId": button_id,
                "numButtonsInGroup": n, "handleName": "Data", "gestureBehaviour": "Instant"}
        if isinstance(param_or_handle, str) and param_or_handle.startswith("Local/"):
            data["handleName"] = param_or_handle
            return [self._entry(name, "GuiButton", data, (x, y, w, h), None, when)]
        return [self._entry(name, "GuiButton", data, (x, y, w, h), self._bound(param_or_handle), when, True)]

    def _hit(self, name, param_or_handle, x, y, w, h, button_id=1, n=1, when=None):
        """An invisible button, placed AFTER a button's picture and caption. Every entry takes the clicks inside its
        rectangle and a later entry is on top, so a caption (a Label) or lamp drawn over a button makes that part of
        it dead; this one, over both, takes the clicks for the whole button. Its images are the kit's transparent
        hit_area.png (a button with no images at all draws a default box with its name on the MPC's touch screen)."""
        return self._button(name + " (click)", param_or_handle, x, y, w, h, "hit_area.png", "hit_area.png",
                            button_id, n, when)

    def _lamp(self, param, x, y, size=16, when=None):
        """The kit's two-frame lamp (mpe_led.png), lit while a switch is on."""
        self.images.add("mpe_led.png")
        data = {"version": 2, "imageType": "FilmStrip", "colour": "0", "image": "mpe_led.png", "numFrames": 2,
                "handleName": "Data"}
        return [self._entry("lamp", "Image", data, (x, y, size, size), self._bound(param), when)]

    def mpe_button(self, x, y, selector="mpe", w=120, h=40, when=None):
        """An "MPE" button that opens mpe_popup(); its lamp shows whether MPE is on. Place it in the window's
        header. Sets the selector Local/2/<selector> to 1 (the pop-up's close button sets it back to 0)."""
        self._mpe_check()
        self.locals[selector] = 2
        out = self.image(self._art("button", False, w, h), x, y, w, h, when=when)
        out += self._lamp(self.MPE["on"], x + 14, y + (h - 16) / 2.0, when=when)
        out += self.text("MPE", x + 40, y, w - 48, h, 24, self.text_colour, "Bold", when=when)
        out += self._hit("MPE", "Local/2/%s" % selector, x, y, w, h, 1, 2, when)
        return out

    MPE_DIM = "b2161516"        # the cover over switched-off settings (the kit's mpe_dim colour)

    def _dimmer(self, name, param, x, y, w, h):
        """A translucent cover shown while a switch is off; a click on it turns the switch on."""
        off = self.when(param, 0)
        return self.rect(x, y, w, h, self.MPE_DIM, off) + self._hit(name, param, x, y, w, h, 1, 1, off)

    def mpe_popup(self, window_w, window_h, selector="mpe", width=880):
        """The MPE settings as a pop-up over the whole window: MIDI Settings (MPE on/off and Param Lock, which keeps
        both; Lower / Upper Zone, Channels, Bend Range +/-); MPE Performance (Param Lock; Press and Slide, each with
        Dest. and Depth when the plugin has destinations to choose from; Arp Press, Arp Slide and Arp Bend to Octave
        for plugins with an arpeggiator). Everything under the MIDI Settings heading is dimmed while MPE is off, and
        a block's Dest. / Depth while its switch is off. Shown while Local/2/<selector> is 1 (mpe_button() sets it):
        put it LAST in the root list so it is drawn on top. The full-window backdrop dims the window and takes its
        clicks; the X closes the pop-up. window_w, window_h: the window's design size (as given to save())."""
        self._mpe_check()
        if selector not in self.locals:
            raise KeyError("call mpe_button(..., selector=%r) before mpe_popup()" % selector)
        P, W = self.MPE, width
        box = "ff303034"
        m = 28
        sub = []
        # Title and close
        sub += self.text("MPE", m, 8, 300, 56, 36, self.text_colour, "Bold")
        sub += self._button("close", "Local/2/%s" % selector, W - m - 48, 12, 48, 48, "mpe_close.png",
                            "mpe_close.png", 0, 2)
        sub += self.rect(m, 76, W - 2 * m, 2, self.rule_colour)
        # MIDI Settings: MPE On and the Param Lock (which keeps MPE On too) in the heading row; the zone as a boxed
        # pair of buttons on the left, Channels and Bend Range on the right
        sub += self.text("MIDI Settings", m, 88, 300, 54, 28, self.text_colour, "SemiBold")
        lock_x = W - m - 205
        sub += self.text("MPE On", lock_x - 24 - 64 - 12 - 140, 88, 140, 54, 24, self.text_colour, "SemiBold",
                         just="right verticallyCentred")
        sub += self.toggle(P["on"], lock_x - 24 - 64, 99)
        sub += self._lock(P["lock"], lock_x, 88)
        body_top = 146
        zone = self.choices(P["zone"])
        sub += self.rect(m, 150, 372, 124, box)
        labels = ("Lower Zone", "Upper Zone")[:len(zone)]
        for i in range(len(labels)):
            sub += self._button("zone %d" % i, P["zone"], m + 8, 157 + i * 56, 356, 54, "mpe_zone_on.png",
                                "mpe_zone_off.png", i, len(zone))
        for i, label in enumerate(labels):
            sub += self.text(label, m + 8, 157 + i * 56, 356, 54, 24, self.text_colour, "SemiBold",
                             just="horizontallyCentred verticallyCentred")
        for i in range(len(labels)):
            sub += self._hit("zone %d" % i, P["zone"], m + 8, 157 + i * 56, 356, 54, i, len(zone))
        rx = m + 372 + 24
        for i, (label, key) in enumerate((("Channels", "channels"), ("Bend Range +/-", "bend"))):
            ry = 150 + i * 66
            sub += self.rect(rx, ry, W - m - rx, 58, box)
            sub += self.text(label, rx + 20, ry, 220, 58, 24, self.text_colour)
            sub += self.combo(P[key], rx + 220, ry + 7, W - m - rx - 236, 44, colour=self.accent, style="simple",
                              just="right verticallyCentred")
        sub += self.rect(m, 290, W - 2 * m, 2, self.rule_colour)
        # MPE Performance: a block per expression, two across
        sub += self.text("MPE Performance", m, 302, 500, 54, 30, self.text_colour, "Bold")
        sub += self._lock(P["perfLock"], W - m - 205, 302)
        rows = []
        for title, pre, bipolar in self.MPE_ROWS:
            if pre + " On" in self.by_name:
                dest, depth = pre + " Dest", pre + " Depth"
                rows.append((title, pre + " On", dest if dest in self.by_name else None,
                             depth if depth in self.by_name else None, bipolar))
        bw = (W - 2 * m - 24) / 2.0
        has_fields = any(r[2] or r[3] for r in rows)
        bh = 164 if has_fields else 48
        y = 370
        for i, (title, on, dest, depth, bipolar) in enumerate(rows):
            bx, by = m + (i % 2) * (bw + 24), y + (i // 2) * (bh + 16)
            sub += self.toggle(on, bx, by + 8)
            sub += self.text(title, bx + 80, by, bw - 80, 48, 26, self.text_colour, "SemiBold")
            fy = bottom = by + 52
            if dest:
                sub += self.rect(bx, fy, bw, 52, box)
                sub += self.text("Dest.", bx + 16, fy, 100, 52, 24, self.dim)
                sub += self.combo(dest, bx + 110, fy + 4, bw - 120, 44, colour=self.accent, style="simple",
                                  just="right verticallyCentred")
                fy, bottom = fy + 60, fy + 52
            if depth:
                kind = "mpe_depth_bi" if bipolar else "mpe_depth_uni"
                self.kit.setdefault(kind, (kind + ".png", (180, 28), 127))
                sub += self.rect(bx, fy, bw, 52, box)
                sub += self.text("Depth", bx + 16, fy, 100, 52, 24, self.dim)
                sub += self.fader(depth, bx + 110, fy + 12, kind)
                sub += self.value(depth, bx + 296, fy, bw - 306, 52, just="right verticallyCentred")
                bottom = fy + 52
            if dest or depth:
                sub += self._dimmer(title + " off", on, bx, by + 52, bw, bottom - by - 52)
        y += ((len(rows) + 1) // 2) * (bh + 16)
        if P["arpBend"] in self.by_name:
            labels = ("Off", "1 Oct Max", "2 Oct Max")
            sw, sh = 168, 52                     # the kit's mpe_octd_on/off, drawn at their own size
            x0 = W - m - 3 * sw - 2 * 4
            sub += self.text("Arp Bend to Octave", m, y, x0 - m - 8, 56, 26, self.text_colour)
            for i in range(3):
                sub += self._button("bend %d" % i, P["arpBend"], x0 + i * (sw + 4), y + 2, sw, sh, "mpe_octd_on.png",
                                    "mpe_octd_off.png", i, 3)
            for i, label in enumerate(labels):
                sub += self.text(label, x0 + i * (sw + 4), y + 2, sw, sh, 24, self.text_colour, "SemiBold",
                                 just="horizontallyCentred verticallyCentred")
            for i in range(3):
                sub += self._hit("bend %d" % i, P["arpBend"], x0 + i * (sw + 4), y + 2, sw, sh, i, 3)
            y += 68
        H = y + 8
        sub += self._dimmer("MPE off", P["on"], 4, body_top, W - 8, H - body_top - 4)
        if H > window_h - 16 or W > window_w - 16:
            raise ValueError("the MPE pop-up (%d x %d design px) does not fit the %d x %d window: make the window larger"
                             % (W, H, window_w, window_h))
        panel = self.group(sub, (window_w - W) / 2.0, (window_h - H) / 2.0, W, H, name="mpePanel", colour=self.panel_colour)
        return self.group(panel, 0, 0, window_w, window_h, when=self.on_tab(selector, 1), name="mpePopup",
                          colour="b4000000")

    def _lock(self, param, x, y):
        """A "Param Lock" switch (padlock; lit while presets keep these settings): the picture, its caption, and
        an invisible button over both, so a click anywhere on it switches it."""
        return (self._button("Param Lock", param, x, y, 205, 54, "mpe_lock_on.png", "mpe_lock_off.png") +
                self.text("Param Lock", x + 20, y, 130, 54, 24, self.text_colour, "SemiBold") +
                self._hit("Param Lock", param, x, y, 205, 54))

    # ---- output --------------------------------------------------------------------------
    def save(self, path, title, children, width, height, scale=0.5, root_name=None, background_image=None):
        """Write the layout: one tab (no pages on the desktop: navigate with tabs() and groups instead).
        background_image: a picture behind everything, drawn at width x height design pixels (make it that size:
        it is not scaled), e.g. a panel with the plugin's artwork; the background colour shows where it is
        transparent."""
        root = root_name or title
        if background_image:
            children = self.image(background_image, 0, 0, width, height) + list(children)
        self.defs[root] = self._definition(list(children), self.background)
        reps = []
        for idx in sorted(self.used):
            ch = self.params[idx].get("choices") or getattr(self, "stepped", {}).get(idx) or []   # layouts made before "stepped" existed
            if ch:
                reps.append({"key": "Parameter %d" % idx, "value": ch})
        page = {"pageData": {
            "version": 1,
            "componentDefinitions": {"version": 2, "importFiles": [],
                                     "localComponentDefinitions": [{"key": k, "value": v} for k, v in self.defs.items()]},
            "replacementStrings": reps,
            "info": {"version": 1, "type": "CompleteDescription"},
            "tabs": [{"version": 3, "tabName": title, "fnKeyIndex": 0, "fnKeySubIndex": 0, "qlinkBoundsData": [],
                      "componentName": root, "initialSize": "0 0 %d %d" % (width, height), "scale": scale}]}}
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(page, f, indent=1)
            f.write("\n")
        with open(path, encoding="utf-8") as f:
            text = f.read()
        self._render_sized(os.path.dirname(os.path.abspath(path)),
                           {n for n in getattr(self, "sized", {}) if '"%s"' % n in text})
        shown = len(self.used)
        print("wrote %s: %d x %d design px (%d x %d on screen), %d parameters, %d selector%s, needs images: %s"
              % (path, width, height, width * scale, height * scale, shown, len(self.locals),
                 "" if len(self.locals) == 1 else "s", ", ".join(sorted(self.images))))
        return path
