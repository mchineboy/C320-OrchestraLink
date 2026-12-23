# SPDX-License-Identifier: GPL-3.0-only
"""Execute assembled FLAG code with a minimal, deliberately idealized CIA stub."""
from pathlib import Path
import unittest

from tools.vice import packet

try:
    from py65.devices.mpu6502 import MPU
except ImportError:
    MPU = None


class Fixture(list):
    def __init__(self, desk):
        super().__init__([0]*65536)
        prg = Path(f'build/flag-{desk}.prg').read_bytes()
        self[4096:4096+len(prg)-2] = prg[2:]
        self.cpu = MPU(memory=self, pc=4096)
        self.sent = bytearray()
        self.flag = False
        self.deadline = None
        self.changes = []

    def __getitem__(self, addr):
        if addr == 0xdd0d:
            bits = 16 if self.flag else 0
            self.flag = False
            if self.deadline is not None and self.cpu.processorCycles >= self.deadline:
                bits |= 1
                self.deadline = None
            return bits
        if addr == 0xdd05 and self.deadline is not None:
            return max(0, self.deadline-self.cpu.processorCycles) >> 8
        return super().__getitem__(addr)

    def __setitem__(self, addr, value):
        if addr == 0xdd0e and value == 0x19:
            self.deadline = self.cpu.processorCycles + self[0xdd04] + 256*super().__getitem__(0xdd05)
        if addr == 0xdd00 and value == 3:
            self.sent.append(self[0xdd01])
        if addr == 0xd404 and value in (16, 17):
            self.changes.append((self.cpu.processorCycles, value))
        super().__setitem__(addr, value)

    def advance(self, cycles, edge=False):
        start = self.cpu.processorCycles
        self.flag = edge
        while self.cpu.processorCycles < start + cycles:
            self.cpu.step()


@unittest.skipIf(MPU is None, "optional py65 missing, see make cpu")
@unittest.skipUnless(Path("build/flag-0.prg").exists(), "assemble probes with make all")
class Probe(unittest.TestCase):
    def test_counter_wrap(self):
        f = Fixture(0)
        f.advance(40000)
        base = bytes(f).index(packet(0, 0), 4096)
        f[base+2:base+4] = [255, 255]
        f.advance(17095, True)
        f.advance(17095, True)
        self.assertEqual(f.sent, packet(0, 65535) + packet(0, 0))

    def test_nominal_then_missing(self):
        for desk in (0, 1):
            f = Fixture(desk)
            f.advance(40000)
            self.assertEqual(len(f.sent), 0)
            for _ in range(18):
                f.advance(17095, True)
            self.assertEqual(f.sent, b''.join(packet(desk, n) for n in range(18)))
            self.assertEqual([v for _, v in f.changes], [16]*8 + [17]*8 + [16]*2)
            f.advance(22000)
            self.check_muted(f)

    def test_early(self):
        f = Fixture(0)
        f.advance(40000)
        f.advance(11000, True)
        f.advance(5000, True)
        self.assertEqual(f.sent, packet(0, 0))
        self.check_muted(f)

    def check_muted(self, f):
        before = bytes(f.sent)
        f.advance(17095, True)
        self.assertEqual(before, f.sent)
        self.assertEqual((f[0xd418], f[0xdd03], f[0xd020]), (0, 0, 2))
