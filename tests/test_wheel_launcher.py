"""Search ranking and wheel maths of the half-wheel launcher."""
from pathlib import Path
import runpy
import unittest

ROOT = Path(__file__).resolve().parents[1]
MODULE = runpy.run_path(str(ROOT / 'local/.local/bin/wheel-launcher'))


class WheelLauncherTests(unittest.TestCase):
    def test_preload_covers_both_ends_without_duplicate_icons(self):
        nearby = MODULE['nearby']
        for count in (0, 1, 6, 7, 15, 16, 17, 48, 49, 500):
            shown = list(range(count))[::-1]
            for centre in (-2, 0, count + 1):
                pending = list(nearby(shown, centre, True))
                self.assertEqual(len(set(pending)), min(count, 16))
                self.assertEqual(len(pending), len(set(pending)))
                if count:
                    self.assertEqual(pending[0], shown[centre % count])
        self.assertEqual(list(nearby(range(50), 0, True))[:5], [0, 1, 49, 2, 48])

    def test_search_preload_never_wraps_to_the_weakest_matches(self):
        self.assertEqual(list(MODULE['nearby']([7, 3, 6], 0, False)), [7, 3, 6])
        self.assertEqual(list(MODULE['nearby'](range(100), 0, False)), list(range(16)))

    def test_search_ranking_accents_and_history(self):
        names = ['Visual Studio Code', 'Code', 'Tệp', 'Discord']
        pick = lambda q, counts={}: [names[i] for i in MODULE['filter_apps'](names, q, counts)]
        self.assertEqual(pick('code'), ['Code', 'Visual Studio Code'])
        self.assertEqual(pick('tep'), ['Tệp'])
        self.assertEqual(pick('vsc'), ['Visual Studio Code'])
        self.assertEqual(pick('zzz'), [])
        self.assertEqual(pick('', {'Discord': 3})[0], 'Discord')

    def test_wheel_slot_wraps_only_when_full(self):
        slot = MODULE['slot']
        self.assertEqual(slot(9, 0, 10, True), -1)
        self.assertEqual(slot(3, 0, 4, False), 3)


if __name__ == '__main__':
    unittest.main()
