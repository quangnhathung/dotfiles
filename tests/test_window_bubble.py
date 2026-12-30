"""Slot rules and rail maths of the window bubble."""
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[1]
MODULE = runpy.run_path(str(ROOT / 'local/.local/bin/window-bubble'))


class WindowBubbleTests(unittest.TestCase):
    def test_forget_only_evicts_unused_icons(self):
        slots = [{'id': i, 'cls': 'Chrome', 'inst': name}
                 for i, name in enumerate(('mail', 'Mail', 'music'))]
        icons = {MODULE['icon_key'](slot): object() for slot in slots}
        titles = {slot['id']: 'Title' for slot in slots}
        for count in (2, 1, 0):
            MODULE['forget_slot'](slots, 0, titles, icons)
            self.assertEqual(len(icons), count)
            self.assertEqual(set(titles), {s['id'] for s in slots})
            self.assertEqual(set(icons), {MODULE['icon_key'](s) for s in slots})

    def test_instance_wins_even_when_class_comes_first(self):
        def app(name):
            a = Mock()
            a.get_startup_wm_class.return_value = name
            a.get_id.return_value = name + '.desktop'
            a.get_icon.return_value = name
            return a

        apps = [app('Chrome'), app('Mail')]
        find = MODULE['find_icon']
        self.assertEqual(find(apps, 'mail', 'chrome'), 'Mail')
        self.assertEqual(find(apps, 'new', 'chrome'), 'Chrome')
        self.assertIsNone(find(apps, '', 'unknown'))

    def test_each_shown_row_holds_one_window(self):
        for count in range(1, 13):
            first, last = MODULE['rows'](count)
            for pos in range(-count, 2 * count):
                shown = [MODULE['ring'](i, pos, count) for i in range(count)]
                self.assertEqual(sorted(d for d in shown if first <= d <= last), list(range(first, last + 1)))

    def test_rail_is_235px_and_icons_stay_inside_without_touching(self):
        reach, spread, radius = MODULE['REACH'], MODULE['spread'], MODULE['icon_radius']
        self.assertEqual(MODULE['rows'](40), (-2, 2))
        self.assertEqual(2 * reach[2], 235)
        for d in range(3):
            self.assertLessEqual(spread(d) + radius(d), reach[d])
            self.assertEqual(spread(-d), -spread(d))
        for d in range(2):
            self.assertGreater(spread(d + 1) - spread(d), radius(d) + radius(d + 1))

    def test_rail_stays_on_screen(self):
        for count in range(1, 9):
            first, last = MODULE['rows'](count)
            for y in (0, 47, 540, 1033, 1080):
                centre = y + MODULE['rail_shift'](y, count, 1080)
                self.assertGreaterEqual(centre - MODULE['REACH'][-first], 0)
                self.assertLessEqual(centre + MODULE['REACH'][last], 1080)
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
