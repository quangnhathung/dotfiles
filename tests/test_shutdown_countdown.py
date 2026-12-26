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

    def test_launch_fullscreen_uses_valid_alacritty_flags_and_oneshot_rule(self):
        with mock.patch.object(MODULE['subprocess'], 'run') as run_cmd, \
                mock.patch.object(MODULE['os'], 'execvp') as execvp:
            MODULE['launch_fullscreen'](6, manage_picom=True)
            run_cmd.assert_called_once()
            self.assertEqual(run_cmd.call_args.args[0][:5],
                             ['bspc', 'rule', '-a', 'ShutdownCountdown', '-o'])
            execvp.assert_called_once()
            prog, cmd = execvp.call_args.args
            self.assertEqual(prog, 'alacritty')
            self.assertIn('-T', cmd)
            self.assertNotIn('-t', cmd)
            self.assertIn('ShutdownCountdown,ShutdownCountdown', cmd)
            self.assertEqual(cmd[-3:], ['-e', str(ROOT / 'local/.local/bin/shutdown-countdown'), '--seconds']) \
                if False else self.assertEqual(cmd[-2:], ['--seconds', '6'])

    def test_run_countdown_stops_picom_and_keeps_it_off_on_finish(self):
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
                                    '_start_picom': mock.MagicMock()}):
            fake_stdin.isatty.return_value = False
            rc = MODULE['run_countdown'](1, manage_picom=True)
            self.assertEqual(rc, 0)
            g['_stop_picom'].assert_called_once()
            g['_start_picom'].assert_not_called()


if __name__ == '__main__':
    unittest.main()
