# SPDX-License-Identifier: GPL-3.0-only
import unittest

from tools.budget import FPS, totals, pair_drift_ms
from tools.vice import packet, verify


class Budget(unittest.TestCase):
    def test_rates(self):
        self.assertAlmostEqual(FPS, 59.826105294)
        self.assertAlmostEqual(totals(7)[0], 26802.09517, places=4)
        self.assertEqual(pair_drift_ms(50, 1200), 120)
        self.assertGreater(1200 * FPS, 65536)


class Capture(unittest.TestCase):
    def test_rollover(self):
        self.assertEqual(packet(0, 65536), packet(0, 0))
        self.assertEqual(packet(1, 65535)[2:4], b'\xff\xff')

    def test_partial(self):
        self.assertEqual(verify(packet(1, 0)+packet(1, 1)[:9], 1, 1), (1, 9))

    def test_faults(self):
        a = packet(0, 0)
        for data in [b"", packet(1, 0), a+a, a+packet(0, 2), a[:-1]+b'\n', a+b'!']:
            with self.assertRaises(ValueError):
                verify(data, 0, 1)


class Skew(unittest.TestCase):
    @staticmethod
    def rows():
        for i in range(71793):
            us = i * 1e6 / FPS
            yield dict(tick=i, hub_us=us, a_us=us+45, b_us=us+75,
                       a_seq=i % 65536, b_seq=i % 65536)

    def test_twenty_minutes(self):
        from tools.skew import grade
        count, p99, peak = grade(self.rows())
        self.assertEqual(count, 71793)
        self.assertAlmostEqual(p99, 30)
        self.assertAlmostEqual(peak, 30)

    def test_bad_measurements(self):
        from tools.skew import grade
        for key, value in [('a_seq', 1), ('a_us', float('nan')), ('tick', 2), ('b_us', 1000)]:
            row = next(self.rows())
            row[key] = value
            with self.assertRaises(ValueError):
                grade([row], duration=0)
        with self.assertRaises(ValueError):
            grade([next(self.rows())])
