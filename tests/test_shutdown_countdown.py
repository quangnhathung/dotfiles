import runpy
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
MODULE = runpy.run_path(str(ROOT / 'local/.local/bin/shutdown-countdown'))


class ShutdownCountdownTests(unittest.TestCase):
    def test_render_frame_for_all_digits_and_tiny_terminal(self):
        for num in range(7):
            frame = MODULE['render_frame'](80, 24, num, 0.4, num / 6.0, 3, [(0, 0, 5, 1.0)])
            self.assertIn('█', frame)
        # Must not crash on tiny terminal sizes
        tiny = MODULE['render_frame'](6, 4, 3, 0.1, 0.5, 0, [(0, 0, 4, 0.5)])
        self.assertIsInstance(tiny, str)
        # Solid red ERROR screen (no white glitch or flashing)
        err = MODULE['render_error_frame'](80, 24, 0, [(0, 0, 5, 1.0)])
        self.assertIn('█', err)
        self.assertIn('\x1b[38;5;196m', err)
        self.assertNotIn('\x1b[38;5;231m', err)
        # CRT TV power-off collapse
        for p in (0.1, 0.5, 0.7, 0.95):
            self.assertIsInstance(MODULE['render_collapse_frame'](80, 24, p), str)

    def test_launch_fullscreen_uses_valid_alacritty_flags_and_restores_picom_on_cancel(self):
        g = MODULE['launch_fullscreen'].__globals__
        fake_proc = mock.MagicMock()
        fake_proc.poll.return_value = 0
        with mock.patch.object(MODULE['subprocess'], 'run') as run_cmd, \
                mock.patch.object(MODULE['subprocess'], 'Popen', return_value=fake_proc) as popen, \
                mock.patch.object(MODULE['time'], 'monotonic', side_effect=[100.0, 101.0]), \
                mock.patch.dict(g, {'_picom_running': mock.MagicMock(return_value=True),
                                    '_stop_picom': mock.MagicMock(),
                                    '_start_picom': mock.MagicMock(),
                                    '_hide_overlays': mock.MagicMock(return_value=['123']),
                                    '_restore_overlays': mock.MagicMock()}):
            rc = MODULE['launch_fullscreen'](10, manage_picom=True)
            self.assertEqual(rc, 1)  # exited after 1s (< 9.5s) => cancelled
            g['_hide_overlays'].assert_called_once()
            g['_stop_picom'].assert_called_once()
            g['_start_picom'].assert_called_once()
            g['_restore_overlays'].assert_called_once_with(['123'])
            run_cmd.assert_called_once()
            self.assertEqual(run_cmd.call_args.args[0][:5],
                             ['bspc', 'rule', '-a', 'ShutdownCountdown', '-o'])
            popen.assert_called_once()
            cmd = popen.call_args.args[0]
            self.assertEqual(cmd[0], 'alacritty')
            self.assertIn('-T', cmd)
            self.assertNotIn('-t', cmd)
            self.assertIn('--no-picom', cmd)
            self.assertIn('ShutdownCountdown,ShutdownCountdown', cmd)

    def test_run_countdown_restores_picom_by_default_and_keeps_off_with_flag(self):
        t = [0.0]

        def fake_monotonic():
            val = t[0]
            t[0] += 0.5
            return val

        g = MODULE['run_countdown'].__globals__
        with mock.patch.object(MODULE['sys'], 'stdin') as fake_stdin, \
                mock.patch.object(MODULE['sys'], 'stdout'), \
                mock.patch.object(MODULE['time'], 'monotonic', side_effect=fake_monotonic), \
                mock.patch.object(MODULE['time'], 'sleep'), \
                mock.patch.dict(g, {'_picom_running': mock.MagicMock(return_value=True),
                                    '_stop_picom': mock.MagicMock(),
                                    '_start_picom': mock.MagicMock(),
                                    '_hide_overlays': mock.MagicMock(return_value=[]),
                                    '_restore_overlays': mock.MagicMock()}):
            fake_stdin.isatty.return_value = False
            # Default (manual run): always restores picom when done
            rc = MODULE['run_countdown'](1, manage_picom=True)
            self.assertEqual(rc, 0)
            g['_stop_picom'].assert_called_once()
            g['_start_picom'].assert_called_once()

            # With keep_picom_off=True (real shutdown): leaves picom off on normal finish
            t[0] = 0.0
            g['_stop_picom'].reset_mock()
            g['_start_picom'].reset_mock()
            rc = MODULE['run_countdown'](1, manage_picom=True, keep_picom_off=True)
            self.assertEqual(rc, 0)
            g['_stop_picom'].assert_called_once()
            g['_start_picom'].assert_not_called()


if __name__ == '__main__':
    unittest.main()
