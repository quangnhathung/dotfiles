"""Exercise real bspwm transfers on an isolated Xvfb and session bus.

Run with /usr/bin/python -B tests/expose_x11.py. Requires Xvfb in PATH.
"""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess as sp
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / 'local/.local/bin'


def command(*args, check=True):
    return sp.run(args, text=True, capture_output=True, timeout=5, check=check).stdout.strip()


def wait(test):
    end = time.monotonic() + 5
    while not test():
        if time.monotonic() > end:
            raise AssertionError(f'Timed out at line {test.__code__.co_firstlineno}')
        time.sleep(.03)


def fixture():
    import gi
    gi.require_version('Gtk', '4.0')
    from gi.repository import Gtk, GLib
    Gtk.init()
    window = Gtk.Window(title=sys.argv[2] if len(sys.argv) > 2 else 'Ghi chú', decorated=False)
    window.set_child(Gtk.Label(label='Window Exposé'))
    window.present()
    GLib.MainLoop().run()


def stop(proc):
    if proc.poll() is None:
        proc.terminate()
        proc.wait(timeout=5)


def exercise(folder):
    assert os.environ['XDG_RUNTIME_DIR'] == str(folder)
    assert os.environ['BSPWM_SOCKET'] == str(folder / 'wm.sock')
    assert os.environ['XAUTHORITY'] == str(folder / 'auth')

    def x(*args):
        return command('xdotool', *args, check=False)

    def visible():
        return x('search', '--onlyvisible', '--name', '^WindowExpose$')

    def toggle():
        was_open = bool(visible())
        x('key', 'super+o')
        wait(lambda: bool(visible()) != was_open)
        time.sleep(.35)

    def drag(target, source=640):
        x('mousemove', str(source), '520', 'mousedown', '1', 'sleep', '.06',
          'mousemove', str(target), '42', 'sleep', '.09', 'mouseup', '1')
        time.sleep(.45)

    def select_tab(xpos):
        x('mousemove', str(xpos), '42', 'click', '1')
        time.sleep(.4)

    def bubble():
        return json.loads((folder / 'window-bubble.json').read_text())

    def node():
        return json.loads(command('bspc', 'query', '-T', '-n', wid))

    def desktop():
        return command('bspc', 'query', '-D', '-n', wid, '--names')

    with ExitStack() as stack:
        def start(*args):
            proc = sp.Popen(args)
            stack.callback(stop, proc)
            return proc

        start('bspwm', '-c', '/bin/true')
        wait(lambda: (folder / 'wm.sock').exists())
        command('bspc', 'monitor', '-d', 'I', 'II', 'III')
        command('bspc', 'config', 'focus_follows_pointer', 'true')
        assert x('getdisplaygeometry') == '1280 1024'
        start('sxhkd', '-c', str(ROOT / 'sxhkd/.config/sxhkd/sxhkdrc'))
        client = start(sys.executable, '-B', __file__, 'fixture')
        wait(lambda: x('search', '--onlyvisible', '--name', '^Ghi chú$'))
        wid = command('bspc', 'query', '-N', '-n', 'focused.window')
        daemon = start(BIN / 'window-bubble', '--daemon')
        wait(lambda: (folder / 'window-bubble.json').exists())
        # The focused window starts in the middle, with the other on the left.
        second = start(sys.executable, '-B', __file__, 'fixture', 'Editor')
        wait(lambda: x('search', '--onlyvisible', '--name', '^Editor$'))
        wait(lambda: command('bspc', 'query', '-N', '-n', 'focused.window') != wid)
        toggle()
        x('click', '--repeat', '3', '--delay', '42', '5')
        time.sleep(.3)
        x('key', 'Return')
        wait(lambda: not visible() and command('bspc', 'query', '-N', '-n', 'focused.window') == wid)
        toggle()
        x('mousemove', '210', '520', 'click', '1')
        wait(lambda: not visible() and command('bspc', 'query', '-N', '-n', 'focused.window') != wid)
        toggle()
        drag(658, source=210)  # I, II, III, Void
        assert desktop() == 'III' and visible()
        assert command('bspc', 'query', '-D', '-d', 'focused', '--names') == 'I'
        stop(second)
        select_tab(658)  # III
        drag(715)
        assert node()['hidden'] and bubble()['slots'][0]['id'] == int(wid, 16)
        toggle()
        daemon.kill()
        daemon.wait()
        start(BIN / 'window-bubble', '--daemon')
        wait(lambda: x('search', '--onlyvisible', '--name', '^WindowBubble$'))
        toggle()
        select_tab(715)  # Void
        x('type', 'ghi chu void')
        time.sleep(.3)
        x('key', 'Return')
        wait(lambda: not visible() and bubble()['opened'] == int(wid, 16))
        wait(lambda: node()['sticky'] and not node()['hidden'])
        toggle()
        select_tab(715)
        command(BIN / 'window-bubble', '--off')
        drag(609)
        assert visible() and not bubble()['slots'] and desktop() == 'II'
        assert not node()['sticky'] and not node()['hidden']
        assert node()['client']['state'] == 'tiled' and node()['client']['layer'] == 'normal'
        select_tab(609)  # II
        drag(715)
        assert not bubble()['slots'] and not node()['hidden']
        command(BIN / 'window-bubble', '--on')
        drag(715)
        assert node()['hidden']
        stop(client)
        wait(lambda: not bubble()['slots'])
        toggle()
        print('PASS: hotkey, move, Void, crash recovery, search, open, off/on, release, removal')


def main():
    with tempfile.TemporaryDirectory() as directory:
        folder = Path(directory)
        env = dict(os.environ, HOME=directory, XDG_RUNTIME_DIR=directory, GTK_A11Y='none',
                   XDG_STATE_HOME=str(folder / 'state'), XDG_CACHE_HOME=str(folder / 'cache'),
                   XDG_CONFIG_HOME=str(folder / 'config'), GSK_RENDERER='cairo', GDK_BACKEND='x11',
                   GDK_DISABLE='gl,vulkan', GIO_USE_VFS='local',
                   BSPWM_SOCKET=str(folder / 'wm.sock'), XAUTHORITY=str(folder / 'auth'))
        env.pop('DBUS_SESSION_BUS_ADDRESS', None)
        (folder / '.local').mkdir()
        (folder / '.local/bin').symlink_to(BIN)
        display = next(n for n in range(300, 900) if not Path(f'/tmp/.X{n}-lock').exists()
                       and not Path(f'/tmp/.X11-unix/X{n}').exists())
        env['DISPLAY'] = f':{display}'
        (folder / 'auth').touch(mode=0o600)
        sp.run(['xauth', 'add', env['DISPLAY'], '.', secrets.token_hex(16)], env=env, check=True)
        server = sp.Popen(['Xvfb', env['DISPLAY'], '-screen', '0', '1280x1024x24', '-nolisten', 'tcp',
                           '-auth', env['XAUTHORITY']], env=env)
        try:
            wait(lambda: server.poll() is None and Path(f'/tmp/.X11-unix/X{display}').exists())
            sp.run(['dbus-run-session', '--', sys.executable, '-B', __file__, 'exercise', directory],
                   check=True, env=env)
        finally:
            stop(server)


if __name__ == '__main__':
    if sys.argv[1:2] == ['fixture']:
        fixture()
    elif sys.argv[1:2] == ['exercise']:
        exercise(Path(sys.argv[2]))
    elif shutil.which('Xvfb'):
        main()
    else:
        sys.exit('Install xorg-server-xvfb for this test.')
