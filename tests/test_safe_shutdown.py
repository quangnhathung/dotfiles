"""safe-shutdown against fake commands: it must never reach the real systemctl."""
from pathlib import Path
import os
import shutil
import subprocess
import tempfile
import time
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'local/.local/bin/safe-shutdown'
# "windows" and "log" live in $FAKE. Window 0xB belongs to the app process in $FAKE/app.
STUBS = {
    'bspc': 'if [ "$1" = query ]; then cat "$FAKE/windows"; else echo "close $2" >>"$FAKE/log"; '
            '[ -e "$FAKE/stubborn" ] || sed -i "/$2/d" "$FAKE/windows"; fi',
    'xdotool': 'case $1 in getwindowpid) [ "$2" = 0xB ] && cat "$FAKE/app";; *) echo "name $2";; esac',
    'pgrep': 'if [ "$2" = pacman ]; then [ -e "$FAKE/pacman" ]; else cat "$FAKE/app"; fi',
    'notify-send': 'echo "notify $*" >>"$FAKE/log"',
    'systemctl': 'echo "systemctl $*" >>"$FAKE/log"',
    'sync': ':', 'kew-ui': 'echo "kew $*" >>"$FAKE/log"', 'window-bubble': 'echo "bubble $*" >>"$FAKE/log"',
}


class SafeShutdownTests(unittest.TestCase):
    def setUp(self):
        self.fake = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.fake)
        (self.fake / 'desktop').mkdir()
        (self.fake / 'session').mkdir()
        for name, body in STUBS.items():
            folder = self.fake / 'desktop' if name in ('kew-ui', 'window-bubble') else self.fake
            (folder / name).write_text(f'#!/bin/sh\n{body}\n')
            (folder / name).chmod(0o755)
        shutil.copy(SCRIPT, self.fake / 'session/safe-shutdown')
        (self.fake / 'safe-shutdown').symlink_to('session/safe-shutdown')
        # An app that takes its window down when asked to quit, like Chrome.
        self.app = subprocess.Popen(['sh', '-c', 'trap \'sed -i /0xB/d "$FAKE/windows"; echo quit >>"$FAKE/log"; exit\' TERM; '
                                     'touch "$FAKE/ready"; while :; do sleep 0.05; done'], env={**os.environ, 'FAKE': str(self.fake)})
        self.addCleanup(self.app.wait)
        self.addCleanup(self.app.kill)
        (self.fake / 'app').write_text(f'{self.app.pid}\n')
        (self.fake / 'windows').write_text('0xA\n0xB\n')
        while not (self.fake / 'ready').exists():
            time.sleep(0.01)

    def run_script(self, option='--detached'):
        env = {**os.environ, 'PATH': f'{self.fake}:/usr/bin', 'FAKE': str(self.fake), 'SAFE_SHUTDOWN_WAIT': '1'}
        done = subprocess.run([self.fake / 'safe-shutdown', option], env=env, capture_output=True, text=True, timeout=15)
        time.sleep(0.1)  # the bubble is called in the background
        log = self.fake / 'log'
        return done, log.read_text() if log.exists() else ''

    def reap(self):
        # The test is the app's parent; collect it so the script sees it gone.
        import threading
        threading.Thread(target=self.app.wait, daemon=True).start()

    def test_closes_everything_then_powers_off(self):
        self.reap()
        done, log = self.run_script()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('quit', log)
        self.assertIn('close 0xA', log)
        self.assertIn('kew --stop', log)
        self.assertNotIn('close 0xB', log)  # told to quit as a whole, not window by window
        self.assertTrue(log.endswith('systemctl poweroff\n'), log)

    def test_unsaved_window_keeps_the_machine_on(self):
        self.reap()
        (self.fake / 'stubborn').touch()
        done, log = self.run_script()
        self.assertEqual(done.returncode, 1)
        self.assertNotIn('systemctl', log)
        self.assertIn('name 0xA', log)
        self.assertIn('bubble --release-all', log)

    def test_nothing_is_touched_while_pacman_runs(self):
        (self.fake / 'pacman').touch()
        done, log = self.run_script()
        self.assertEqual(done.returncode, 1)
        self.assertNotIn('systemctl', log)
        self.assertNotIn('close', log)
        self.assertIsNone(self.app.poll())

    def test_dry_run_only_prints(self):
        done, log = self.run_script('--dry-run')
        self.assertIn(f'quit   {self.app.pid}', done.stdout)
        self.assertIn('close  0xA', done.stdout)
        self.assertEqual(log, '')
        self.assertIsNone(self.app.poll())


if __name__ == '__main__':
    unittest.main()
