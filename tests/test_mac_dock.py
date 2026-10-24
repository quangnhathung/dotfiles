"""Pure smoke checks for the Mac Dock configuration and client contract."""
from pathlib import Path
import configparser
import unittest
import runpy


ROOT = Path(__file__).resolve().parents[1]
MODULE = runpy.run_path(str(ROOT / 'local/.local/bin/mac-dock'))


class MacDockConfigTests(unittest.TestCase):
    def test_config_has_expected_dock_shape_and_apps(self):
        parser = configparser.ConfigParser()
        parser.read(ROOT / 'mac-dock/.config/mac-dock/config.ini')
        self.assertEqual(parser['dock'].getint('height'), 92)
        self.assertEqual(parser['dock'].getint('tile-size'), 48)
        self.assertEqual(parser['dock'].getint('max-width-percent'), 90)
        self.assertEqual(parser['dock'].getboolean('autohide'), False)
        self.assertEqual(parser['dock'].getboolean('show-recents'), True)
        apps = [item.strip() for item in parser['pinned']['apps'].split(',')]
        self.assertIn('alacritty', apps)
        self.assertIn('google-chrome', apps)
        self.assertGreaterEqual(len(apps), 5)

    def test_commands_are_executable(self):
        for path in ('local/.local/bin/mac-dock', 'local/.local/bin/mac-dock-toggle'):
            self.assertTrue(Path(ROOT / path).stat().st_mode & 0o111)

    def test_width_tracks_items_and_clamps_to_monitor(self):
        cfg = {'frame_padding': 16, 'icon_size': 52, 'item_gap': 10, 'separator_gap': 18, 'max_width_percent': 90}
        width = MODULE['dock_width']
        self.assertLess(width(1920, 3, False, cfg), width(1920, 9, False, cfg))
        self.assertEqual(width(1920, 100, True, cfg), int(1920 * .9))
        self.assertEqual(MODULE['dock_content_width'](8, True, cfg), 514)
        self.assertFalse(MODULE['dock_overflows'](1920, 8, True, cfg))
        self.assertTrue(MODULE['dock_overflows'](500, 8, True, cfg))


if __name__ == '__main__':
    unittest.main()
