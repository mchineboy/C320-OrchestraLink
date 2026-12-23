# SPDX-License-Identifier: GPL-3.0-only
"""Read local Tallis VICE artifacts without modifying or distributing the score."""
from collections import Counter
from pathlib import Path
import argparse
import json
import struct

EVENT = struct.Struct("<HBHHBBB")


def audit(root):
    frames = json.loads((root / "parts/score.json").read_text())["frames"]
    total = 0
    if not 140 <= frames <= 65535:
        raise ValueError("expected one Tallis loop with a 16-bit score position")
    for desk in range(7):
        stream = (root / f"full{desk}/print.dump").read_bytes()
        audio = (root / f"audio{desk}.bus").read_bytes()
        if len(stream) < 64*(frames+140) or stream[:64*frames] != audio[:64*frames]:
            raise ValueError(f"desk {desk}: short or inconsistent captures")
        for t in range(frames+140):
            pos = 64*t
            if stream[pos:pos+4] != struct.pack("<BBH", 188, desk, t % frames):
                raise ValueError(f"desk {desk}: bad header at {t}")
            if t >= frames and stream[pos:pos+16] != stream[pos-64*frames:pos-64*frames+16]:
                raise ValueError(f"desk {desk}: loop mismatch at {t}")
        raw = (root / f"parts/part{desk}.prg").read_bytes()[0x1102:-2]
        counts = Counter()
        for t, voice, freq, duration, _, note, _ in EVENT.iter_unpack(raw):
            i = t*64 + voice
            if (voice >= 6 or t+duration >= frames or stream[i+4] != note
                    or stream[i+16] + 256*stream[i+22] != freq or stream[i+64*duration+4]):
                raise ValueError(f"desk {desk}: bad event at {t}, voice {voice}")
            counts[t] += 1
        total += sum(counts.values())
        print(f"desk {desk}: {sum(counts.values())} attacks, peak {max(counts.values())}/tick, "
              f"byte 63 values {sorted(set(stream[63:64*frames:64]))}")
    print(f"{total} attacks, {7*frames} matching packets, 140 restart frames per desk")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="original tallis directory")
    audit(parser.parse_args().root)
