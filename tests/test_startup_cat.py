import runpy
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
MODULE = runpy.run_path(str(ROOT / 'local/.local/bin/startup-cat'))


class StartupCatTests(unittest.TestCase):
    def test_render_poweron_and_all_cat_moods(self):
        for p in (0.1, 0.4, 0.8):
            self.assertIsInstance(MODULE['render_poweron_frame'](80, 24, p), str)
        for art in MODULE['DOOR_OPENING'] + MODULE['DOOR_CAT_WAVE']:
            frame = MODULE['render_scene_frame'](80, 24, art, 3, [(1, 1, 0)])
            self.assertIn('╔', frame)

    def test_launch_fullscreen_always_restores_picom_and_overlays(self):
        g = MODULE['launch_fullscreen'].__globals__
        fake_proc = mock.MagicMock()
        fake_proc.poll.return_value = 0
        with mock.patch.object(MODULE['subprocess'], 'run') as run_cmd, \
                mock.patch.object(MODULE['subprocess'], 'Popen', return_value=fake_proc) as popen, \
                mock.patch.dict(g, {'_picom_running': mock.MagicMock(return_value=True),
                                    '_stop_picom': mock.MagicMock(),
                                    '_start_picom': mock.MagicMock(),
                                    '_hide_overlays': mock.MagicMock(return_value=['456']),
                                    '_restore_overlays': mock.MagicMock()}):
            rc = MODULE['launch_fullscreen'](5.0, manage_picom=True)
            self.assertEqual(rc, 0)
            g['_hide_overlays'].assert_called_once()
            g['_stop_picom'].assert_called_once()
            g['_start_picom'].assert_called_once()
            g['_restore_overlays'].assert_called_once_with(['456'])
            run_cmd.assert_called_once()
            self.assertEqual(run_cmd.call_args.args[0][:5],
                             ['bspc', 'rule', '-a', 'StartupCat', '-o'])
            cmd = popen.call_args.args[0]
            self.assertEqual(cmd[0], 'alacritty')
            self.assertIn('-T', cmd)
            self.assertIn('--no-picom', cmd)


if __name__ == '__main__':
    unittest.main()
