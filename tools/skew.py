# SPDX-License-Identifier: GPL-3.0-only
"""Grade simultaneous PA2 burst starts against the same hub clock."""
import argparse
import csv
import math

from tools.budget import FPS


def grade(rows, duration=1200):
    """Times in microseconds. Tick is an unwrapped hub index starting at zero."""
    skews = []
    last = None
    for i, row in enumerate(rows):
        if int(row["tick"]) != i:
            raise ValueError(f"missing or duplicate hub tick at {i}")
        ref = float(row["hub_us"])
        if not math.isfinite(ref):
            raise ValueError(f"non-finite reference at {i}")
        if last is None:
            first = ref
        elif abs(ref-last-1e6/FPS) > 100:
            raise ValueError(f"bad hub interval at {i}")
        last = ref
        offsets = []
        for desk in ("a", "b"):
            if int(row[f"{desk}_seq"]) != i % 65536:
                raise ValueError(f"desk {desk} sequence mismatch at {i}")
            delta = float(row[f"{desk}_us"]) - ref
            if not 0 <= delta < 1000:
                raise ValueError(f"desk {desk} late or invalid at {i}")
            offsets.append(delta)
        skews.append(abs(offsets[0]-offsets[1]))
    if not skews or last-first < duration * 1e6:
        raise ValueError("capture too short")
    skews.sort()
    return len(skews), skews[math.ceil(.99 * len(skews))-1], skews[-1]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture', type=argparse.FileType('r'))
    args = parser.parse_args()
    try:
        n, p99, peak = grade(csv.DictReader(args.capture))
    except (ValueError, KeyError, TypeError) as err:
        raise SystemExit(f"FAIL {err}")
    print(f"{n} pairs, p99 {p99:.3f} us, max {peak:.3f} us")
    if p99 >= 250 or peak >= 1000:
        raise SystemExit("FAIL skew budget")
