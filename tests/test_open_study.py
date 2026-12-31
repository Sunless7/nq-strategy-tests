import copy
import random
import unittest

from nq import open_study as O
from tests.test_ideas import path, view


def day(points):  # D = 100 points at 10,000, so 10 points = 0.1 D
    v = path(view(), points)
    return O.morning(v, [100] * 390, 1, True, 1)


TURN = [(0, 10000), (10, 9980), (30, 10020), (390, 10060)]


class OpenStudy(unittest.TestCase):
    def test_facts(self):
        f = O.facts(day(TURN))
        self.assertEqual((f["extreme", 15], f["extreme", 5]), (1, 0))
        self.assertEqual((f["back", 0.15], f["other side", 0.1], f["goes on", 0.15], f["turning point", 0.1]), (1, 1, 1, 9))
        self.assertEqual(f["back", 0.1], 0)  # It went 0.1 D further before it came back

    def test_signals(self):
        d = day(TURN)
        s, m = O.first_move(d, 0.15)
        found = O.signals(s, m, 0.15)
        self.assertEqual(found[1][0], 21)       # Closes above the open in minute 20
        self.assertEqual(found[2][0], 15)       # Half back is at 9,990
        self.assertAlmostEqual(found[2][1], -0.2 - 0.0025)
        self.assertNotIn(7, found)              # The volume never jumps
        self.assertGreater(found[6][0], found[5][0])

    def test_up_first_is_the_mirror(self):
        up = O.versions(day([(m, 20000 - p) for m, p in TURN]))
        down = O.versions(day(TURN))
        for key, result in down.items():
            if key[3] in (0, 6):
                self.assertAlmostEqual(result, up[key])

    def test_no_peeking(self):
        rng = random.Random(3)
        for _ in range(60):
            d = O.mix(day([(0, 10000), (60, 10060), (120, 9990), (390, 10050)]), rng)
            cut = rng.randrange(15, 80)
            e = copy.copy(d)
            for row in ("o", "h", "l", "c"):
                setattr(e, row, getattr(d, row)[:cut] + [x + rng.uniform(-1, 1) for x in getattr(d, row)[cut:]])
            a, b = O.first_move(d, 0.08), O.first_move(e, 0.08)
            if not a or a[1] >= cut:
                continue
            one, two = (({k: v for k, v in O.signals(s, m, 0.08).items() if k and v[0] <= cut}) for s, m in (a, b))
            self.assertEqual(one, two)


if __name__ == "__main__":
    unittest.main()
