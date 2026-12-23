"""Search ranking and wheel maths of the half-wheel launcher."""
from pathlib import Path
import runpy
import unittest

ROOT = Path(__file__).resolve().parents[1]
MODULE = runpy.run_path(str(ROOT / 'local/.local/bin/wheel-launcher'))


class WheelLauncherTests(unittest.TestCase):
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
