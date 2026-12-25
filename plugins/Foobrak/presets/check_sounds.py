#!/usr/bin/env python3
"""Plays every factory sound in the host simulator and measures it. Needs a native build and numpy.

    python3 check_sounds.py            report: too quiet, too loud, clipped, stuck, too heavy, or nearly the same as another
    python3 check_sounds.py --levels   also work out the master volume that makes them equally loud (levels.json)

Then run make_presets.py again. WAV files are left in ../build/sounds/ for listening.
"""
import json, os, re, subprocess, sys, wave
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import make_presets

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "../../.."))
SIM, LIB = os.path.join(ROOT, ".sdk-tools/host_sim"), os.path.join(HERE, "../build/native/foobrak.so")
OUT = os.path.join(HERE, "../build/sounds")
TARGET, PEAK = -20.0, -2.0            # loudest 400 ms in LUFS, and the highest peak allowed in dBFS

CHORD = ",".join("0:%d:100:4" % n for n in (48, 55, 60, 63))
PHRASES = {"B": "0:36:105:0.9,1:36:105:0.4,1.5:43:100:0.4,2:39:105:1.8", "L": "0:60:100:0.45,0.5:63:100:0.45,1:67:105:0.9,2:72:105:1.8",
           "D": "0:36:105:1.9,2:39:105:1.9,0:63:95:1.9,0:67:95:1.9,2:63:95:1.9,2:70:95:1.9",
           "K": "0:48:90:1.4,0:60:100:1.4,0:63:95:1.4,0:67:100:1.4,1.5:44:90:2,1.5:60:95:2,1.5:63:95:2,1.5:72:105:2",
           "C": "0:60:100:0.4,0.5:67:100:0.4,1:72:105:0.4,1.5:75:100:0.4,2:79:105:1.8"}


def screen_names():
    desc = json.loads(subprocess.run([SIM, LIB, "describe"], capture_output=True, text=True).stdout)
    return {p["id"]: p["name"] for p in desc["params"]}


def play(sound, volume, names):
    values = dict(sound["values"], volume=volume)
    path = os.path.join(OUT, re.sub(r"\W+", "_", sound["name"]) + ".wav")
    cmd = [SIM, LIB, "render", "--notes", PHRASES.get(sound["type"], CHORD), "--seconds", "7", "--bpm", "90", "--24bit", "--out", path]
    for k, v in values.items():
        if not k.startswith(("st", "seq_")): cmd += ["--set", "%s=%s" % (names[k], {True: "On", False: "Off"}.get(v, v) if isinstance(v, bool) else v)]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode: raise SystemExit("%s: %s" % (sound["name"], p.stdout + p.stderr))
    w = wave.open(path)
    b = np.frombuffer(w.readframes(w.getnframes()), np.uint8).reshape(-1, 3).astype(np.int32)
    return ((b[:, 0] | b[:, 1] << 8 | b[:, 2] << 16) << 8 >> 8).reshape(-1, 2) / 2.0 ** 23, w.getframerate(), p.stdout


def weighted_power(x, sr):
    """Power spectrum weighting of ITU-R BS.1770 (K), applied by FFT; returns power per sample."""
    f = np.fft.rfftfreq(len(x), 1 / sr) + 1e-9
    s = 1j * f
    shelf = (1.5848 * s * s + 1.2589 * 1681.97 / 0.7072 * s + 1681.97 ** 2) / (s * s + 1681.97 / 0.7072 * s + 1681.97 ** 2)
    high = s * s / (s * s + 38.135 / 0.5003 * s + 38.135 ** 2)
    return (np.fft.irfft(np.fft.rfft(x, axis=0) * (shelf * high)[:, None], len(x), axis=0) ** 2).sum(1)


def measure(sound, volume, names):
    x, sr, log = play(sound, volume, names)
    n = int(0.4 * sr)
    c = np.concatenate([[0], np.cumsum(weighted_power(x, sr))])
    loud = -0.691 + 10 * np.log10((c[n:] - c[:-n]).max() / n + 1e-12)
    db = lambda v: 20 * np.log10(v + 1e-9)
    mono = x.mean(1)[: 4 * sr]
    # A fingerprint for finding twins: level in 24 bands over 20 moments.
    frame = len(mono) // 20
    spec = np.abs(np.fft.rfft(mono[: 20 * frame].reshape(20, frame) * np.hanning(frame), axis=1)) ** 2
    edges = np.searchsorted(np.fft.rfftfreq(frame, 1 / sr), np.geomspace(40, 16000, 25))
    bands = np.stack([spec[:, a:max(b, a + 1)].sum(1) for a, b in zip(edges[:-1], edges[1:])], 1)
    cpu = re.search(r"([\d.]+)\s*%", log)
    return {"loud": loud, "peak": db(np.abs(x).max()), "first": db(np.sqrt((x[: sr] ** 2).mean())), "tail": db(np.sqrt((x[-sr // 2:] ** 2).mean())),
            "dc": abs(x.mean(0)).max(), "side": db(np.sqrt(((x[:, 0] - x[:, 1]) ** 2).mean())) - db(np.sqrt(((x[:, 0] + x[:, 1]) ** 2).mean())),
            "print": 10 * np.log10(bands / bands.max() + 1e-5), "cpu": float(cpu.group(1)) if cpu else None}


def main():
    os.makedirs(OUT, exist_ok=True)
    names, sounds = screen_names(), make_presets.read_sounds()
    path = os.path.join(HERE, "levels.json")
    levels = json.load(open(path)) if os.path.exists(path) else {}
    with ThreadPoolExecutor(4) as pool:
        run = lambda lv: list(pool.map(lambda s: measure(s, lv.get(s["name"], -6), names), sounds))
        if "--levels" in sys.argv:
            quiet = run({s["name"]: -20 for s in sounds})          # well below the limiter
            levels = {s["name"]: round(float(min(TARGET - m["loud"], PEAK - m["peak"]) - 20), 1) for s, m in zip(sounds, quiet)}
            for k, v in levels.items():
                if v > 6: print("needs %.1f dB more than the volume can give: %s" % (v - 6, k))
            levels = {k: min(max(v, -40), 6) for k, v in levels.items()}
            json.dump(levels, open(path, "w"), indent=0)
        result = run(levels)
    for s, m in zip(sounds, result):
        faults = [t for t, bad in (("quiet %.1f" % m["loud"], m["loud"] < TARGET - 3), ("loud %.1f" % m["loud"], m["loud"] > TARGET + 1), ("peak %.1f" % m["peak"], m["peak"] > PEAK + 1),
                  ("slow start %.0f" % m["first"], m["first"] < -50), ("still sounding %.0f" % m["tail"], m["tail"] > -30 and s["type"] != "A"), ("dc", m["dc"] > 0.01), ("sides louder than the middle %.1f" % m["side"], m["side"] > 0)) if bad]
        if faults: print("%-14s %-26s %s" % (s["style"], s["name"], ", ".join(faults)))
    prints = np.stack([m["print"].ravel() for m in result])
    twins = []
    for i in range(len(sounds)):
        d = np.sqrt(((prints[i + 1:] - prints[i]) ** 2).mean(1))
        twins += [(float(d[j]), sounds[i]["name"], sounds[i + 1 + j]["name"]) for j in np.nonzero(d < 2.6)[0]]
    for t in sorted(twins): print("alike %.1f  %s / %s" % t)
    v = np.array([m["loud"] for m in result])
    print("%d sounds, loudness %.1f to %.1f LUFS, highest peak %.1f dBFS, cpu max %s" % (len(v), v.min(), v.max(), max(m["peak"] for m in result), max((m["cpu"] or 0, s["name"]) for s, m in zip(sounds, result))))


if __name__ == "__main__":
    main()
