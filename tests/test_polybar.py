"""Exercise the real shell lifecycle with a small socket-based Polybar double."""
import os
import importlib.util
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile
import time
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / 'polybar/.config/polybar'
spec = importlib.util.spec_from_file_location('polybar_reveal', CONFIG / 'scripts/reveal.py')
reveal = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reveal)


class RevealTests(unittest.TestCase):
    def test_mask_is_centered_monotonic_and_bounded(self):
        for width in (1, 45, 1498, 1499):
            previous = -1
            for frame in range(61):
                x, y, visible, height = reveal.reveal_rectangle(width, 44, frame / 60)
                self.assertLessEqual(abs(x - (width - x - visible)), 1)
                self.assertGreaterEqual(visible, previous)
                self.assertLessEqual(x + visible, width)
                self.assertEqual((y, height), (0, 44))
                previous = visible
            self.assertEqual(reveal.reveal_rectangle(width, 44, 1), (0, 0, width, 44))

    def test_frames_reach_both_endpoints_without_real_sleep(self):
        for opening in (True, False):
            now = [0.0]
            frames = []
            def sleep(delay):
                now[0] += max(delay, .00001)
            duration = reveal.OPEN_SECONDS if opening else reveal.CLOSE_SECONDS
            reveal.animate_frames(duration, opening, frames.append, lambda: now[0], sleep)
            self.assertEqual(frames[0], 0 if opening else 1)
            self.assertEqual(frames[-1], 1 if opening else 0)
            ordered = frames if opening else list(reversed(frames))
            self.assertEqual(ordered, sorted(ordered))
            self.assertGreaterEqual(now[0], duration)
            self.assertLessEqual(now[0], duration + 1 / reveal.FPS + .001)

    def test_show_masks_before_mapping_and_hide_unmaps_before_restore(self):
        for action in ('show', 'hide'):
            events = []
            window = mock.Mock()
            window.apply.side_effect = lambda value: events.append(('mask', value))
            window.close.side_effect = lambda: events.append(('restore',))
            def frames(duration, opening, apply):
                apply(1 if opening else 0)
            with mock.patch.object(reveal.sys, 'argv', ['reveal.py', action, '123']), \
                 mock.patch.object(reveal.signal, 'signal'), \
                 mock.patch.object(reveal, 'ShapeWindow', return_value=window), \
                 mock.patch.object(reveal, 'animate_frames', side_effect=frames), \
                 mock.patch.object(reveal, 'ipc', side_effect=lambda p, a: events.append(('ipc', a))):
                self.assertEqual(reveal.main(), 0)
            if action == 'show':
                self.assertEqual(events, [('mask', 0), ('ipc', 'show'), ('mask', 1), ('restore',)])
            else:
                self.assertEqual(events, [('mask', 0), ('ipc', 'hide'), ('restore',)])

    def test_interruption_restores_original_shape(self):
        window = mock.Mock()
        with mock.patch.object(reveal.sys, 'argv', ['reveal.py', 'show', '123']), \
             mock.patch.object(reveal.signal, 'signal'), \
             mock.patch.object(reveal, 'ShapeWindow', return_value=window), \
             mock.patch.object(reveal, 'ipc'), \
             mock.patch.object(reveal, 'animate_frames', side_effect=reveal.AnimationError('interrupted')), \
             mock.patch.object(reveal.sys, 'stderr'):
            self.assertEqual(reveal.main(), 1)
        window.close.assert_called_once()

BAR = r'''#!/usr/bin/env python3
import os, signal, socket, time
from pathlib import Path
base = Path(os.environ['TEST_STATE'])
pid = os.getpid()
with (base / 'pids').open('a') as f: f.write(str(pid) + '\n')
if os.environ.get('TEST_EXIT'): raise SystemExit(1)
if os.environ.get('TEST_IGNORE_TERM'): signal.signal(signal.SIGTERM, signal.SIG_IGN)
if os.environ.get('TEST_NO_IPC'):
    while True: time.sleep(.1)
s = socket.socket(socket.AF_UNIX)
s.bind(str(base / (str(pid) + '.sock')))
s.listen()
while True:
    c, _ = s.accept()
    with c:
        action = c.recv(128).decode()
        with (base / 'events').open('a') as f: f.write(str(pid) + ' ' + action + '\n')
        c.sendall(b'OK')
'''
MSG = r'''#!/usr/bin/env python3
import os, socket, sys
from pathlib import Path
pid = sys.argv[sys.argv.index('-p') + 1]
action = sys.argv[-1]
try:
    with socket.socket(socket.AF_UNIX) as s:
        s.settimeout(.3)
        s.connect(str(Path(os.environ['TEST_STATE']) / (pid + '.sock')))
        s.sendall(action.encode())
        assert s.recv(128) == b'OK'
except (OSError, AssertionError): raise SystemExit(1)
'''

SLEEP = r'''#!/bin/sh
if [ "$1" = 120 ]; then
    printf '%s\n' "$1" >> "$TEST_STATE/timer-requests"
    exec /usr/bin/sleep "${TEST_HOLD_SLEEP:-8}"
fi
exec /usr/bin/sleep "$@"
'''


class PolybarLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='polybar-test-')
        self.base = Path(self.temp.name)
        self.config = self.base / 'config'
        shutil.copytree(CONFIG, self.config)
        self.bin = self.base / 'bin'
        self.bin.mkdir()
        self.runtime = self.base / 'runtime'
        self.runtime.mkdir(mode=0o700)
        self.state = self.runtime / 'polybar-island'
        self.env = dict(os.environ, PATH=str(self.bin) + os.pathsep + os.environ['PATH'],
                        XDG_RUNTIME_DIR=str(self.runtime), TEST_STATE=str(self.base), DISPLAY='')
        for name, text in [('polybar', BAR), ('polybar-msg', MSG), ('sleep', SLEEP),
                           ('xdotool', '#!/bin/sh\nexit 0\n')]:
            p = self.bin / name
            p.write_text(text)
            p.chmod(0o755)

    def tearDown(self):
        pids = self.base / 'pids'
        if pids.exists():
            for pid in pids.read_text().splitlines():
                try: os.kill(int(pid), signal.SIGKILL)
                except ProcessLookupError: pass
        self.temp.cleanup()

    def run_script(self, name, *args, **env):
        return subprocess.run(['bash', str(self.config / name), *args], env=dict(self.env, **env),
                              capture_output=True, text=True, timeout=8)

    def ok(self, name, *args, **env):
        result = self.run_script(name, *args, **env)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def events(self):
        p = self.base / 'events'
        return [line.split() for line in p.read_text().splitlines()] if p.exists() else []

    def pid(self):
        return self.state.joinpath('bar.pid').read_text().split()[0]

    def events_for(self, name):
        file = 'bar.pid' if name == 'island' else 'dot.pid'
        pid = (self.state / file).read_text().split()[0]
        return [e[1] for e in self.events() if e[0] == pid]

    def state_name(self):
        return (self.state / 'state').read_text().strip()

    def expand(self, **env):
        self.ok('peek.sh', **env)
        self.ok('peek.sh', 'expand', **env)

    def test_peek_starts_hidden_bar_and_toggles(self):
        self.ok('peek.sh')
        self.assertEqual(self.events_for('island'), ['hide'])
        self.assertEqual(self.events_for('dot'), ['hide', 'show'])
        self.assertEqual(self.state_name(), 'dot')
        self.assertFalse((self.state / 'visible').exists())
        self.ok('peek.sh')
        self.assertEqual(self.events()[-1][1], 'hide')
        self.assertFalse((self.state / 'visible').exists())
        self.assertEqual(self.state_name(), 'hidden')
        self.assertEqual((self.base / 'pids').read_text().count('\n'), 2)

    def test_failed_animation_falls_back_to_ipc_for_both_directions(self):
        (self.config / 'scripts/reveal.py').write_text('raise SystemExit(1)\n')
        self.expand(DISPLAY=':test')
        self.ok('peek.sh', DISPLAY=':test')
        self.assertEqual(self.events_for('island'), ['hide', 'show', 'hide'])
        self.assertFalse((self.state / 'visible').exists())
        self.assertIn('Reveal unavailable', (self.state / 'polybar.log').read_text())

    def test_startup_exit_and_missing_ipc_are_bounded(self):
        for flags in [{'TEST_EXIT': '1'}, {'TEST_NO_IPC': '1'}]:
            started = time.monotonic()
            result = self.run_script('launch.sh', **flags)
            self.assertNotEqual(result.returncode, 0)
            self.assertLess(time.monotonic() - started, 7)
            self.assertFalse((self.state / 'bar.pid').exists())
            self.assertIn('startup', result.stderr.lower())

    def test_stale_pid_does_not_kill_an_unrelated_process(self):
        other = subprocess.Popen(['sleep', '20'])
        try:
            self.state.mkdir()
            stat = Path(f'/proc/{other.pid}/stat').read_text().rsplit(') ', 1)[1].split()
            (self.state / 'bar.pid').write_text(f'{other.pid} {stat[19]}\n')
            (self.state / 'visible').write_text('obsolete')
            self.ok('peek.sh')
            self.assertIsNone(other.poll())
            self.assertNotEqual(self.pid(), str(other.pid))
            self.assertEqual(self.events()[-1][1], 'show')
        finally:
            other.terminate()
            other.wait()

    def test_other_relative_config_is_never_stopped(self):
        other_config = self.base / 'other'
        other_config.mkdir()
        (other_config / 'config.ini').write_text('[bar/island]\n')
        other = subprocess.Popen([str(self.bin / 'polybar'), '-c', 'config.ini', 'island'],
                                 cwd=other_config, env=self.env)
        try:
            time.sleep(.1)
            self.state.mkdir()
            stat = Path(f'/proc/{other.pid}/stat').read_text().rsplit(') ', 1)[1].split()
            (self.state / 'bar.pid').write_text(f'{other.pid} {stat[19]}\n')
            result = subprocess.run(['bash', str(self.config / 'launch.sh')],
                                    cwd=self.config, env=self.env, capture_output=True,
                                    text=True, timeout=8)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIsNone(other.poll())
            self.assertNotEqual(self.pid(), str(other.pid))
        finally:
            other.terminate()
            other.wait(timeout=3)

    def test_rapid_toggles_are_serialized(self):
        self.ok('launch.sh')
        children = [subprocess.Popen(['bash', str(self.config / 'peek.sh')], env=self.env,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
                    for _ in range(6)]
        for child in children:
            _, error = child.communicate(timeout=8)
            self.assertEqual(child.returncode, 0, error)
        self.assertEqual(self.events_for('dot'), ['hide'] + ['show', 'hide'] * 3)
        self.assertEqual(self.state_name(), 'hidden')
        self.assertFalse((self.state / 'visible').exists())

    def test_old_timer_cannot_hide_new_peek_or_restarted_bar(self):
        self.expand()
        first = self.pid()
        time.sleep(1.2)
        self.ok('peek.sh')  # hide; invalidate timer 1
        self.expand()  # show dot and expand; timer 2
        time.sleep(1.2)
        self.ok('launch.sh')  # restart hidden; invalidate timer 2
        second = self.pid()
        self.assertNotEqual(first, second)
        self.expand()  # timer 3
        shown = time.monotonic()
        time.sleep(6.8)  # both obsolete timers have now expired
        self.assertTrue((self.state / 'visible').exists())
        self.assertEqual(self.events()[-1], [second, 'show'])
        while self.state_name() != 'dot' and time.monotonic() - shown < 10:
            time.sleep(.1)
        self.assertFalse((self.state / 'visible').exists())
        self.assertEqual(self.events_for('island')[-1], 'hide')
        self.assertEqual(self.state_name(), 'dot')

    def test_dot_does_not_auto_hide(self):
        self.ok('peek.sh')
        time.sleep(8.3)
        self.assertEqual(self.state_name(), 'dot')
        self.assertEqual(self.events_for('dot'), ['hide', 'show'])
        self.assertFalse((self.state / 'visible').exists())

    def test_double_click_does_not_toggle_or_restart_timer(self):
        self.expand()
        token = (self.state / 'visible').read_text()
        self.ok('peek.sh', 'expand')
        self.assertEqual((self.state / 'visible').read_text(), token)
        self.assertEqual(self.state_name(), 'expanded')
        self.assertEqual(self.events_for('island'), ['hide', 'show'])
        self.ok('peek.sh')
        self.assertEqual(self.state_name(), 'hidden')

    def test_expanded_timer_requests_120_seconds(self):
        self.expand()
        requested = self.base / 'timer-requests'
        deadline = time.monotonic() + 1
        while not requested.exists() and time.monotonic() < deadline:
            time.sleep(.01)
        self.assertEqual(requested.read_text().splitlines(), ['120'])

    def test_collapse_returns_to_dot_and_duplicate_is_ignored(self):
        self.expand()
        self.ok('peek.sh', 'collapse')
        self.assertEqual(self.state_name(), 'dot')
        self.assertFalse((self.state / 'visible').exists())
        self.assertEqual(self.events_for('island'), ['hide', 'show', 'hide'])
        self.assertEqual(self.events_for('dot'), ['hide', 'show', 'hide', 'show'])
        events = self.events()
        self.ok('peek.sh', 'collapse')
        self.assertEqual(self.events(), events)
        self.ok('peek.sh')
        self.ok('peek.sh', 'collapse')
        self.assertEqual(self.state_name(), 'hidden')

    def test_manual_collapse_invalidates_timer_before_reopening(self):
        self.expand(TEST_HOLD_SLEEP='.5')
        old_token = (self.state / 'visible').read_text()
        self.ok('peek.sh', 'collapse')
        self.ok('peek.sh', 'expand', TEST_HOLD_SLEEP='3')
        new_token = (self.state / 'visible').read_text()
        self.assertNotEqual(new_token, old_token)
        time.sleep(.6)
        self.assertEqual(self.state_name(), 'expanded')
        self.assertEqual((self.state / 'visible').read_text(), new_token)
        self.ok('peek.sh', 'collapse')

    def test_stale_click_while_hidden_is_ignored(self):
        self.ok('launch.sh')
        self.ok('peek.sh', 'expand')
        self.assertEqual(self.state_name(), 'hidden')
        self.assertEqual(self.events_for('dot'), ['hide'])
        self.assertEqual(self.events_for('island'), ['hide'])

    def test_missing_island_recovers_when_dot_is_clicked(self):
        self.ok('peek.sh')
        first = self.pid()
        os.kill(int(first), signal.SIGKILL)
        self.ok('peek.sh', 'expand')
        self.assertNotEqual(self.pid(), first)
        self.assertEqual(self.state_name(), 'expanded')

    def test_missing_dot_recovers_on_next_toggle(self):
        self.ok('launch.sh')
        old = (self.state / 'dot.pid').read_text().split()[0]
        os.kill(int(old), signal.SIGKILL)
        self.ok('peek.sh')
        self.assertNotEqual((self.state / 'dot.pid').read_text().split()[0], old)
        self.assertEqual(self.state_name(), 'dot')

    def test_shutdown_timeout_preserves_the_owned_pid(self):
        self.ok('launch.sh', TEST_IGNORE_TERM='1')
        pid = self.pid()
        started = time.monotonic()
        result = self.run_script('launch.sh')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Timed out stopping', result.stderr)
        self.assertLess(time.monotonic() - started, 7)
        self.assertEqual(self.pid(), pid)

    def test_log_rotation_is_bounded(self):
        self.ok('launch.sh')
        (self.state / 'polybar.log').write_text('x' * 65536)
        code = f'source "{self.config}/scripts/common.sh"; polybar_runtime_init; polybar_log rotated'
        subprocess.run(['bash', '-c', code], env=self.env, check=True)
        self.assertEqual((self.state / 'polybar.log.1').stat().st_size, 65536)
        self.assertIn('rotated', (self.state / 'polybar.log').read_text())


class ModuleScriptTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='polybar-module-')
        self.bin = Path(self.temp.name)
        self.env = dict(os.environ, PATH=str(self.bin) + os.pathsep + os.environ['PATH'])

    def tearDown(self):
        self.temp.cleanup()

    def stub(self, name, body):
        p = self.bin / name
        p.write_text('#!/usr/bin/env bash\n' + body + '\n')
        p.chmod(0o755)

    def script(self, name):
        return subprocess.run(['bash', str(CONFIG / 'scripts' / name)], env=self.env,
                              capture_output=True, text=True, timeout=3)

    def test_mic_active_idle_and_failure(self):
        for body, expected in [("printf '42\\tApp\\n'", '󰍬%{O8}On\n'), ('exit 0', ''), ('exit 1', '')]:
            self.stub('pactl', body)
            result = self.script('mic.sh')
            self.assertEqual(result.stdout, expected)
            self.assertEqual(result.stderr, '')
            self.assertEqual(result.returncode, 0)

    def test_gpu_without_nvidia_command_still_reports_available_data(self):
        result = subprocess.run(['/usr/bin/bash', str(CONFIG / 'scripts/gpu.sh')],
                                env=dict(self.env, PATH=str(self.bin)),
                                capture_output=True, text=True, timeout=3)
        self.assertEqual(result.returncode, 0)
        self.assertTrue(result.stdout.strip())
        self.assertNotIn('NVIDIA', result.stdout)
        self.assertEqual(result.stderr, '')

    def test_gpu_valid_invalid_failed_and_hung_query(self):
        for body, expected in [("printf ' 42 \\n'", 'NVIDIA 42%'),
                               ("printf 'N/A\\n'", None), ('exit 1', None), ('sleep 5', None)]:
            self.stub('nvidia-smi', body)
            started = time.monotonic()
            result = self.script('gpu.sh')
            self.assertEqual(result.returncode, 0)
            self.assertEqual(result.stderr, '')
            self.assertLess(time.monotonic() - started, 2)
            if expected: self.assertIn(expected, result.stdout)
            else: self.assertNotIn('NVIDIA', result.stdout)
            self.assertTrue(result.stdout.strip())


if __name__ == '__main__':
    unittest.main()
