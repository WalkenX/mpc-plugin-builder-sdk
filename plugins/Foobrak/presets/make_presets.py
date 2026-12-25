#!/usr/bin/env python3
"""Makes presets.json (the 350 factory sounds) from two text files that are easy to read and change:

    patches.txt     the building blocks: one timbre each (a string section, an electric piano, a sub bass ...)
    sounds.txt      the sounds, by style: which blocks they use and what they change in them
    originals.json  the 8 sounds of versions 0.1 to 0.3, as they were
    levels.json     the master volume of each sound, measured by check_sounds.py so they are all about as loud

    python3 make_presets.py          then: python3 ../../../tools/build.py ..

Short names in both text files:
    w waves (S saw, Q square, T triangle, I sine), s semitones, f fine, l levels: one value per oscillator
    A amp envelope, F filter envelope: attack/decay/sustain/release; at and rl set the amp attack and release alone
    L1, L2: shape/rate/pitch/cutoff and shape/rate/pulse width/pan      R reverb: mix/decay/tone/spring
    c cutoff, r reso, ft filter type, e envelope amount, k key tracking, vf velocity to filter, d drive, n noise
    dt detune, wd width, dr drift, pw pulse width, o octave, v level, gl glide
    M (block) and m (sound) matrix routes: Source>Dest:amount;...
    after "|": mode, split, gl, rv/rd/rt/rs reverb mix/decay/tone/spring, @Pattern,rate,mode,octaves,gate,swing,timbre
"""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
WAVES = {"S": "Saw", "Q": "Square", "T": "Tri", "I": "Sine"}
ONE = {"c": "cutoff", "r": "reso", "ft": "ftype", "e": "envamt", "k": "keytrk", "vf": "velfilt", "d": "drive", "n": "noise",
       "dt": "detune", "wd": "width", "dr": "drift", "pw": "pw", "o": "octave", "v": "level", "at": "aatk", "rl": "arel"}
MANY = {"A": ["aatk", "adec", "asus", "arel"], "F": ["fatk", "fdec", "fsus", "frel"],
        "L1": ["lfo1sh", "lfo1rt", "lfo1pit", "lfo1cut"], "L2": ["lfo2sh", "lfo2rt", "lfo2pwm", "lfo2pan"],
        "s": ["semi1", "semi2", "semi3", "semi4"], "f": ["fine1", "fine2", "fine3", "fine4"], "l": ["level1", "level2", "level3", "level4"]}
REVERB = {"rv": "rev_mix", "rd": "rev_decay", "rt": "rev_tone", "rs": "rev_spring"}
LIMITS = {"cutoff": (20, 18000), "aatk": (1, 10000), "adec": (1, 10000), "arel": (1, 10000), "fatk": (1, 10000), "fdec": (1, 10000),
          "frel": (1, 10000), "lfo1rt": (0.02, 30), "lfo2rt": (0.02, 30)}
NEW = {"fsus": 50, "level": 85, "detune": 9, "noise": 0, "drive": 0, "octave": 0, "pw": 50}


def number(text):
    try:
        v = float(text)
        return int(v) if v == int(v) else v
    except ValueError:
        return text


def clamp(key, v):
    lo, hi = LIMITS.get(key, (-100, 100))
    return round(min(max(v, lo), hi), 3) if not isinstance(v, str) else v


def apply(timbre, extra, setting):
    """One setting ("c*0.6", "o+1", "A=1/2/3/4") on a timbre; what belongs to the whole sound goes in extra."""
    key, op, text = re.fullmatch(r"([A-Za-z]+\d?)([=*+-])(.+)", setting).groups()
    if op == "=":
        if key == "w":
            for i, c in enumerate(text): timbre["wave%d" % (i + 1)] = WAVES[c]
        elif key in MANY:
            values = [number(t) for t in text.split("/")]
            assert len(values) == 4, setting
            timbre.update(zip(MANY[key], values))
        elif key in ONE: timbre[ONE[key]] = number(text)
        elif key == "R": extra.update(zip(REVERB.values(), map(number, text.split("/"))))
        elif key == "gl": extra["glide"] = number(text)
        elif key in "Mm": extra["routes"] = ([] if key == "M" else extra.get("routes", [])) + text.replace("_", " ").split(";")
        else: raise ValueError(setting)
        return
    if key in "AF":        # times only; the sustain is a level
        keys = [k for k in MANY[key] if not k.endswith("sus")]
    else:
        keys = [ONE[key]]
    for k in keys:
        v = timbre.get(k, 0)
        timbre[k] = clamp(k, v * float(text) if op == "*" else v + (1 if op == "+" else -1) * number(text))


def read_patches():
    out = {}
    for line in open(os.path.join(HERE, "patches.txt")):
        if line.startswith("#") or ":" not in line: continue
        name, rest = line.split(":", 1)
        timbre, extra = dict(NEW), {}
        for s in rest.split(): apply(timbre, extra, s)
        out[name] = (timbre, extra)
    return out


def read_sounds():
    """[{style, type, name, values}] in order."""
    patches = read_patches()
    originals = json.load(open(os.path.join(HERE, "originals.json")))
    sounds, style, tone = [], None, ""
    for line in open(os.path.join(HERE, "sounds.txt")):
        line = line.split("#")[0].strip()
        if not line: continue
        if line[0] == "[":
            style, tone = re.fullmatch(r"\[(.+)\]\s*(\S*)", line).groups(); continue
        kind, name, recipe = re.fullmatch(r"([A-Z]) ([^:]+): (.+)", line).groups()
        try:
            if recipe[0] == "=":
                values = dict(originals[recipe[1:]])
            else:
                values = build(recipe, patches, kind, tone if kind not in "BD" else "")
        except Exception as e:
            raise SystemExit("%s: %s" % (line, e))
        sounds.append({"style": style, "type": kind, "name": name, "values": values})
    return sounds


def build(recipe, patches, kind, tone):
    layers, _, whole = recipe.partition("|")
    layers = [l.split() for l in layers.split("+ ")]
    values = {"bend": 2, "mode": {"D": "Split"}.get(kind, "Layer" if len(layers) == 2 else "T1")}
    routes = []
    for i, words in enumerate(layers):
        timbre, extra = (dict(d) for d in patches[words[0]])
        extra["routes"] = list(extra.get("routes", []))
        for s in words[1:] + tone.split(): apply(timbre, extra, s)
        values.update({"t%d_%s" % (i + 1, k): v for k, v in timbre.items()})
        routes += [(r, "T%d" % (i + 1)) for r in extra.pop("routes")]
        if i == 0: values.update(extra)
        elif kind == "D": values.update({k: v for k, v in extra.items() if k != "glide"})      # a split takes the upper sound's reverb
    # Use the full range of the levels, so that short sounds have enough volume left. Every level is squared in the synth.
    n = len(layers)
    up = 100 / max(v for k, v in values.items() if re.match(r"t\d_level\d", k))
    for k, v in values.items():
        if re.match(r"t\d_(level\d|noise)$", k): values[k] = round(min(100, v * up), 1)
    up = 100 / max(values["t%d_level" % (i + 1)] for i in range(n))
    for i in range(n): values["t%d_level" % (i + 1)] = round(values["t%d_level" % (i + 1)] * up, 1)
    if kind == "D": values["rev_send1"] = 25          # and keeps the bass nearly dry
    routes.append(("Mod Wheel>Cutoff:45", "Both"))
    assert len(routes) <= 8
    for i, (r, t) in enumerate(routes):
        src, dst, amt = re.fullmatch(r"(.+)>(.+):(.+)", r).groups()
        values.update({"mx%d_src" % (i + 1): src, "mx%d_dst" % (i + 1): dst, "mx%d_amt" % (i + 1): number(amt), "mx%d_tmb" % (i + 1): t})
    for word in whole.split():
        if word[0] == "@":
            p = word[1:].split(",")
            values.update({"arp_on": True, "arp_pattern": p[0], "arp_rate": p[1], "arp_mode": p[2], "arp_oct": int(p[3]),
                           "arp_gate": int(p[4]), "arp_swing": int(p[5]), "arp_timbre": p[6] if len(p) > 6 else "Both"})
        else:
            key, v = word.split("=")
            values[{"gl": "glide", **REVERB}.get(key, key)] = number(v)
    return values


KINDS = {"N": "Nappe", "S": "Cordes", "V": "Voix, cuivres et bois", "K": "Clavier", "O": "Orgue", "C": "Cloche ou pluck", "B": "Basse",
         "L": "Lead", "A": "Arpège", "D": "Split : basse à gauche, accords à droite", "E": "Effet"}


def write_list(sounds):
    """SONS.md: the list for the player."""
    with open(os.path.join(HERE, "../SONS.md"), "w") as f:
        f.write("# Foobrak : les %d sons d'usine\n" % len(sounds))
        for style in dict.fromkeys(s["style"] for s in sounds):
            here = [(i, s) for i, s in enumerate(sounds) if s["style"] == style]
            f.write("\n## %s (%d)\n\n| N° | Son | Type |\n|---|---|---|\n" % (style, len(here)))
            for i, s in here: f.write("| %03d | %s | %s |\n" % (i, s["name"], KINDS[s["type"]]))


def main():
    path = os.path.join(HERE, "levels.json")
    levels = json.load(open(path)) if os.path.exists(path) else {}
    sounds = read_sounds()
    names = [s["name"] for s in sounds]
    assert len(set(names)) == len(names), "two sounds have the same name"
    presets = []
    for s in sounds:
        p = {"folder": s["style"], "name": s["name"], "values": dict(s["values"])}
        if s["name"] in levels: p["values"]["volume"] = levels[s["name"]]
        presets.append(p)
    presets[0]["number"] = 0
    json.dump({"presets": presets}, open(os.path.join(HERE, "presets.json"), "w"), indent=1)
    write_list(sounds)
    print("%d sounds in %d styles" % (len(presets), len({s["style"] for s in sounds})))


if __name__ == "__main__":
    main()
