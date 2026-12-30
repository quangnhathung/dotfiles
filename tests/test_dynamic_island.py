"""Tests for Dynamic Island geometry, probes, live-cam command, and dotfiles wiring."""
from pathlib import Path
import math
import runpy
import subprocess
import tempfile
import threading
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
MODULE = runpy.run_path(str(ROOT / 'local/.local/bin/dynamic-island'))


class DynamicIslandTests(unittest.TestCase):
    def test_image_drop_uses_distinct_files_and_cleans_up_on_remove(self):
        app = MODULE['DynamicIsland']()
        app._update_tray = mock.Mock()
        gdk, glib = MODULE['Gdk'], MODULE['GLib']
        texture = gdk.MemoryTexture.new(1, 1, gdk.MemoryFormat.R8G8B8A8, glib.Bytes.new(b'\x12\x34\x56\xff'), 4)
        with tempfile.TemporaryDirectory() as root, \
             mock.patch.dict(app._dropped_items.__globals__, RUNTIME=Path(root)):
            for _ in range(2):
                self.assertTrue(app._on_drop(None, texture, 0, 0))
            self.assertEqual(len(app.tray), 2)
            for item in list(app.tray):
                path = Path(item[1])
                self.assertTrue(path.read_bytes().startswith(b'\x89PNG'))
                app._remove_from_tray(item)
                self.assertFalse(path.exists())

    def test_single_status_worker_reuses_thread_and_recovers_from_failed_request(self):
        app = MODULE['DynamicIsland']()
        app._probe_all = mock.Mock(side_effect=[ValueError('bad title'), None])
        for recording in (True, False):
            app._probes.put((False, recording, ''))
        app._probes.put(None)
        with mock.patch.object(MODULE['sys'], 'excepthook') as report:
            app._probe_loop()
        report.assert_called_once()
        self.assertEqual(app._probe_all.call_count, 2)
        self.assertFalse(app._probing)

    def test_only_discard_our_unchanged_unshared_images(self):
        app = MODULE['DynamicIsland']()
        app._update_tray = mock.Mock()
        with tempfile.TemporaryDirectory() as root:
            for kind in ('temporary', 'original', 'shared', 'replaced', 'missing'):
                path = Path(root) / kind
                path.write_bytes(b'image')
                item = ('file', str(path))
                app.tray.append(item)
                if kind not in ('original', 'shared'):
                    app._tray_images[item] = path.stat()
                if kind == 'replaced':
                    other = path.with_suffix('.tmp')
                    other.write_bytes(b'other')
                    other.replace(path)
                if kind == 'missing':
                    path.unlink()
                app._remove_from_tray(item)
                self.assertEqual(path.exists(), kind not in ('temporary', 'missing'))
            self.assertFalse(app.tray)
            self.assertFalse(app._tray_images)

    def test_full_tray_does_not_write_image(self):
        app = MODULE['DynamicIsland']()
        app.tray = [('text', str(i)) for i in range(MODULE['TRAY_MAX'])]
        app.peek = mock.Mock()
        app._dropped_items = mock.Mock()
        texture = mock.Mock(spec=MODULE['Gdk'].Texture)
        self.assertFalse(app._on_drop(None, texture, 0, 0))
        app._dropped_items.assert_not_called()
        app.peek.assert_called_once()

    def test_wave_stop_during_process_start_reaps_the_new_reader(self):
        meter = MODULE['WaveMeter'](mock.Mock())
        stop = meter.stop = threading.Event()
        proc = mock.Mock()
        def spawn(*args, **kwargs):
            meter.set_active(False)
            return proc
        with mock.patch.dict(meter._run.__globals__, kew_stream=lambda: 3), \
             mock.patch.object(MODULE['subprocess'], 'Popen', side_effect=spawn):
            meter._run(stop)
        proc.kill.assert_called_once()
        proc.wait.assert_called_once()
        proc.stdout.close.assert_called_once()
        proc.stdout.read.assert_not_called()
        self.assertIsNone(meter.proc)

    def test_audio_backlog_has_one_callback_and_drops_stale_levels(self):
        meter = MODULE['WaveMeter'](mock.Mock())
        stop = meter.stop = threading.Event()
        proc = mock.Mock()
        def chunks(_size):
            if proc.stdout.read.call_count == 4:
                meter.set_active(False)
                return b''
            return bytes(_size)
        proc.stdout.read.side_effect = chunks
        with mock.patch.dict(meter._run.__globals__, kew_stream=lambda: 3), \
             mock.patch.object(MODULE['subprocess'], 'Popen', return_value=proc), \
             mock.patch.object(MODULE['GLib'], 'idle_add') as idle:
            meter._run(stop)
        idle.assert_called_once()
        idle.call_args.args[0]()
        meter.on_levels.assert_not_called()
        self.assertIsNone(meter.pending)

    def test_collapsed_and_expanded_geometry_flush_top_centered(self):
        canvas = MODULE['canvas_geometry']
        rect = MODULE['island_rect']
        # Fixed transparent canvas: 750x196 (fits the kew media row) centered on 1920x1080
        self.assertEqual(canvas(0, 0, 1920), (585, 0, 750, 244))
        # Collapsed 600x42 centered inside 750 canvas -> local_x=75 (global x=660), y=0
        self.assertEqual(rect(750, 0.0, 1.0), (75, 0, 600, 42))
        # Expanded without kew: 750x148
        self.assertEqual(rect(750, 1.0, 1.0), (0, 0, 750, 148))
        # Expanded with kew media row: 750x196
        self.assertEqual(rect(750, 1.0, 1.0, 196), (0, 0, 750, 196))
        # Mid-animation smoothly interpolates without snapping
        self.assertEqual(rect(750, 0.5, 1.0), (37, 0, 675, 95))
        # Hidden slides cleanly above top edge
        self.assertEqual(rect(750, 0.0, 0.0), (75, -42, 600, 42))
        # Secondary monitor offset & narrow monitor clamping
        self.assertEqual(canvas(1920, 100, 700), (1920, 100, 700, 244))
        self.assertEqual(rect(700, 1.0, 1.0), (0, 0, 700, 148))

    def test_default_spring_never_overshoots(self):
        step, value, vel = MODULE['spring_step'], 0.0, 0.0
        for _ in range(240):
            value, vel, _done = step(value, vel, 1.0, 1 / 60)
            self.assertLessEqual(value, 1.003)

    def test_notification_app_matches_window_class(self):
        match = MODULE['app_matches']
        self.assertTrue(match('Google Chrome', 'Google-chrome'))
        self.assertTrue(match('Telegram Desktop', 'TelegramDesktop'))
        self.assertFalse(match('Google Chrome', 'Alacritty'))
        self.assertFalse(match('', 'Alacritty'))

    def test_glow_colour_priority(self):
        glow, colors = MODULE['glow_color'], MODULE['GLOW_COLORS']
        self.assertIsNone(glow(False, False, False, False))
        self.assertEqual(glow(False, False, False, True), colors['music'])
        self.assertEqual(glow(False, False, True, True), colors['timer'])
        self.assertEqual(glow(False, True, True, True), colors['note'])
        self.assertEqual(glow(True, True, True, True), colors['rec'])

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
        sources = '1\tsink.monitor\tPipeWire\n2\talsa_input.analog\tPipeWire\n'
        # (recording streams, expected active): real mic, speaker monitor, kew wave, nothing
        for outputs, active in (('9\t2\t5\n', True), ('9\t1\t5\n', False),
                                ('9\t4294967295\t5\n', False), ('', False)):
            replies = {'source-outputs': outputs, 'sources': sources, '@DEFAULT_AUDIO_SOURCE@': 'Volume: 1.00 [MUTED]\n'}
            with mock.patch.object(MODULE['subprocess'], 'check_output',
                                   side_effect=lambda args, **_: replies[args[-1]]) as run:
                self.assertEqual(MODULE['probe_mic'](), (active, True), outputs)
                self.assertEqual(run.call_count, 3 if outputs else 2)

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

    def test_power_events(self):
        event = MODULE['power_event']
        self.assertIsNone(event(None, (True, 15)))
        self.assertIn('Low battery', event(None, (False, 15))[1])
        self.assertIn('Low battery', event((False, 21), (False, 20))[1])
        self.assertIsNone(event((False, 20), (False, 19)))
        self.assertIn('Low battery', event((False, 11), (False, 10))[1])
        self.assertIn('connected', event((False, 50), (True, 50))[1])
        self.assertTrue(event((True, 15), (False, 15))[3])
        self.assertIsNone(event((None, None), (None, None)))

    def test_timer_and_osd_commands(self):
        minutes = MODULE['parse_minutes']
        self.assertEqual([minutes(t) for t in ('25  Pomodoro', ' 7', '0', '600', '601', '1000', 'abc', None)],
                         [25, 7, 0, 600, None, None, None, None])
        app = MODULE['DynamicIsland']()
        app.peek, app.start_timer = mock.Mock(), mock.Mock()
        self.assertEqual(app.command(b'Ov45'), b'OK\n')
        app.peek.assert_called_with('󰖀', '45%', 0.45)
        self.assertEqual(app.command(b'Om45'), b'OK\n')
        self.assertEqual(app.command(b'M25'), b'OK\n')
        app.start_timer.assert_called_with(25)
        for bad in (b'Ox5', b'Ov', b'Ov-1', b'M', b'Mx'):
            self.assertEqual(app.command(bad), b'ERR\n', bad)

    def test_typed_timer_minutes_beat_matched_row(self):
        app = MODULE['DynamicIsland']()
        for choice, expected in (('1|0', 1), ('|0', 25), ('nghỉ|1', 5), ('1000|-1', None), (None, None)):
            with mock.patch.dict(app._timer_menu_worker.__globals__, rofi_pick=lambda *a, **k: choice), \
                 mock.patch.object(MODULE['GLib'], 'idle_add') as idle:
                app._timer_menu_worker()
            self.assertEqual(idle.call_args.args[1], expected, choice)

    def test_notifications_popup_and_do_not_disturb(self):
        app = MODULE['DynamicIsland']()
        app.peek, app._update_notifications = mock.Mock(), mock.Mock()
        first = app.notify('Chrome', 0, 'Zalo', '<b>chào</b>\nbạn', ['default'])
        self.assertEqual(app.peek.call_args.args[1], 'Zalo · chào bạn')
        self.assertEqual(app._popup, (first, True, 'Chrome', 'chào'))
        self.assertEqual(app.notify('Chrome', first, 'Zalo'), first)
        app.peek.reset_mock()
        app.dnd = True
        self.assertNotEqual(app.notify('kew', 0, 'Bài hát'), first)
        app.peek.assert_not_called()
        self.assertEqual((app.waiting, app.latest), (1, 'kew: Bài hát'))
        app.notify('x', 0, 'Khẩn', urgent=True)
        app.peek.assert_called_once()

    def test_notification_stays_open_until_it_leaves_the_row(self):
        app = MODULE['DynamicIsland']()
        app._update_notifications, app._emit = mock.Mock(), mock.Mock()
        app._set_glow, app._show_top, app.peek = mock.Mock(), mock.Mock(), mock.Mock()
        requested = mock.Mock()
        with mock.patch.dict(app.notify.__globals__, watch_activation=lambda: requested), \
                mock.patch.object(MODULE['threading'], 'Thread') as thread:
            first = app.notify('Google Chrome', 0, 'An', 'chat.zalo.me\n\nhi', ['default'])
            app._end_peek()  # Chrome forgets a closed notification, so a time-out must not close it
            app._emit.assert_not_called()
            app._on_latest_click()
            app._emit.assert_called_once_with('ActionInvoked', '(us)', first, 'default')
            self.assertEqual(thread.call_args.kwargs['args'], ('Google Chrome', 'chat.zalo.me', requested))
            app._emit.reset_mock()
            app.notify('kew', 0, 'Song')
            app._emit.assert_called_once_with('NotificationClosed', '(uu)', first, 1)

    def test_window_picked_for_a_notification(self):
        pick = MODULE['pick_window']
        youtube, zalo, chrome = (1, '"YouTube"', True), (2, '"Zalo"', False), (3, '"Notion - Google Chrome"', False)
        self.assertEqual(pick([youtube, zalo, chrome], 'chat.zalo.me', 3), 2)
        self.assertEqual(pick([youtube, (2, '"Zalo"', True), chrome], 'chat.zalo.me', 3), 2)
        self.assertEqual(pick([youtube, zalo, chrome], 'example.com', 3), 3)
        self.assertEqual(pick([youtube, zalo], 'example.com', 9), 2)  # not the one in the bubble
        self.assertIsNone(pick([], '', None))

    def test_requested_window_wins_and_leaves_the_bubble(self):
        focus = MODULE['focus_app_window']
        for hidden, expected in (('0x07\n', [['bspc', 'node', '0x7', '-g', 'hidden=off'], ['bspc', 'node', '0x7', '-f']]),
                                 ('', [])):
            with mock.patch.object(MODULE['subprocess'], 'run', return_value=mock.Mock(stdout=hidden)) as run:
                self.assertTrue(focus('Google Chrome', '', lambda: 7))
            self.assertEqual([c.args[0] for c in run.call_args_list if c.args[0][1] == 'node'], expected)

    def test_apply_status_runs_every_widget_update(self):
        app = MODULE['DynamicIsland']()
        for name in ('wifi vol bat ram swap kew_full'.split()):
            setattr(app, f'{name}_label', mock.MagicMock())
        for name in 'ctx off rec mic cam timer dnd'.split():
            setattr(app, f'{name}_pill', mock.MagicMock(get_visible=mock.Mock(return_value=False)))
        for name in 'mic rec cam_exp kew_play'.split():
            setattr(app, f'{name}_btn', mock.MagicMock())
        app.kew_row, app.user_label = mock.MagicMock(), mock.MagicMock()
        app.kew_wave, app.tray_pill = (mock.MagicMock(get_visible=mock.Mock(return_value=False)) for _ in range(2))
        app.wave, app.cat = mock.MagicMock(), mock.MagicMock()
        app._apply_status(False, False, False, False, False, '', False, False, '',
                          50, False, 40, 0, True, 30, False, '2', 'Code')
        app.ctx_pill.set_text.assert_called_with('2 · Code')

    def test_shutdown_countdown_runs_the_script_once_and_can_be_cancelled(self):
        app = MODULE['DynamicIsland']()
        for name in ('off_pill', 'off_btn', 'ctx_pill', 'peek', '_fit_pills', 'set_visible'):
            setattr(app, name, mock.MagicMock())
        anim_proc = mock.MagicMock()
        anim_proc.poll.return_value = None
        with mock.patch.object(MODULE['time'], 'monotonic') as now, \
                mock.patch.object(MODULE['GLib'], 'timeout_add') as tick, \
                mock.patch.object(MODULE['subprocess'], 'Popen', return_value=anim_proc) as popen:
            now.return_value = 100.0
            app.schedule_off(30)
            app.off_pill.set_text.assert_called_with('󰐥  30 s')
            popen.assert_not_called()
            app.on_off_button()
            now.return_value = 200.0
            self.assertFalse(app._update_off())
            popen.assert_not_called()
            app.schedule_off(5)
            # <= 6s left launches the fullscreen pixel countdown once
            self.assertEqual(popen.call_count, 1)
            self.assertEqual(popen.call_args.args[0],
                             [str(MODULE['SHUTDOWN_COUNTDOWN']), '--launch', '--seconds', '5', '--keep-picom-off'])
            now.return_value = 204.9
            self.assertTrue(app._update_off())
            self.assertEqual(popen.call_count, 1)
            now.return_value = 205.0
            self.assertFalse(app._update_off())
            self.assertFalse(app._update_off())
            self.assertEqual(popen.call_count, 2)
            self.assertEqual(popen.call_args.args[0], [str(MODULE['SAFE_SHUTDOWN'])])
            self.assertEqual(tick.call_count, 2)

            # Closing the countdown terminal early (e.g. Esc/q) cancels the shutdown
            anim_proc.poll.return_value = None
            app.schedule_off(6)
            anim_proc.poll.return_value = 0  # alacritty exits 0 even when child is cancelled
            now.return_value = 207.0        # > 0.5s still left
            self.assertFalse(app._update_off())
            self.assertIsNone(app.off_at)

    def test_missed_leave_event_still_collapses_the_island(self):
        def island(pointer):
            app = MODULE['DynamicIsland']()
            for name in ('hover', 'x11', 'clock_label', 'date_label', 'raise_window', 'animate'):
                setattr(app, name, mock.MagicMock())
            app.visible = app._probing = True
            app._last_window_pos = (585, 0, 750, 244)
            app.hover.contains_pointer.return_value = True  # GTK never noticed the pointer leaving
            app.x11.pointer.return_value = pointer
            return app

        with mock.patch.object(MODULE['GLib'], 'timeout_add', return_value=1):
            for pointer, leaves in (((960, 20), False), ((960, 147), False), ((960, 148), True), ((584, 20), True)):
                app = island(pointer)
                app.on_enter()
                app._auto_expand()
                app.refresh_status()
                self.assertEqual(app.leave_timer is not None, leaves, pointer)
            app = island((960, 700))
            app.set_expanded(True)  # opened by a command: stays until the pointer has visited it
            app.refresh_status()
            self.assertIsNone(app.leave_timer)
            # Collapsed again while GTK still thinks the pointer is inside: moving over it must open it.
            for pointer, opens in (((960, 20), True), ((960, 42), False), ((960, 700), False)):
                app = island(pointer)
                app._on_motion()
                self.assertEqual(app.enter_timer is not None, opens, pointer)

    def test_probe_worker_failure_does_not_freeze_status(self):
        app = MODULE['DynamicIsland']()
        app._probing = True
        app._probe_all = mock.Mock(side_effect=UnicodeError('bad metadata'))
        with self.assertRaises(UnicodeError):
            app._probe_worker(False, False, '')
        self.assertFalse(app._probing)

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


class WaveAndTrayTests(unittest.TestCase):
    def test_cat_priorities_eyes_breaks_and_affection(self):
        mood = MODULE['cat_mood']
        self.assertEqual(mood(90, True, recording=True), 'camera')
        self.assertEqual(mood(90, True, looking=True), 'look')
        self.assertEqual(mood(90, True, focus=True, night=True), 'nightcap')
        self.assertEqual(mood(0, True, hungry=True), 'hungry')
        self.assertEqual(mood(0, False, looking=True, lonely=True), 'sulk')
        self.assertEqual(MODULE['shift_eyes'](['.odoo.'], 1), ['.oodo.'])
        self.assertEqual(MODULE['shift_eyes'](['do.'], -1), ['do.'])
        clock = MODULE['BreakClock']()
        self.assertEqual([clock.update(0, t) for t in (0, 2999, 3000, 3001)], [False, False, True, False])
        self.assertFalse(clock.update(300, 9000))
        self.assertFalse(clock.update(0, 9001))
        self.assertEqual(MODULE['decayed'](50, 3600), 48)

    def test_cat_flees_only_from_rapid_clicks(self):
        clicks = []
        self.assertEqual([MODULE['pet_reaction'](clicks, t) for t in (0, .5, 1, 1.5, 2)],
                         ['happy'] * 4 + ['flee'])
        self.assertEqual(MODULE['pet_reaction'](clicks, 2.5), 'happy')

    def test_cat_flight_leaves_hides_three_seconds_and_returns(self):
        path = [MODULE['flee_offset'](left) for left in range(MODULE['CAT_FLEE_FRAMES'], 0, -1)]
        self.assertEqual(path[:5], [0, 8, 16, 24, 32])
        self.assertEqual(path[5:-5], [None] * 20)
        self.assertEqual(path[-5:], [-40, -32, -24, -16, -8])

    def test_cat_follows_typing_without_overriding_other_moods(self):
        mood, typing = MODULE['cat_mood'], MODULE['Typing']()
        self.assertEqual([mood(0, False, typing=p) for p in (None, 'slow', 'fast')], ['sleep', 'type', 'run'])
        for busy in ({'recording': True}, {'looking': True}, {'focus': True}, {'hungry': True}):
            self.assertNotIn(mood(0, False, typing='slow', **busy), ('type', 'run'))
        self.assertEqual(mood(0, True, typing='slow'), 'dance')
        # idle drops by a key press; moving the pointer or no activity at all is not typing
        pointer, t = (5, 5), 0.0
        typing.update(10.0, pointer, t)
        self.assertEqual(typing.update(0.0, (9, 9), t), (None, False))       # mouse moved
        self.assertEqual(typing.update(0.15, (9, 9), t), (None, False))      # nothing happened
        pace = None
        for _ in range(10):                                                  # a key a second for 10 s
            t += 1.0
            typing.update(1.0, (9, 9), t)
            pace, _ = typing.update(0.0, (9, 9), t)
        self.assertEqual(pace, 'slow')
        for _ in range(7):                                                   # 7 presses within 1.5 s
            t += 0.1
            typing.update(1.0, (9, 9), t)
            pace, _ = typing.update(0.0, (9, 9), t)
        self.assertEqual(pace, 'fast')
        self.assertEqual(typing.update(1.0, (9, 9), t + 4)[1], True)          # stopped after long typing: yawn
        self.assertEqual(typing.update(1.5, (9, 9), t + 5)[1], False)         # only once

    def test_cat_food_by_file_type(self):
        kind = MODULE['food_kind']
        self.assertEqual([kind(n) for n in ('a.PNG', 'b.pdf', 'c.tar.gz', 'd.txt', 'noext')],
                         ['fish', 'book', 'box', None, None])
        self.assertEqual(set(MODULE['FOOD_SPRITES']), {'fish', 'book', 'box'})
        for rows in MODULE['FOOD_SPRITES'].values():
            self.assertEqual({len(r) for r in rows}, {7})

    def test_cat_sprites_fit_their_grid(self):
        for frames in MODULE['CAT_SPRITES'].values():
            for rows in frames:
                self.assertEqual({(len(rows), len(row)) for row in rows}, {(12, 20)})
                self.assertLessEqual(set(''.join(rows)) - {'.'}, set(MODULE['CAT_COLORS']))

    def test_cat_mood_cpu_beats_music(self):
        mood = MODULE['cat_mood']
        self.assertEqual([mood(10, False), mood(10, True), mood(80, True)], ['sleep', 'dance', 'run'])

    def test_dropped_text_is_links_files_or_a_snippet(self):
        items = MODULE['text_items']
        self.assertEqual(items('https://a.vn/x\nfile:///tmp/a%20b'), [('link', 'https://a.vn/x'), ('file', '/tmp/a b')])
        self.assertEqual(items('xem https://a.vn nhé'), [('text', 'xem https://a.vn nhé')])
        self.assertEqual(items(' \n'), [])
        self.assertEqual(items(str(ROOT / 'README.md')), [('file', str(ROOT / 'README.md'))])
        self.assertEqual(items('/khong/co/that'), [('text', '/khong/co/that')])

    def test_spectrum_peaks_in_the_band_of_the_tone(self):
        freq = MODULE['WAVE_BANDS'][6]
        tone = [int(16000 * math.sin(2 * math.pi * freq * i / 8000)) for i in range(320)]
        levels = MODULE['spectrum'](tone)
        self.assertEqual(levels.index(max(levels)), 6)
        self.assertEqual(max(MODULE['spectrum']([0] * 320)), 0)

    def test_shutdown_seconds(self):
        parse = MODULE['parse_seconds']
        self.assertEqual([parse(t) for t in ('1', ' 90 ', '45s', '86400')], [1, 90, 45, 86400])
        for bad in ('', None, '0', '86401', '-5', '10 min', '1.5', 'abc'):
            self.assertIsNone(parse(bad), bad)

    def test_tray_ignores_duplicates_and_keeps_five(self):
        add = MODULE['add_to_tray']
        self.assertEqual(add(['a'], ['a', 'b']), (['a', 'b'], 0))
        self.assertEqual(add(list('abcd'), list('efg')), (list('abcde'), 2))


if __name__ == '__main__':
    unittest.main()
