"""Tests for Dynamic Island geometry, probes, live-cam command, and dotfiles wiring."""
from pathlib import Path
import runpy
import subprocess
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
MODULE = runpy.run_path(str(ROOT / 'local/.local/bin/dynamic-island'))


class DynamicIslandTests(unittest.TestCase):
    def test_collapsed_and_expanded_geometry_flush_top_centered(self):
        canvas = MODULE['canvas_geometry']
        rect = MODULE['island_rect']
        # Fixed transparent canvas: 750x148 (fits dedicated 3rd kew media row) centered on 1920x1080
        self.assertEqual(canvas(0, 0, 1920), (585, 0, 750, 148))
        # Collapsed 600x42 centered inside 750 canvas -> local_x=75 (global x=660), y=0
        self.assertEqual(rect(750, 0.0, 1.0), (75, 0, 600, 42))
        # Expanded without kew: 750x100
        self.assertEqual(rect(750, 1.0, 1.0), (0, 0, 750, 100))
        # Expanded with kew media row: 750x148
        self.assertEqual(rect(750, 1.0, 1.0, 148), (0, 0, 750, 148))
        # Mid-animation smoothly interpolates without snapping
        self.assertEqual(rect(750, 0.5, 1.0), (37, 0, 675, 71))
        # Hidden slides cleanly above top edge
        self.assertEqual(rect(750, 0.0, 0.0), (75, -42, 600, 42))
        # Secondary monitor offset & narrow monitor clamping
        self.assertEqual(canvas(1920, 100, 700), (1920, 100, 700, 148))
        self.assertEqual(rect(700, 1.0, 1.0), (0, 0, 700, 100))

    def test_spring_step_converges_smoothly(self):
        step = MODULE['spring_step']
        val, vel, done = 0.0, 0.0, False
        for _ in range(120):
            val, vel, done = step(val, vel, 1.0, 1 / 60)
            if done:
                break
        self.assertTrue(done)
        self.assertEqual(val, 1.0)
        self.assertEqual(vel, 0.0)

    def test_live_cam_command_matches_user_spec(self):
        cmd = MODULE['live_cam_command']('/home/tester')
        self.assertEqual(cmd, [
            'mpv', 'av://v4l2:/dev/video0',
            '--profile=low-latency', '--untimed',
            '--demuxer-lavf-o=input_format=mjpeg,video_size=1280x720,framerate=30',
            '--screenshot-directory=/home/tester/Pictures',
            '--screenshot-template=cam_%tY%tm%td_%tH%tM%tS',
            '--screenshot-format=jpg',
            '--screenshot-jpeg-quality=95',
        ])

    def test_screen_record_command_and_timer_format(self):
        rec = MODULE['screen_record_command']
        cmd = rec(0, 0, 1920, 1080, '/home/tester/Videos/rec.mp4', display=':0')
        self.assertEqual(cmd, [
            'ffmpeg', '-y', '-loglevel', 'error',
            '-f', 'x11grab', '-framerate', '30',
            '-video_size', '1920x1080',
            '-i', ':0+0,0',
            '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '23',
            '-pix_fmt', 'yuv420p', '/home/tester/Videos/rec.mp4',
        ])
        # Odd dimensions are floored to even for yuv420p
        self.assertEqual(MODULE['even_rect'](10, 20, 801, 603, 0, 0, 1920, 1080), (10, 20, 800, 602))
        # Audio modes: system, mic, both
        cmd_sys = rec(0, 0, 1920, 1080, '/tmp/a.mp4', audio='system', display=':0',
                      audio_sources=('sink.monitor', 'mic.src'))
        self.assertIn('sink.monitor', cmd_sys)
        self.assertNotIn('mic.src', cmd_sys)
        cmd_mic = rec(0, 0, 1920, 1080, '/tmp/a.mp4', audio='mic', display=':0',
                      audio_sources=('sink.monitor', 'mic.src'))
        self.assertIn('mic.src', cmd_mic)
        cmd_both = rec(0, 0, 1920, 1080, '/tmp/a.mp4', audio='both', display=':0',
                       audio_sources=('sink.monitor', 'mic.src'))
        self.assertIn('amix=inputs=2:duration=longest:normalize=0[aout]', ' '.join(cmd_both))
        self.assertEqual(MODULE['format_elapsed'](0), '00:00')
        self.assertEqual(MODULE['format_elapsed'](65.9), '01:05')

    def test_truncate_text_boundaries(self):
        trunc = MODULE['truncate_text']
        self.assertEqual(trunc('', 10), '')
        self.assertEqual(trunc('short', 10), 'short')
        self.assertEqual(trunc('0123456789', 10), '0123456789')
        self.assertEqual(trunc('01234567890', 10), '012345678…')

    def test_probe_mic_handles_active_muted_and_errors(self):
        with mock.patch.object(
            MODULE['subprocess'], 'check_output',
            side_effect=['12\t34\t56\tpipewire\n', 'Volume: 1.00 [MUTED]\n'],
        ):
            self.assertEqual(MODULE['probe_mic'](), (True, True))

        with mock.patch.object(
            MODULE['subprocess'], 'check_output',
            side_effect=['', 'Volume: 0.80\n'],
        ):
            self.assertEqual(MODULE['probe_mic'](), (False, False))

        with mock.patch.object(
            MODULE['subprocess'], 'check_output',
            side_effect=subprocess.CalledProcessError(1, 'pactl'),
        ):
            self.assertEqual(MODULE['probe_mic'](), (False, False))

    def test_probe_camera_parses_fuser_pids(self):
        fake = mock.Mock(returncode=0, stdout=' 1234  5678 \n')
        with mock.patch.object(Path, 'exists', return_value=True), \
             mock.patch.object(MODULE['subprocess'], 'run', return_value=fake):
            self.assertEqual(MODULE['probe_camera']('/dev/video0'), {1234, 5678})

        empty = mock.Mock(returncode=1, stdout='')
        with mock.patch.object(Path, 'exists', return_value=True), \
             mock.patch.object(MODULE['subprocess'], 'run', return_value=empty):
            self.assertEqual(MODULE['probe_camera']('/dev/video0'), set())

    def test_probe_kew_only_active_when_playing_or_paused(self):
        with mock.patch.object(
            MODULE['subprocess'], 'check_output',
            side_effect=['Playing\n', 'Song - Artist\n'],
        ):
            self.assertEqual(MODULE['probe_kew'](), (True, True, 'Song - Artist'))

        with mock.patch.object(
            MODULE['subprocess'], 'check_output',
            side_effect=['Stopped\n'],
        ):
            self.assertEqual(MODULE['probe_kew'](), (False, False, ''))

    def test_probe_volume_and_workspace_roman_to_number(self):
        with mock.patch.object(
            MODULE['subprocess'], 'check_output', return_value='Volume: 0.35\n',
        ):
            self.assertEqual(MODULE['probe_volume'](), (35, False))
        with mock.patch.object(
            MODULE['subprocess'], 'check_output', return_value='Volume: 0.00 [MUTED]\n',
        ):
            self.assertEqual(MODULE['probe_volume'](), (0, True))
        with mock.patch.object(
            MODULE['subprocess'], 'check_output',
            side_effect=['IX\n', '{"id": 42, "client": {"className": "Alacritty", "instanceName": "Alacritty"}}\n', 'user@host:~\n'],
        ):
            self.assertEqual(MODULE['probe_workspace'](), ('9', 'Alacritty'))

    def test_format_window_context_vscode_and_chrome_clones(self):
        fmt = MODULE['format_window_context']
        self.assertEqual(
            fmt('com.microsoft.VSCode', 'com.microsoft.vscode', '.bashrc - dotfiles - Visual Studio Code'),
            '󰨞  .bashrc',
        )
        self.assertEqual(
            fmt('Google-chrome', 'chrome-khmlcabibblfpfhmkfpaiblbijoggmaa-Default', 'Zalo'),
            'Zalo',
        )
        self.assertEqual(
            fmt('Google-chrome', 'chrome-agimnkijcaahngcdmfeangaknmldooml-Default', 'YouTube'),
            'YouTube',
        )
        self.assertEqual(
            fmt('Google-chrome', 'google-chrome', 'Microsoft Forms - Google Chrome'),
            '  Microsoft Forms',
        )
        self.assertEqual(
            fmt('md.obsidian.Obsidian', 'md.obsidian.obsidian', 'Quản lý thi Cử - Obsidian Vault - Obsidian 1.15.1'),
            '󰠮  Quản lý thi Cử',
        )

    def test_probe_memory_reads_ram_and_swap_percentage(self):
        sample = (
            'MemTotal:       16000000 kB\n'
            'MemFree:         2000000 kB\n'
            'MemAvailable:    8000000 kB\n'
            'SwapTotal:       4000000 kB\n'
            'SwapFree:        3000000 kB\n'
        )
        with mock.patch.object(Path, 'read_text', return_value=sample):
            self.assertEqual(MODULE['probe_memory'](), (50, 25))

    def test_dotfiles_wiring(self):
        bspwmrc = (ROOT / 'bspwm/.config/bspwm/bspwmrc').read_text()
        sxhkdrc = (ROOT / 'sxhkd/.config/sxhkd/sxhkdrc').read_text()
        picom = (ROOT / 'picom/.config/picom/picom.conf').read_text()
        self.assertIn("bspc rule -a '*:*:DynamicIsland:*' manage=off state=floating layer=above", bspwmrc)
        self.assertIn('dynamic-island-toggle --start', bspwmrc)
        self.assertIn('super + i\n\t~/.local/bin/dynamic-island-toggle --toggle', sxhkdrc)
        self.assertIn('super + r\n\t~/.local/bin/dynamic-island-toggle --record', sxhkdrc)
        self.assertIn("100:name = 'DynamicIsland'", picom)
        self.assertIn("name = 'DynamicIsland'", picom)

    def test_scripts_are_executable(self):
        for rel in ('local/.local/bin/dynamic-island', 'local/.local/bin/dynamic-island-toggle'):
            self.assertTrue(Path(ROOT / rel).stat().st_mode & 0o111, f'{rel} not executable')


if __name__ == '__main__':
    unittest.main()
