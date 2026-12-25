"""The Foobrak mascot, a northern gannet ("fou de bassan") with sunglasses and headphones, in flat 1970s shapes.

draw(canvas, x, y, scale, sing) draws the bust in profile, looking left. The design box is 278 x 330; sing 0..1 opens
the bill. An original drawing.
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
import skin_art as A  # noqa: E402

# The plugin's palette: 1970s pop on a sober dark brown.
BACK, PANEL, EDGE, UNLIT = "ff1e1916", "ff2a2320", "ff40362f", "ff4c4139"
CREAM, MUTED = "fff5e9d0", "ffb9a88f"
BRICK, ORANGE, MUSTARD, TEAL = "ffc4452d", "ffee8a30", "ffe8b83e", "ff35a79c"
INK = "ff241b17"
STRIPES = (BRICK, ORANGE, MUSTARD, TEAL)


def smooth(points, closed=True, n=14):
    """A Catmull-Rom curve through the points, so that a few of them make a soft outline."""
    pts = list(points)
    p = [pts[-1]] + pts + pts[:2] if closed else [pts[0]] + pts + [pts[-1]]
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1], p[i], p[i + 1], p[i + 2]
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t
                                    + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in (0, 1)))
    if not closed:
        out.append(tuple(pts[-1]))
    return out


def turn(points, about, degrees):
    a = math.radians(degrees)
    return [(about[0] + (x - about[0]) * math.cos(a) - (y - about[1]) * math.sin(a),
             about[1] + (x - about[0]) * math.sin(a) + (y - about[1]) * math.cos(a)) for x, y in points]


def draw(c, x=0, y=0, scale=1.0, sing=0.0):
    def at(points):
        return [(x + px * scale, y + py * scale) for px, py in points]

    def shape(points, fill):
        c.polygon(at(points), fill=fill)

    def stroke(points, colour, width):
        c.line(at(points), colour, width * scale)

    # Neck and chest: white, with the golden buff of the head fading down the neck in flat bands.
    neck = smooth([(116, 170), (124, 215), (108, 262), (78, 330), (40, 420), (300, 420), (272, 330), (246, 262), (232, 205), (226, 150)])
    shape(neck, "fffaf4e6")
    shape(smooth([(116, 150), (122, 196), (122, 232), (160, 252), (205, 244), (236, 226), (230, 190), (226, 140)]), "fff7e2b4")
    shape(smooth([(114, 140), (119, 186), (124, 212), (160, 226), (202, 220), (231, 200), (227, 170), (226, 130)]), "fff2cd83")
    # Head
    shape(smooth([(110, 146), (112, 112), (132, 82), (168, 70), (206, 80), (229, 110), (232, 150), (218, 186), (176, 200), (134, 190), (117, 170)]), "ffeab14c")

    # Bill: a long pale dagger. The lower half opens around the corner of the mouth.
    hinge = (128, 158)
    lower = turn([(136, 152), (118, 172), (92, 176), (22, 164), (92, 160)], hinge, -20 * sing)
    if sing > 0.02:
        shape([hinge] + turn([(60, 163)], hinge, 0) + turn([(56, 166)], hinge, -20 * sing), "ff8e2f22")
    shape(lower, "ffa9b9bb")
    shape([(134, 122), (112, 126), (84, 134), (50, 148), (10, 164), (52, 164), (100, 163), (138, 160)], "ffcfdcdc")
    stroke([(12, 164), (60, 163.5), (104, 162), (136, 158)], INK, 3.2)
    stroke([(118, 128), (92, 138), (58, 152)], "ff7d9194", 2.4)
    shape([(112, 126), (138, 118), (142, 160), (122, 161)], INK)              # the black skin around the bill

    # Headphones: the band seen from the side, going up over the crown, then cushion and cup
    band = smooth([(204, 120), (201, 96), (191, 76), (174, 64), (164, 62)], closed=False)
    stroke(band, INK, 19)
    stroke(band, TEAL, 11)
    c.dot(x + 164 * scale, y + 62 * scale, 9.5 * scale, INK)
    c.dot(x + 164 * scale, y + 62 * scale, 5.5 * scale, TEAL)
    for rx, ry, colour in ((33, 40, INK), (28, 35, TEAL), (17, 23, "ff237a73"), (8, 11, CREAM)):
        c.ellipse((x + (202 - rx) * scale, y + (150 - ry) * scale, 2 * rx * scale, 2 * ry * scale), fill=colour)

    # Sunglasses, big and square, tinted from brick to orange
    stroke([(150, 122), (180, 128)], INK, 9)
    shape(smooth([(110, 108), (134, 104), (160, 108), (164, 126), (156, 146), (136, 152), (117, 146), (109, 128)]), INK)
    shape(smooth([(116, 114), (135, 110), (154, 114), (157, 126), (150, 141), (135, 146), (121, 141), (115, 128)]), BRICK)
    shape(smooth([(117, 130), (136, 127), (156, 127), (150, 141), (135, 146), (121, 141)]), ORANGE)
    stroke([(125, 120), (134, 117)], "fffff3dc", 4)


if __name__ == "__main__":
    c = A.Canvas(900, 340, BACK)
    for i, s in enumerate((0.0, 0.5, 1.0)):
        c.glow(150 + i * 300, 150, 1, BACK)
        for k, col in enumerate(STRIPES):
            r = 128 - k * 18
            c.dot(150 + i * 300 + 15, 150, r, col)
        draw(c, 10 + i * 300, 10, 1.0, s)
    c.save("/tmp/chk/gannet.png")
