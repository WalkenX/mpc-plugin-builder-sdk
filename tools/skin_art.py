#!/usr/bin/env python3
"""skin_art.py - draw artwork for plugin skins: page backgrounds aligned to the ui.json grid, panels, glowing line
art, desktop backgrounds and film strips (pictures that follow a parameter or animate).

A plugin's own script (examples/Modal/art.py is a complete one) imports this module, draws its pictures and saves
them into the project's assets/ folder, which tools/build.py copies into Plugin Skins/. Needs Pillow
(pip install Pillow); the build itself does not, because the PNGs are committed with the project.

    import sys; sys.path.insert(0, "tools")
    import skin_art as A
    c = A.Canvas(A.PAGE_W, A.PAGE_H)                       # drawn at 2x, saved at 1x (smooth edges)
    c.gradient("ff10141f", "ff07090f")
    c.panel(A.column_rect(0), radius=14, fill="ff151b2a", outline="40e9b44c")
    c.heading("RESONATOR", A.SLOT_X[0], 10, colour="ffe9b44c")
    c.save("examples/Modal/assets/page_object.png")

Coordinates are pixels of the finished image (a touch page is 1280 x 628). Colours are "AARRGGBB" strings like the
skins use, or (r, g, b[, a]) tuples.

Layout facts it knows (from tools/gen_ui.py): the 4 x 4 slots, each 278 x 107, at SLOT_X / SLOT_Y; a Q-Link group
is a column (or a row) of four slots, and the MPC draws its focus rectangle QLINK_PAD outside the slots, so a panel
drawn with column_rect() / row_rect() sits exactly under that rectangle. In a slot, a knob widget is a 90 px knob
at the left with the name and value to its right; a fader is a name / value line over a 248 px fader; a switch is
a caption over its segment buttons.
"""

import math
import os
import random

try:
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
except ImportError:  # pragma: no cover
    raise SystemExit("skin_art.py needs Pillow: pip install Pillow")

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")

PAGE_W, PAGE_H = 1280, 628                 # the touch screen's page area
SLOT_X = [23, 343, 663, 983]
SLOT_Y = [45, 196, 346, 497]
SLOT_W, SLOT_H = 278, 107
QLINK_PAD = 10
SS = 2                                     # supersampling factor


def rgba(c):
    """'AARRGGBB' or a tuple -> (r, g, b, a)."""
    if isinstance(c, str):
        c = c.strip().lstrip("#")
        if len(c) == 6:
            c = "ff" + c
        v = int(c, 16)
        return ((v >> 16) & 255, (v >> 8) & 255, v & 255, (v >> 24) & 255)
    if len(c) == 3:
        return (c[0], c[1], c[2], 255)
    return tuple(c)


def mix(a, b, t):
    a, b = rgba(a), rgba(b)
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(4))


def with_alpha(c, alpha):
    r, g, b, _ = rgba(c)
    return (r, g, b, int(alpha))


def font(size, weight="Regular"):
    """Titillium Web (the MPC's skin font, bundled under the SIL Open Font License): Light, Regular, SemiBold,
    Bold, Black."""
    path = os.path.join(FONTS, "TitilliumWeb-%s.ttf" % weight)
    if not os.path.isfile(path):
        path = os.path.join(FONTS, "TitilliumWeb-Regular.ttf")
    return ImageFont.truetype(path, int(round(size)))


def column_rect(col, first=0, last=3, pad=QLINK_PAD):
    """The rectangle under a column Q-Link group (slots first..last of column col): x, y, w, h."""
    x = SLOT_X[col] - pad
    y = SLOT_Y[first] - pad
    return (x, y, SLOT_W + 2 * pad, SLOT_Y[last] + SLOT_H + pad - y)


def row_rect(row, first=0, last=3, pad=QLINK_PAD):
    """The rectangle under a row Q-Link group."""
    x = SLOT_X[first] - pad
    y = SLOT_Y[row] - pad
    return (x, y, SLOT_X[last] + SLOT_W + pad - x, SLOT_H + 2 * pad)


def span_rect(col0, col1, row0=0, row1=3, pad=QLINK_PAD):
    """A rectangle over several columns and rows of slots (for a picture or display in unused slots)."""
    x = SLOT_X[col0] - pad
    y = SLOT_Y[row0] - pad
    return (x, y, SLOT_X[col1] + SLOT_W + pad - x, SLOT_Y[row1] + SLOT_H + pad - y)


class Canvas:
    """An RGBA picture drawn at SS x its size and reduced when saved, so lines and curves are smooth."""

    def __init__(self, w, h, background=(0, 0, 0, 0)):
        self.w, self.h = int(w), int(h)
        self.img = Image.new("RGBA", (self.w * SS, self.h * SS), rgba(background))

    # ---- helpers ------------------------------------------------------------------------------------------------
    @staticmethod
    def _s(v):
        return int(round(v * SS))

    def _box(self, rect):
        x, y, w, h = rect
        return [self._s(x), self._s(y), self._s(x + w) - 1, self._s(y + h) - 1]

    def layer(self):
        return Image.new("RGBA", self.img.size, (0, 0, 0, 0))

    def composite(self, layer, blur=0.0, opacity=1.0):
        if blur > 0:
            layer = layer.filter(ImageFilter.GaussianBlur(blur * SS))
        if opacity < 1.0:
            a = layer.getchannel("A").point(lambda v: int(v * opacity))
            layer.putalpha(a)
        self.img = Image.alpha_composite(self.img, layer)

    # ---- fills --------------------------------------------------------------------------------------------------
    def gradient(self, top, bottom, rect=None, horizontal=False):
        x, y, w, h = rect or (0, 0, self.w, self.h)
        steps = self._s(w if horizontal else h)
        lay = self.layer()
        d = ImageDraw.Draw(lay)
        for i in range(max(1, steps)):
            c = mix(top, bottom, i / max(1, steps - 1))
            if horizontal:
                d.line([(self._s(x) + i, self._s(y)), (self._s(x) + i, self._s(y + h) - 1)], fill=c)
            else:
                d.line([(self._s(x), self._s(y) + i), (self._s(x + w) - 1, self._s(y) + i)], fill=c)
        self.composite(lay)

    def glow(self, cx, cy, radius, colour, strength=1.0):
        """A soft radial light (for a vignette pass a dark colour)."""
        lay = self.layer()
        d = ImageDraw.Draw(lay)
        r, g, b, a = rgba(colour)
        n = 40
        for i in range(n, 0, -1):
            t = i / n
            alpha = int(a * strength * (1 - t) ** 2 / 6)
            rr = radius * t
            d.ellipse([self._s(cx - rr), self._s(cy - rr), self._s(cx + rr), self._s(cy + rr)], fill=(r, g, b, alpha))
        self.composite(lay, blur=radius * 0.08)

    def vignette(self, strength=0.55):
        lay = Image.new("L", self.img.size, 0)
        d = ImageDraw.Draw(lay)
        W, H = self.img.size
        n = 30
        for i in range(n):
            t = i / n
            d.rectangle([int(W * t * 0.18), int(H * t * 0.18), W - int(W * t * 0.18), H - int(H * t * 0.18)], fill=int(255 * t))
        lay = lay.filter(ImageFilter.GaussianBlur(W * 0.04))
        black = Image.new("RGBA", self.img.size, (0, 0, 0, 255))
        mask = lay.point(lambda v: int((255 - v) * strength))
        black.putalpha(mask)
        self.img = Image.alpha_composite(self.img, black)

    def grain(self, amount=6, seed=1):
        """Fine noise so large dark areas do not band."""
        rnd = random.Random(seed)
        W, H = self.img.size
        noise = Image.new("L", (W // 2, H // 2))
        noise.putdata([128 + int(rnd.gauss(0, amount)) for _ in range((W // 2) * (H // 2))])
        noise = noise.resize((W, H), Image.BILINEAR)
        lay = Image.new("RGBA", self.img.size, (255, 255, 255, 0))
        lay.putalpha(noise.point(lambda v: max(0, v - 128) * 2))
        dark = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
        dark.putalpha(noise.point(lambda v: max(0, 128 - v) * 2))
        self.img = Image.alpha_composite(Image.alpha_composite(self.img, lay), dark)

    # ---- shapes -------------------------------------------------------------------------------------------------
    def panel(self, rect, radius=12, fill="ff1a1a1d", outline=None, width=1.0, shadow=0.0, top_light=None):
        """A rounded panel; shadow > 0 draws a soft drop shadow, top_light a faint highlight along the top edge."""
        if shadow > 0:
            lay = self.layer()
            x, y, w, h = rect
            ImageDraw.Draw(lay).rounded_rectangle(self._box((x, y + shadow * 0.6, w, h)), self._s(radius), fill=(0, 0, 0, 150))
            self.composite(lay, blur=shadow)
        lay = self.layer()
        d = ImageDraw.Draw(lay)
        d.rounded_rectangle(self._box(rect), self._s(radius), fill=rgba(fill),
                            outline=rgba(outline) if outline else None, width=max(1, self._s(width)) if outline else 0)
        self.composite(lay)
        if top_light:
            x, y, w, h = rect
            lay = self.layer()
            ImageDraw.Draw(lay).line([(self._s(x + radius), self._s(y) + 1), (self._s(x + w - radius), self._s(y) + 1)],
                                     fill=rgba(top_light), width=max(1, SS))
            self.composite(lay)

    def rect(self, rect, fill):
        lay = self.layer()
        ImageDraw.Draw(lay).rectangle(self._box(rect), fill=rgba(fill))
        self.composite(lay)

    def line(self, points, colour, width=1.0, glow=0.0, glow_colour=None):
        """A polyline; glow > 0 adds a blurred halo of that radius (glowing line art)."""
        pts = [(self._s(x), self._s(y)) for x, y in points]
        if glow > 0:
            lay = self.layer()
            ImageDraw.Draw(lay).line(pts, fill=rgba(glow_colour or colour), width=max(1, self._s(width * 3)), joint="curve")
            self.composite(lay, blur=glow)
        lay = self.layer()
        ImageDraw.Draw(lay).line(pts, fill=rgba(colour), width=max(1, self._s(width)), joint="curve")
        self.composite(lay)

    def ellipse(self, rect, outline=None, fill=None, width=1.0, glow=0.0):
        if glow > 0 and outline:
            lay = self.layer()
            ImageDraw.Draw(lay).ellipse(self._box(rect), outline=rgba(outline), width=max(1, self._s(width * 3)))
            self.composite(lay, blur=glow)
        lay = self.layer()
        ImageDraw.Draw(lay).ellipse(self._box(rect), outline=rgba(outline) if outline else None,
                                    fill=rgba(fill) if fill else None, width=max(1, self._s(width)))
        self.composite(lay)

    def polygon(self, points, fill=None, outline=None, width=1.0, glow=0.0):
        pts = [(self._s(x), self._s(y)) for x, y in points]
        if glow > 0:
            lay = self.layer()
            ImageDraw.Draw(lay).polygon(pts, outline=rgba(outline or fill), width=max(1, self._s(width * 3)))
            self.composite(lay, blur=glow)
        lay = self.layer()
        ImageDraw.Draw(lay).polygon(pts, fill=rgba(fill) if fill else None, outline=rgba(outline) if outline else None,
                                    width=max(1, self._s(width)))
        self.composite(lay)

    def dot(self, x, y, r, colour, glow=0.0):
        self.ellipse((x - r, y - r, 2 * r, 2 * r), fill=colour, glow=0)
        if glow > 0:
            lay = self.layer()
            ImageDraw.Draw(lay).ellipse(self._box((x - r * 2, y - r * 2, r * 4, r * 4)), fill=rgba(colour))
            self.composite(lay, blur=glow, opacity=0.6)

    # ---- text ---------------------------------------------------------------------------------------------------
    def text(self, text, x, y, size=24, colour="ffffffff", weight="Regular", anchor="la", spacing=0.0, glow=0.0):
        """anchor: Pillow anchors ('la' left-top, 'ma' centre-top, 'mm' centre, 'ra' right-top...). spacing adds
        letter spacing in pixels (for small capitals headings)."""
        f = font(size * SS, weight)
        lay = self.layer()
        d = ImageDraw.Draw(lay)
        if spacing:
            widths = [d.textlength(ch, font=f) for ch in text]
            total = sum(widths) + self._s(spacing) * (len(text) - 1)
            sx = self._s(x) - (total / 2 if anchor[0] == "m" else total if anchor[0] == "r" else 0)
            for ch, wd in zip(text, widths):
                d.text((sx, self._s(y)), ch, font=f, fill=rgba(colour), anchor="l" + anchor[1])
                sx += wd + self._s(spacing)
        else:
            d.text((self._s(x), self._s(y)), text, font=f, fill=rgba(colour), anchor=anchor)
        if glow > 0:
            self.composite(lay.copy(), blur=glow, opacity=0.8)
        self.composite(lay)

    def heading(self, text, x, y, colour="ffe9b44c", size=19, rule_to=None, rule_colour=None):
        """Small capitals with letter spacing; rule_to draws a hairline from the end of the text to that x."""
        self.text(text.upper(), x, y, size, colour, "SemiBold", "la", spacing=2.2)
        if rule_to:
            f = font(size * SS, "SemiBold")
            d = ImageDraw.Draw(self.img)
            wtxt = sum(d.textlength(ch, font=f) for ch in text.upper()) / SS + 2.2 * (len(text) - 1)
            self.line([(x + wtxt + 12, y + size * 0.62), (rule_to, y + size * 0.62)], rule_colour or with_alpha(colour, 90), 1.0)

    # ---- output -------------------------------------------------------------------------------------------------
    def image(self):
        return self.img.resize((self.w, self.h), Image.LANCZOS)

    def save(self, path):
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        self.image().save(path, optimize=True)
        return path


def film_strip(frames, path):
    """Stack frames (Canvas or PIL images of one size) vertically, frame 0 at the top, and save: the format of an
    Image film strip in TUI.json / GUI*.json ("imageType": "FilmStrip", "numFrames": len(frames))."""
    imgs = [f.image() if isinstance(f, Canvas) else f for f in frames]
    w, h = imgs[0].size
    strip = Image.new("RGBA", (w, h * len(imgs)), (0, 0, 0, 0))
    for i, im in enumerate(imgs):
        strip.paste(im, (0, i * h))
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    strip.save(path, optimize=True)
    return path


def arc_points(cx, cy, rx, ry, a0, a1, n=64):
    """Points along an elliptical arc, angles in degrees (0 = right, 90 = down)."""
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
