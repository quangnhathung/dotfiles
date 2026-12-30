"""Public commands must work from a checkout and a per-file Stow install."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / 'local/.local/bin'
SCRIPTS = ROOT / 'local/scripts'


def commands():
    return [p for p in SCRIPTS.glob('*/*') if p.is_file() and p.suffix in ('', '.sh')]


class LocalCommandsTests(unittest.TestCase):
    def test_command_links_are_relative_and_executable(self):
        for source in commands():
            with self.subTest(source=source.name):
                link = BIN / source.name
                self.assertFalse(link.readlink().is_absolute())
                self.assertEqual(link.resolve(strict=True), source)
                self.assertTrue(os.access(link, os.X_OK))

    @unittest.skipUnless(shutil.which('stow'), 'GNU Stow is required')
    def test_stow_installs_only_commands_and_leaves_personal_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            target = home / '.local/bin'
            target.mkdir(parents=True)
            personal = target / 'codex'
            personal.write_text('keep')
            stow = ['stow', '--no-folding', '-d', ROOT, '-t', home]
            for action in ('-S', '-R'):
                subprocess.run([*stow, action, 'local'], check=True, cwd=home)
                self.assertFalse((home / 'scripts').exists())
                links = {p.name: p.resolve(strict=True) for p in target.iterdir() if p.is_symlink()}
                self.assertEqual(links, {p.name: p for p in commands()})
            subprocess.run([*stow, '-D', 'local'], check=True, cwd=home)
            self.assertEqual(list(target.iterdir()), [personal])
            self.assertEqual(personal.read_text(), 'keep')
