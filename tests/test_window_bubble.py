"""Slot rules and rail maths of the window bubble."""
from pathlib import Path
import runpy
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
MODULE = runpy.run_path(str(ROOT / 'local/.local/bin/window-bubble'))


class WindowBubbleTests(unittest.TestCase):
    def test_add_appends_until_full_then_swaps_the_selected(self):
        add = MODULE['add_slot']
        self.assertEqual(add([], 0, 'a'), (['a'], 0, None))
        self.assertEqual(add(list('abcd'), 1, 'e'), (list('abcde'), 4, None))
        self.assertEqual(add(list('abcde'), 2, 'f'), (list('abfde'), 2, 'c'))

    def test_every_slot_gets_its_own_row(self):
        for count in range(1, 6):
            first, last = MODULE['rows'](count)
            for pos in range(-count, 2 * count):
                shown = sorted(MODULE['ring'](i, pos, count) for i in range(count))
                self.assertEqual(shown, list(range(first, last + 1)))

    def test_rail_stays_on_screen(self):
        for count in range(1, 6):
            first, last = MODULE['rows'](count)
            for y in (0, 38, 540, 1042, 1080):
                centre = y + MODULE['rail_shift'](y, count, 1080)
                self.assertGreaterEqual(centre + (first - 0.5) * MODULE['STEP'], 0)
                self.assertLessEqual(centre + (last + 0.5) * MODULE['STEP'], 1080)
        self.assertEqual(MODULE['rail_shift'](540, 5, 1080), 0)

    def test_opened_window_never_covers_the_bubble(self):
        for bubble in (MODULE['EDGE'], 1920 - MODULE['EDGE']):
            x, y, w, h = MODULE['open_rect'](bubble, 1920, 1080)
            self.assertFalse(x - MODULE['RADIUS'] <= bubble <= x + w + MODULE['RADIUS'])
            self.assertTrue(x >= 0 and y >= 0 and x + w <= 1920 and y + h <= 1080)

    def test_state_file_survives_damage(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'sub/state.json'
            default = {'enabled': True}
            self.assertEqual(MODULE['load_json'](path, default), default)
            MODULE['save_json'](path, {'enabled': False})
            self.assertEqual(MODULE['load_json'](path, default), {'enabled': False})
            for broken in ('{"ena', '[]', 'null'):
                path.write_text(broken)
                self.assertEqual(MODULE['load_json'](path, default), default)


if __name__ == '__main__':
    unittest.main()
