# SPDX-License-Identifier: GPL-3.0-only
"""Run the two independent raster probes in console VICE on a POSIX host."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def packet(desk, tick):
    payload = bytes((73 * i + desk) & 255 for i in range(59))
    return bytes([0xbc, desk]) + (tick & 65535).to_bytes(2, 'little') + payload + b'\xa5'


def verify(data, desk, minimum=120):
    count, tail = divmod(len(data), 64)
    if count < minimum:
        raise ValueError(f"desk {desk} sent only {count} complete packets")
    for i in range(count + bool(tail)):
        actual = data[i*64:(i+1)*64]
        if actual != packet(desk, i)[:len(actual)]:
            raise ValueError(f"desk {desk}, packet {i} mismatch")
    return count, tail


def run(desk):
    exe = os.environ.get("X64SC") or shutil.which("x64sc")
    if not exe:
        raise SystemExit("Install VICE x64sc with C64 ROMs or set X64SC")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        shutil.copyfile(ROOT / f"build/raster-{desk}.prg", path / "probe.prg")
        (path / "boot.mon").write_text('load "probe.prg" 0\ng 1000\n')
        args = [exe, "-console", "-default", "-loglimit", "0", "-logfile", "vice.log",
                "-ntsc", "-initbreak", "ready", "-nativemonitor", "-moncommands", "boot.mon",
                "-userportdevice", "1", "-pruserdrv", "raw", "-pruseroutput", "text",
                "-limitcycles", "6500000", "-exitscreenshot", "vic.png", "-warp", "+sound",
                "+saveres"]
        # Some native monitor builds require a terminal even in console mode.
        master, slave = os.openpty()
        try:
            result = subprocess.run(args, cwd=tmp, stdout=slave, stderr=slave,
                                    stdin=subprocess.DEVNULL, timeout=30)
        finally:
            os.close(slave)
            os.close(master)
        # x64sc 3.10 returns 1 on the deliberate cycle limit.
        if result.returncode not in (0, 1) or not (path / "vic.png").is_file():
            raise RuntimeError(f"VICE stopped without a capture, status {result.returncode}")
        data = (path / "print.dump").read_bytes()
        count, tail = verify(data, desk)
        shutil.copyfile(path / "vic.png", ROOT / f"build/desk-{desk}.png")
        print(f"desk {desk} verified {count} full packets and {tail} trailing bytes")


if __name__ == "__main__":
    for n in range(2):
        run(n)
