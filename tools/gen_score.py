#!/usr/bin/env python
"""Generate score.json for the pixel-rainforest music-visualisation task package.

bpm 96, 12 bars of 4/4 -> 48 beats -> 30.0 s exactly. Fully deterministic (fixed chord table,
pentatonic arpeggio index pattern, no randomness).
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "inputs", "audio", "score.json")

BPM = 96
BARS = 12
BEAT = 60.0 / BPM          # 0.625 s
BAR = 4 * BEAT             # 2.5 s
DUR = BARS * BAR           # 30.0 s

CHORDS = {
    "C": [60, 64, 67],
    "Am": [57, 60, 64],
    "F": [53, 57, 60],
    "G": [55, 59, 62],
}
ROOTS = {"C": 36, "Am": 45, "F": 41, "G": 43}
PROG = ["C", "Am", "F", "G", "C", "Am", "F", "G", "C", "Am", "F", "G"]
ARP_PATTERN = [0, 1, 2, 1, 0, 2, 1, 2]


def main():
    ev = []

    def r3(x):
        return round(x, 4)

    for b in range(BARS):
        t0 = b * BAR
        ch = PROG[b]
        tones = CHORDS[ch]
        ev.append({"t": r3(t0), "type": "pad", "notes": tones, "vel": 0.48, "dur": r3(BAR)})
        ev.append({"t": r3(t0 + 0 * BEAT), "type": "bass", "note": ROOTS[ch], "vel": 0.60, "dur": 0.50})
        ev.append({"t": r3(t0 + 2 * BEAT), "type": "bass", "note": ROOTS[ch] + 7, "vel": 0.48, "dur": 0.45})
        for beat in (0, 2):
            ev.append({"t": r3(t0 + beat * BEAT), "type": "kick", "vel": 0.80, "dur": 0.26})
        for beat in (1, 3):
            ev.append({"t": r3(t0 + beat * BEAT), "type": "snare", "vel": 0.52, "dur": 0.20})
        for i in range(4):
            ev.append({"t": r3(t0 + (i + 0.5) * BEAT), "type": "hat", "vel": 0.24, "dur": 0.09})
        if b >= 2:  # arpeggio enters at bar 3 (index 2) and runs to the end
            for i in range(8):
                note = tones[ARP_PATTERN[i]] + 12 + (12 if i >= 6 else 0)
                ev.append({"t": r3(t0 + i * BEAT / 2), "type": "arp", "note": note, "vel": 0.36, "dur": 0.24})

    ev.sort(key=lambda e: (e["t"], ["pad", "bass", "kick", "snare", "hat", "arp"].index(e["type"])))
    counts = {}
    for e in ev:
        counts[e["type"]] = counts.get(e["type"], 0) + 1
    out = {
        "meta": {"title": "像素雨林", "bpm": BPM, "bars": BARS, "beats_per_bar": 4, "beat_sec": BEAT, "bar_sec": BAR,
                 "duration_sec": DUR, "seed": 20261228, "progression": PROG, "key": "C major (pentatonic arps)",
                 "note": "all pitches are fixed MIDI numbers; no randomness"},
        "beats": [r3(k * BEAT) for k in range(BARS * 4)],
        "events": ev,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("events", len(ev), counts, "duration", DUR, "beats", len(out["beats"]))


if __name__ == "__main__":
    main()
