# SPDX-License-Identifier: GPL-3.0-only
"""Reproduce the numerical assumptions in the feasibility study."""
from math import ceil

CPU = 1_022_727.27
CYCLES = 17_095
FPS = CPU / CYCLES
BAUD = 1_000_000
WIRE = 80


def pair_drift_ms(ppm, seconds):
    return 2 * ppm * seconds / 1000


def totals(desks):
    return 64 * desks * FPS, WIRE * desks * FPS


if __name__ == "__main__":
    print(f"{FPS:.9f} Hz, {1000/FPS:.6f} ms, {ceil(1200*FPS)} ticks in 20 min")
    print(f"16-bit wrap {65536/FPS:.3f} s")
    for ppm in (20, 30, 50, 100):
        print(f"±{ppm} ppm each: {pair_drift_ms(ppm, 1200):.2f} ms over 20 min, "
              f"{pair_drift_ms(ppm, 1/FPS)*1000:.3f} us over one tick")
    for n in (1, 2, 5, 7):
        raw, framed = totals(n)
        print(f"{n} desks: {raw:.2f} raw B/s, {framed:.2f} framed B/s, "
              f"{framed*10/BAUD:.2%} if serialized together at 1 Mbaud")
    print(f"One packet 8N1: {WIRE*10/BAUD*1000:.3f} ms")
    print(f"Minimum send loop: {64*27-1} cycles, {(64*27-1)/CYCLES:.2%} of frame")
