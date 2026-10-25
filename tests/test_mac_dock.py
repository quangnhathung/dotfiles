"""Pure smoke checks for the Mac Dock configuration and client contract."""
from pathlib import Path
import configparser
import json
import unittest
import runpy
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
MODULE = runpy.run_path(str(ROOT / 'local/.local/bin/mac-dock'))


class MacDockConfigTests(unittest.TestCase):
    def test_config_has_expected_dock_shape_and_apps(self):
        parser = configparser.ConfigParser()
        parser.read(ROOT / 'mac-dock/.config/mac-dock/config.ini')
        self.assertEqual(parser['dock'].getint('height'), 72)
        self.assertEqual(parser['dock'].getint('tile-size'), 48)
        self.assertEqual(parser['dock'].getint('zoom-size'), 68)
        self.assertEqual(parser['dock'].getint('max-width-percent'), 90)
        self.assertEqual(parser['dock'].getboolean('autohide'), False)
        self.assertEqual(parser['dock'].getboolean('show-recents'), True)
        self.assertAlmostEqual(parser['dock'].getfloat('window-opacity'), 1.0)
        self.assertEqual(parser['dock'].getboolean('blur'), True)
        self.assertEqual(parser['dock'].getboolean('shadow'), False)
        self.assertEqual(parser['dock'].get('background').count('0.05'), 1)
        self.assertEqual(parser['dock'].get('foreground'), '#1F2937')
        self.assertEqual(parser['dock'].get('accent'), '#2563EB')
        apps = [item.strip() for item in parser['pinned']['apps'].split(',')]
        self.assertIn('name:Zalo', apps)
        self.assertIn('name:GitHub', apps)
        self.assertIn('name:GitLab', apps)
        self.assertIn('name:YouTube', apps)
        self.assertIn('google-chrome', apps)
        self.assertIn('com.microsoft.VSCode', apps)
        self.assertIn('codex-desktop', apps)
        self.assertEqual(len(apps), 13)

    def test_name_alias_resolves_chromium_clones(self):
        class Info:
            def __init__(self, name, filename): self.name, self.filename = name, filename
            def get_name(self): return self.name
            def get_filename(self): return self.filename
        first = Info('YouTube', '/usr/share/applications/old.desktop')
        user = Info('YouTube', str(Path.home() / '.local/share/applications/chrome-youtube.desktop'))
        catalog = {'old': first, 'user': user}
        self.assertIs(MODULE['resolve_pinned']('name:YouTube', catalog), user)
        self.assertIsNone(MODULE['resolve_pinned']('name:Missing', catalog))

    def test_commands_are_executable(self):
        for path in ('local/.local/bin/mac-dock', 'local/.local/bin/mac-dock-toggle'):
            self.assertTrue(Path(ROOT / path).stat().st_mode & 0o111)

    def test_application_name_tooltips_are_disabled(self):
        source = (ROOT / 'local/.local/bin/mac-dock').read_text()
        self.assertNotIn('set_tooltip_text', source)
        self.assertIn('set_has_tooltip(False)', source)

    def test_window_wheel_ids_preserve_app_windows(self):
        self.assertEqual(MODULE['window_wheel_ids']([
            {'id': 101}, {'id': 202}, {'id': None}, {'title': 'missing'}
        ]), [101, 202])

    def test_width_tracks_items_and_clamps_to_monitor(self):
        cfg = {'frame_padding': 16, 'icon_size': 52, 'item_gap': 10, 'separator_gap': 18, 'max_width_percent': 90}
        width = MODULE['dock_width']
        self.assertLess(width(1920, 3, False, cfg), width(1920, 9, False, cfg))
        self.assertEqual(width(1920, 100, True, cfg), int(1920 * .9))
        self.assertEqual(MODULE['dock_content_width'](8, True, cfg), 514)
        self.assertFalse(MODULE['dock_overflows'](1920, 8, True, cfg))
        self.assertTrue(MODULE['dock_overflows'](500, 8, True, cfg))

    def test_position_anchors_actual_window_height_to_bottom(self):
        y = MODULE['dock_position_y'](0, 1080, 16, 86)
        self.assertEqual(y, 978)
        self.assertEqual(y + 86, 1064)

    def test_windows_prefer_chromium_instance_identity(self):
        state = {
            'focusHistory': [],
            'monitors': [{
                'desktops': [{
                    'name': 'I',
                    'root': {
                        'client': {
                            'className': 'Google-chrome',
                            'instanceName': 'crx_github',
                        },
                        'id': 101,
                    },
                }],
            }],
        }
        with mock.patch.object(MODULE['subprocess'], 'check_output', return_value=json.dumps(state)):
            running = MODULE['windows']()
        self.assertIn('crx_github', running)
        self.assertNotIn('google-chrome', running)
        self.assertEqual(running['crx_github'][0]['keys'], ('crx_github', 'google-chrome'))

    def test_chromium_class_does_not_claim_clone_windows(self):
        running = {
            'crx_youtube': [{'id': 101, 'keys': ('crx_youtube', 'google-chrome')}],
            'google-chrome': [{'id': 202, 'keys': ('google-chrome', 'google-chrome')}],
        }

        class Info:
            def __init__(self, startup, name): self.startup, self.name = startup, name
            def get_startup_wm_class(self): return self.startup
            def get_id(self): return self.name
            def get_executable(self): return ''
            def get_name(self): return self.name

        youtube = MODULE['nodes_for_info'](Info('crx_youtube', 'youtube'), running)
        chrome = MODULE['nodes_for_info'](Info('google-chrome', 'google-chrome'), running)
        self.assertEqual([node['id'] for node in youtube], [101])
        self.assertEqual([node['id'] for node in chrome], [202])

    def test_missing_startup_identity_uses_fallback_keys(self):
        running = {
            'thunar': [{'id': 101, 'keys': ('thunar', 'thunar')}],
            'google-chrome': [{'id': 202, 'keys': ('google-chrome', 'google-chrome')}],
        }

        class Info:
            def get_startup_wm_class(self): return ''
            def get_id(self): return 'google-chrome'
            def get_executable(self): return ''
            def get_name(self): return 'Google Chrome'

        self.assertEqual([node['id'] for node in MODULE['nodes_for_info'](Info(), running)], [202])


if __name__ == '__main__':
    unittest.main()
