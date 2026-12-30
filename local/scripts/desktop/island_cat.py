"""Pixel cat for the Dynamic Island: moods, clicks, affection and strolls."""
import ctypes
import json
import math
import os
from pathlib import Path
import random
import time

import cairo
import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Gdk', '4.0')
from gi.repository import Gdk, GLib, GObject, Gtk

SAVE = Path(os.environ.get('XDG_CACHE_HOME', Path.home() / '.cache')) / 'island-cat.json'
STROLL_TITLE = 'IslandCat'
BREAK_AFTER = 50 * 60   # seconds of continuous work before the cat steps in
BREAK_REST = 5 * 60     # this long without input counts as a break
LONELY, FOND = 20, 70   # affection thresholds (0-100)
NEAR_PX = 260           # the eyes follow a pointer this close
ANTICS = ('lick', 'stretch', 'butterfly', 'roll', 'stroll')

CAT_FRAME_MS = 150
CAT_RUN_CPU = 50  # percent of all cores
CAT_REACTION_FRAMES = 14  # about 2 s
CAT_LOOK_FRAMES = 10      # about 1.5 s
CAT_DASH_FRAMES = 5       # running off, and back
CAT_FLEE_FRAMES = 20 + 2 * CAT_DASH_FRAMES  # 3 s away in between
TYPE_WINDOW = 1.5   # seconds of key presses that set the pace
FAST_KEYS = 6       # presses in that window that make the cat run
TYPE_REST = 3.0     # seconds without a key before the cat stops
TYPE_TIRED = 8.0    # typed at least this long: it yawns when you stop
FOODS = {'fish': ('png', 'jpg', 'jpeg', 'gif', 'webp', 'bmp', 'svg'),
         'book': ('pdf', 'epub', 'djvu', 'mobi'),
         'box': ('zip', 'tar', 'gz', 'xz', 'bz2', 'zst', '7z', 'rar')}
# Pixel art, 20x12 cells of 2 px: o fur, d eyes, z snore, n music note.
# Black and white: a black cat would vanish on the island, so white fur and black eyes.
CAT_COLORS = {'o': (1.0, 1.0, 1.0), 'd': (0.0, 0.0, 0.0),
              'z': (1.0, 1.0, 1.0), 'n': (1.0, 1.0, 1.0)}
# Treats drawn above the head while it eats: 7x3 cells, pasted at column 13.
FOOD_SPRITES = {'fish': ('.ooo..o', 'oodooo.', '.ooo..o'),
                'book': ('ooooooo', 'oddoddo', 'ooooooo'),
                'box': ('ooooooo', 'ooodooo', 'ooooooo')}
CAT_SPRITES = {
    'hungry': (
        ('....................',
         '....................',
         '..............ooo...',
         '................o...',
         '...............o....',
         '...........o...o....',
         '...........oo...oo..',
         '...........ooooooo..',
         '...........oddoddo..',
         '....oooooooooooooo..',
         '..ooooooooooooooooo.',
         '.ooooooooooooooooooo'),
        ('....................',
         '....................',
         '....................',
         '....................',
         '...............o....',
         '...........o.....o..',
         '...........oo...oo..',
         '...........ooooooo..',
         '...........oddoddo..',
         '....oooooooooooooo..',
         '..ooooooooooooooooo.',
         '.ooooooooooooooooooo'),
    ),
    'nightcap': (
        ('....................',
         '..............oo....',
         '.............oooooo.',
         '............oooo..o.',
         '...........oooooooo.',
         '...........ooooooo..',
         '......ooooooooooooo.',
         '....ooooooooooooooo.',
         '...oooooooooddoooddo',
         '...ooooooooooooooooo',
         '..ooooooooooooooooo.',
         '..oooooooooooooooo..'),
    ),
    'camera': (
        ('...o.....o..........',
         '...oo...oo..........',
         '...ooooooo..........',
         '...odooodo..........',
         '...ooooooo...oo.....',
         '....ooooo..oooooooo.',
         '......ooooooooddooo.',
         '.....ooooooooodddoo.',
         '....oooooooooooddoo.',
         '....ooooooooooooooo.',
         '....ooooooooo.......',
         '....oo.ooo.oooooo...'),
        ('...o.....o..........',
         '...oo...oo......o...',
         '...ooooooo.....ooo..',
         '...odooodo......o...',
         '...ooooooo...oo.....',
         '....ooooo..oooooooo.',
         '......ooooooooddooo.',
         '.....ooooooooodddoo.',
         '....oooooooooooddoo.',
         '....ooooooooooooooo.',
         '....ooooooooo.......',
         '....oo.ooo.oooooo...'),
    ),
    'carry': (
        ('....................',
         '............o.....o.',
         '.o..........oo...oo.',
         '.o..........ooooooo.',
         '.o..........oodoodo.',
         '.o..........ooooooo.',
         '..ooooooooooooooooo.',
         '...oooooooooooooooo.',
         '...ooooooooooooo.dd.',
         '....oo.oo....oo.oooo',
         '.....ooo......oooddo',
         '................oooo'),
        ('....................',
         '....................',
         '............o.....o.',
         '..o.........oo...oo.',
         '.o..........ooooooo.',
         '.o..........oodoodo.',
         '.o..........ooooooo.',
         '..ooooooooooooooooo.',
         '...oooooooooooooooo.',
         '...ooooooooooooooooo',
         '..oo..oo....oo..oddo',
         '.oo....oo..oo...oooo'),
    ),
    'roll': (
        ('....................',
         '....................',
         '....................',
         '.....oo....oo.......',
         '.....oo....oo.......',
         '......oo....oo......',
         '...oooooooooooo.o.o.',
         '..ooooooooooooooooo.',
         '.ooooooooooooooddod.',
         'o.ooooooooooooooooo.',
         'o..ooooooooooooooo..',
         '....................'),
        ('....................',
         '....................',
         '....................',
         '......oo....oo......',
         '.....oo....oo.......',
         '.....oo....oo.......',
         '...oooooooooooo.o.o.',
         '..ooooooooooooooooo.',
         '.ooooooooooooooddod.',
         '.oooooooooooooooooo.',
         'o..ooooooooooooooo..',
         'o...................'),
    ),
    'lick': (
        ('...o.....o..........',
         '...oo...oo..........',
         '...ooooooo..........',
         '...oddoddo..........',
         '...ooooooo..........',
         '....ooooooo.........',
         '......oooooo........',
         '.....oooooooo....o..',
         '....ooooooooo.....o.',
         '....ooooooooo.....o.',
         '....ooooooooo....o..',
         '....oo.ooo.oooooo...'),
        ('....................',
         '...o.....o..........',
         '...oo...oo..........',
         '...ooooooo..........',
         '...oddoddooo........',
         '...ooooooooo........',
         '....ooooooooo.......',
         '.....oooooooo....o..',
         '....ooooooooo.....o.',
         '....ooooooooo.....o.',
         '....ooooooooo....o..',
         '....oo.ooo.oooooo...'),
    ),
    'stretch': (
        ('....................',
         '..o.................',
         '.o..................',
         '.o...ooo............',
         '.oooooooo...........',
         '..ooooooooo.........',
         '..oooooooooo.o.....o',
         '..oooooooooooooo.ooo',
         '..oo....oooooooooooo',
         '..oo......oooooddodd',
         '..oo.......ooooooooo',
         '.ooo......oooooooooo'),
    ),
    'butterfly': (
        ('...o.....o..........',
         '...oo...oo....o...o.',
         '...ooooooo....oo.oo.',
         '...ooodood.....ooo..',
         '...ooooooo....oo.oo.',
         '....ooooo.....o...o.',
         '......oooooo........',
         '.....oooooooo....o..',
         '....ooooooooo.....o.',
         '....ooooooooo.....o.',
         '....ooooooooo....o..',
         '....oo.ooo.oooooo...'),
        ('...o.....o.....o.o..',
         '...oo...oo.....ooo..',
         '...ooooooo......o...',
         '...ooodood.....ooo..',
         '...ooooooo.....o.o..',
         '....ooooo...........',
         '......oooooo........',
         '.....oooooooo....o..',
         '....ooooooooo.....o.',
         '....ooooooooo.....o.',
         '....ooooooooo....o..',
         '....oo.ooo.oooooo...'),
    ),
    'yawn': (
        ('...o.....o..........',
         '...oo...oo..........',
         '...ooooooo..........',
         '...oddoddo..........',
         '...oodddoo..........',
         '....odddo...........',
         '......oooooo........',
         '.....oooooooo....o..',
         '....ooooooooo.....o.',
         '....ooooooooo.....o.',
         '....ooooooooo....o..',
         '....oo.ooo.oooooo...'),
    ),
    'sulk': (
        ('...o.....o..........',
         '...oo...oo..........',
         '...ooooooo..........',
         '...ooooooo..........',
         '...ooooooo..........',
         '....ooooo...........',
         '....ooooooo.........',
         '...ooooooooo........',
         '..ooooooooooo.......',
         '..ooooooooooo.......',
         '..ooooooooooo.......',
         '...ooooooooooooooo..'),
    ),
    'block': (
        ('...o.....o..........',
         '...oo...oo......oo..',
         '...ooooooo......oo..',
         'oo.odooodo.oo...oo..',
         'oo.ooooooo.oo...oo..',
         '.oo.ooooo.oo........',
         '..ooooooooo.....oo..',
         '.....ooooo..........',
         '....ooooooo.........',
         '....ooooooo.........',
         '....ooooooo.........',
         '....oo...oo.........'),
        ('...o.....o..........',
         'oo.oo...oo.oo...oo..',
         'oo.ooooooo.oo...oo..',
         '.ooodooodooo....oo..',
         '..ooooooooo.....oo..',
         '....ooooo...........',
         '.....ooooo......oo..',
         '.....ooooo..........',
         '....ooooooo.........',
         '....ooooooo.........',
         '....ooooooo.........',
         '....oo...oo.........'),
    ),
    'wake': (
        ('...o.....o.....oo...',
         '...oo...oo.....oo...',
         '...ooooooo.....oo...',
         '...odooodo.....oo...',
         '...ooooooo..........',
         '....ooooo......oo...',
         '..oooooooooo........',
         '.oooooooooooo....oo.',
         '.oooooooooooo.....oo',
         '..ooooooooooo....oo.',
         '..oo.......oooooo...',
         '..oo.......oo.......'),
        ('...o.....o.....oo...',
         '...ooooooo.....oo...',
         '...odooodo.....oo...',
         '...ooooooo.....oo...',
         '....ooooo...........',
         '..oooooooooo...oo...',
         '.oooooooooooo....oo.',
         '.oooooooooooo.....oo',
         '..ooooooooooo....oo.',
         '..oo.......oooooo...',
         '....................',
         '....................'),
    ),
    'look': (
        ('....................',
         '...........o.....o..',
         '...........oo...oo..',
         '...........ooooooo..',
         '...........odooodo..',
         '...........odooodo..',
         '...........ooooooo..',
         '.....oooooooooooo...',
         '...ooooooooooooooo..',
         '...ooooooooooooooo..',
         '..oooooooooooooooo..',
         '..oooooooooooooooo..'),
    ),
    'happy': (
        ('...o.....o..........',
         '...oo...oo....oo.oo.',
         '...ooooooo...ooooooo',
         '...oddoddo....ooooo.',
         '...ooooooo.....ooo..',
         '....ooooo.......o...',
         '......oooooo........',
         '.....oooooooo....o..',
         '....ooooooooo.....o.',
         '....ooooooooo.....o.',
         '....ooooooooo....o..',
         '....oo.ooo.oooooo...'),
        ('...o.....o....oo.oo.',
         '...oo...oo...ooooooo',
         '...ooooooo....ooooo.',
         '...oddoddo.....ooo..',
         '...ooooooo......o...',
         '....ooooo...........',
         '......oooooo........',
         '.....oooooooo.....o.',
         '....ooooooooo......o',
         '....ooooooooo.....o.',
         '....ooooooooo....o..',
         '....oo.ooo.oooooo...'),
    ),
    'eat': (
        ('....................',
         '....................',
         '....................',
         '........o.....o.....',
         '.o......oo...oo.....',
         'o.......ooooooo.....',
         'o.......oddoddo.....',
         '.oooooooooooooo.....',
         '..ooooooooooooo.....',
         '..oooooooooooo.ooo.o',
         '..oo..oo....oo.odooo',
         '..oo..oo....oo.ooo.o'),
        ('....................',
         '....................',
         '....................',
         '....................',
         '.o......o.....o.....',
         'o.......oo...oo.....',
         'o.......ooooooo.....',
         '.oooooooooooooo.....',
         '..ooooooddoddoo.....',
         '..oooooooooooo..oo.o',
         '..oo..oo....oo..dooo',
         '..oo..oo....oo..oo.o'),
    ),
    'sleep': (
        ('...............zzzz.',
         '.................z..',
         '................z...',
         '...............zzzz.',
         '...........o.....o..',
         '...........oo...oo..',
         '......ooooooooooooo.',
         '....ooooooooooooooo.',
         '...oooooooooddoooddo',
         '...ooooooooooooooooo',
         '..ooooooooooooooooo.',
         '..oooooooooooooooo..'),
        ('............zzzz....',
         '..............z.....',
         '.............z......',
         '............zzzz....',
         '...........o.....o..',
         '...........oo...oo..',
         '...........ooooooo..',
         '.....oooooooooooooo.',
         '...oooooooooddoooddo',
         '...ooooooooooooooooo',
         '..ooooooooooooooooo.',
         '..oooooooooooooooo..'),
    ),
    'run': (
        ('....................',
         '....................',
         '............o.....o.',
         '..o.........oo...oo.',
         '.o..........ooooooo.',
         '.o..........oodoodo.',
         '.o..........ooooooo.',
         '..oooooooooooooooo..',
         '...oooooooooooooo...',
         '...oooooooooooooo...',
         '..oo..oo....oo..oo..',
         '.oo....oo..oo....oo.'),
        ('....................',
         '............o.....o.',
         '.o..........oo...oo.',
         '.o..........ooooooo.',
         '.o..........oodoodo.',
         '.o..........ooooooo.',
         '..oooooooooooooooo..',
         '...oooooooooooooo...',
         '...oooooooooooooo...',
         '....oo.oo....oo.oo..',
         '.....ooo......ooo...',
         '....................'),
    ),
    'dance': (
        ('...o.....o..........',
         '...oo...oo......nnn.',
         '...ooooooo......n...',
         '...odooodo......n...',
         '...ooooooo....nnn...',
         '....ooooo.....nnn...',
         '......oooooo........',
         '.....oooooooo....o..',
         '....ooooooooo.....o.',
         '....ooooooooo.....o.',
         '....ooooooooo....o..',
         '....oo.ooo.oooooo...'),
        ('.......o.....o...nnn',
         '.......oo...oo...n..',
         '.......ooooooo...n..',
         '.......odooodo.nnn..',
         '.......ooooooo.nnn..',
         '........ooooo.......',
         '......oooooo......o.',
         '.....oooooooo......o',
         '....ooooooooo......o',
         '....ooooooooo.....o.',
         '....ooooooooo....o..',
         '....oo.ooo.oooooo...'),
    ),
}

def _jump(rows):
    body = [r[:13] + '.' * 7 for r in rows]
    return tuple(body), tuple(body[1:] + ['.' * 20])


CAT_SPRITES['type'] = _jump(CAT_SPRITES['happy'][0])


def cpu_times():
    """(busy, total) jiffies from /proc/stat, or None."""
    try:
        values = [int(v) for v in Path('/proc/stat').read_text().split('\n', 1)[0].split()[1:9]]
    except (OSError, ValueError):
        return None
    return sum(values) - values[3] - values[4], sum(values)  # minus idle and iowait


def pet_reaction(clicks, now, window=3.0, limit=5):
    """Record a click in clicks (times); too many in a row scare the cat away."""
    clicks[:] = [t for t in clicks if now - t < window] + [now]
    if len(clicks) < limit:
        return 'happy'
    clicks.clear()
    return 'flee'


def flee_offset(left):
    """Cat x offset with left frames of its escape to go; None while it is away."""
    gone = CAT_FLEE_FRAMES - left
    if gone < CAT_DASH_FRAMES:
        return gone * 8          # runs out to the right
    if left <= CAT_DASH_FRAMES:
        return -left * 8         # and comes back from the left
    return None


def food_kind(name):
    """'fish', 'book' or 'box' for a dropped file name, else None (plain food)."""
    ext = str(name).rsplit('.', 1)[-1].lower()
    return next((kind for kind, exts in FOODS.items() if ext in exts), None)


class Typing:
    """Typing pace from the X idle timer: idle dropping while the pointer stays put is a key press.

    shortcut: a click or scroll without moving the pointer counts as a key, fine for a pet.
    """

    def __init__(self):
        self.idle = self.pointer = self.since = self.last = None
        self.hits, self.beats = [], 0

    def update(self, idle, pointer, now):
        """(pace, tired): pace is None, 'slow' or 'fast'; tired once when a long stretch of typing ends."""
        if idle is not None and self.idle is not None and idle <= self.idle and pointer == self.pointer:
            self.hits.append(now)
            self.beats += 1
            self.since = now if self.since is None else self.since
            self.last = now
        self.idle, self.pointer = idle, pointer
        self.hits = [t for t in self.hits if now - t < TYPE_WINDOW]
        tired = False
        if self.since is not None and now - self.last > TYPE_REST:
            tired, self.since = self.last - self.since >= TYPE_TIRED, None
        return (('fast' if len(self.hits) >= FAST_KEYS else 'slow') if self.hits else None), tired


def cat_mood(cpu_pct, music, *, recording=False, looking=False, focus=False,
             hungry=False, lonely=False, night=False, typing=None):
    """What the cat does when nothing else has happened to it, most important first."""
    asleep = 'nightcap' if night else 'sleep'
    if recording:
        return 'camera'
    if looking and not lonely:
        return 'look'
    if focus:           # a timer is running: keep quiet
        return asleep
    if cpu_pct >= CAT_RUN_CPU:
        return 'run'
    if hungry:
        return 'hungry'
    if music:
        return 'dance'
    if typing:          # only a cat with nothing better to do follows your keys
        return 'run' if typing == 'fast' else 'type'
    return 'sulk' if lonely else asleep


def shift_eyes(rows, dx):
    """Move the dark pixels dx cells sideways, wherever there is fur to move onto."""
    out = []
    for row in rows:
        cells = list(row)
        eyes = [x for x, c in enumerate(cells) if c == 'd']
        for x in eyes:
            cells[x] = 'o'
        for x in eyes:
            cells[x + dx if 0 <= x + dx < len(cells) and cells[x + dx] == 'o' else x] = 'd'
        out.append(''.join(cells))
    return out


def decayed(score, seconds):
    """Affection fades by 2 points an hour."""
    return max(0.0, score - max(0.0, seconds) / 1800)


class Affection:
    def __init__(self, path=SAVE):
        self.path = path
        try:
            data = json.loads(path.read_text())
            self.score, self.at = float(data['score']), float(data['at'])
        except (OSError, ValueError, KeyError, TypeError):
            self.score, self.at = 50.0, time.time()

    def value(self):
        return decayed(self.score, time.time() - self.at)

    def add(self, points):
        self.score, self.at = max(0.0, min(100.0, self.value() + points)), time.time()
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps({'score': self.score, 'at': self.at}))
        except OSError:
            pass


class BreakClock:
    """True once per BREAK_AFTER seconds of work with no rest in between."""

    def __init__(self):
        self.since = None

    def update(self, idle, now):
        if idle >= BREAK_REST:
            self.since = None
            return False
        if self.since is None:
            self.since = now
        if now - self.since < BREAK_AFTER:
            return False
        self.since = now
        return True


class _XssInfo(ctypes.Structure):
    _fields_ = [('window', ctypes.c_ulong), ('state', ctypes.c_int), ('kind', ctypes.c_int),
                ('since', ctypes.c_ulong), ('idle', ctypes.c_ulong), ('mask', ctypes.c_ulong)]


class X11:
    """The few Xlib calls the cat needs, on the island's own display connection."""

    def __init__(self, lib, dpy):
        self.lib, self.dpy = lib, dpy
        lib.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
        lib.XDefaultRootWindow.restype = ctypes.c_ulong
        lib.XQueryPointer.argtypes = [ctypes.c_void_p, ctypes.c_ulong] + [ctypes.c_void_p] * 7
        lib.XMoveWindow.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int, ctypes.c_int]
        self.root = lib.XDefaultRootWindow(dpy)
        try:
            self.xss = ctypes.CDLL('libXss.so.1')
            self.xss.XScreenSaverQueryInfo.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p]
        except OSError:
            self.xss = None

    def pointer(self):
        ids = [ctypes.c_ulong(), ctypes.c_ulong()]
        ints = [ctypes.c_int() for _ in range(4)]
        mask = ctypes.c_uint()
        ok = self.lib.XQueryPointer(self.dpy, self.root, *map(ctypes.byref, ids + ints + [mask]))
        return (ints[0].value, ints[1].value) if ok else None

    def idle_seconds(self):
        info = _XssInfo()
        if self.xss is None or not self.xss.XScreenSaverQueryInfo(self.dpy, self.root, ctypes.byref(info)):
            return None
        return info.idle / 1000

    def move(self, window, x, y):
        self.lib.XMoveWindow(self.dpy, window, x, y)
        self.lib.XRaiseWindow(self.dpy, window)
        self.lib.XFlush(self.dpy)


def paint(cr, rows, flip=False):
    cr.set_antialias(cairo.ANTIALIAS_NONE)
    for y, row in enumerate(rows):
        for x, pixel in enumerate(row[::-1] if flip else row):
            if pixel != '.':
                cr.set_source_rgb(*CAT_COLORS[pixel])
                cr.rectangle(x * 2, y * 2, 2, 2)
                cr.fill()


class Stroll:
    """The cat leaves the island, walks along the top edge to the screen corner and back.

    home() -> (screen left, y, start x), or None when it must not be out.
    """
    SPEED = 12  # pixels per frame

    def __init__(self, home, x11):
        self.home, self.x11 = home, x11
        self.window = self.area = None
        self.x, self.step_x, self.frame = 0, 0, 0

    @property
    def walking(self):
        return self.step_x != 0

    def start(self):
        place = self.home()
        if place is None or self.x11 is None:
            return
        if self.window is None:
            self.window = Gtk.Window(title=STROLL_TITLE, decorated=False, resizable=False, focusable=False)
            self.area = Gtk.DrawingArea(content_width=40, content_height=24)
            self.area.set_draw_func(lambda _a, cr, *_: paint(
                cr, CAT_SPRITES['run'][self.frame % 2], flip=self.step_x < 0))
            self.window.set_child(self.area)
            self.window.realize()
            self.window.get_surface().set_input_region(cairo.Region())  # clicks pass through
        _left, y, self.x = place
        self.step_x = -self.SPEED
        self.window.set_visible(True)
        self.x11.move(self.window.get_surface().get_xid(), self.x, y)

    def step(self):
        place = self.home()
        if place is None:
            return self.stop()
        left, y, home_x = place
        self.frame += 1
        self.x += self.step_x
        if self.x <= left:
            self.x, self.step_x = left, self.SPEED
        elif self.step_x > 0 and self.x >= home_x:
            return self.stop()
        self.x11.move(self.window.get_surface().get_xid(), self.x, y)
        self.area.queue_draw()

    def stop(self):
        self.step_x = 0
        if self.window:
            self.window.set_visible(False)


class Cat:
    """The cat next to the user name; it only animates while the island is shown."""

    def __init__(self, affection=None):
        self.music = self.recording = self.focus = self.hungry = False
        self.cpu = 0.0
        self.frame = 0
        self.timer = None
        self.times = None
        self.reaction, self.reaction_left = None, 0  # what just happened to it, in frames
        self.clicks = []
        self.look_left = 0  # frames the head stays up after the pointer touched it
        self.gaze = 0       # -1, 0, 1: where the eyes point
        self.near = False
        self.next_antic = 150
        self.affection = affection or Affection()
        self.pointer = lambda: None  # -> x distance of a nearby pointer, set by the island
        self.stroll = None
        self.x11 = None     # set by the island: where the key presses are read from
        self.typing, self.pace, self.food = Typing(), None, None
        self.area = self._drawing()
        self.big = self._drawing()   # the same cat beside a popup, which hides the top row
        self.area.set_cursor_from_name('pointer')
        self.area.set_tooltip_text('Left: pet · Right: feed · Scroll: belly rub')
        click = Gtk.GestureClick(button=0)
        click.connect('pressed', self.on_click)
        self.area.add_controller(click)
        hover = Gtk.EventControllerMotion()
        hover.connect('motion', lambda *_: self.look())
        self.area.add_controller(hover)
        scroll = Gtk.EventControllerScroll.new(Gtk.EventControllerScrollFlags.VERTICAL)
        scroll.connect('scroll', lambda *_: self.scratch() or True)
        self.area.add_controller(scroll)
        # A file dropped on the cat is only pretend food: swallowed here, never stored or deleted.
        drop = Gtk.DropTarget.new(GObject.TYPE_NONE, Gdk.DragAction.COPY | Gdk.DragAction.LINK)
        drop.set_gtypes([Gdk.FileList, Gdk.Texture, GObject.TYPE_STRING])
        drop.connect('drop', self.on_feed)
        self.area.add_controller(drop)

    def _drawing(self):
        area = Gtk.DrawingArea(content_width=40, content_height=24, valign=Gtk.Align.CENTER)
        area.set_draw_func(self.draw)
        return area

    def redraw(self):
        self.area.queue_draw()
        self.big.queue_draw()

    def set_active(self, active):
        if active and self.timer is None:
            self.typing.idle = None  # no stale baseline: the first sample after a pause is not a key press
            self.times = cpu_times()
            self.timer = GLib.timeout_add(CAT_FRAME_MS, self.step)
        elif not active and self.timer is not None:
            GLib.source_remove(self.timer)
            self.timer = None
            if self.stroll:
                self.stroll.stop()

    def look(self):
        # Hovering expands the island, which slides the cat away from the pointer: keep looking a while.
        self.look_left = CAT_LOOK_FRAMES
        self.redraw()

    def on_click(self, gesture, *_args):
        if self.reaction == 'flee':
            return
        if gesture.get_current_button() == 3:
            self.affection.add(8)
            return self.react('eat')
        name = pet_reaction(self.clicks, time.monotonic())
        self.affection.add(-15 if name == 'flee' else 5)
        self.react(name)

    def on_feed(self, _target, value, *_args):
        if isinstance(value, Gdk.FileList):
            files = value.get_files()
            name = files[0].get_basename() if files else ''
        else:  # a texture is a picture; a string is a link or a path
            name = 'x.png' if isinstance(value, Gdk.Texture) else value.strip().rsplit('/', 1)[-1]
        self.react('eat', food=food_kind(name))
        return True

    def scratch(self):
        if self.reaction not in ('flee', 'roll'):
            self.affection.add(2)
            self.react('roll')

    def react(self, name, frames=None, food=None):
        if self.reaction == 'flee' and self.reaction_left > 0:
            return
        self.reaction, self.food = name, food
        self.reaction_left = frames or (CAT_FLEE_FRAMES if name == 'flee' else CAT_REACTION_FRAMES)
        if self.stroll:
            self.stroll.stop()
        self.redraw()

    def mood(self):
        hour = time.localtime().tm_hour
        return self.reaction or cat_mood(
            self.cpu, self.music, recording=self.recording, looking=bool(self.look_left) or self.near,
            focus=self.focus, hungry=self.hungry, lonely=self.affection.value() <= LONELY,
            night=hour >= 23 or hour < 5, typing=self.pace)

    def keys(self):
        """Follow the typing: a jump per key, a sprint when fast, a yawn once you stop."""
        pace, tired = self.typing.update(self.x11.idle_seconds(), self.x11.pointer(), time.monotonic())
        if pace != self.pace:
            self.pace = pace
            self.redraw()
        if tired and not (self.reaction or self.focus or self.recording or (self.stroll and self.stroll.walking)):
            self.react('yawn', 20)

    def step(self):
        self.frame += 1
        if self.look_left:
            self.look_left -= 1
            self.redraw()
        if self.reaction:
            self.reaction_left -= 1
            if self.reaction_left <= 0:
                self.reaction = None
            self.redraw()
        if self.frame % 2 == 0:
            self.follow()
        if self.x11:
            self.keys()
        if self.frame % 8 == 0:  # CPU load over the last ~1.2 s
            now = cpu_times()
            if now and self.times and now[1] > self.times[1]:
                self.cpu = 100 * (now[0] - self.times[0]) / (now[1] - self.times[1])
            self.times = now
        mood = self.mood()
        if self.stroll and self.stroll.walking:
            self.stroll.step()
        elif self.frame >= self.next_antic:
            self.next_antic = self.frame + random.randint(130, 260)  # every 20-40 s
            if mood in ('sleep', 'nightcap') and not self.focus:
                self.antic(mood == 'nightcap')
        # A sleeping cat redraws 4x less often.
        if mood not in ('sleep', 'nightcap') or self.frame % 4 == 0:
            self.redraw()
        return True

    def antic(self, night):
        choices = list(ANTICS) + ['yawn'] * 3 * night + ['happy'] * (self.affection.value() >= FOND)
        name = random.choice(choices)
        if name == 'stroll' and self.stroll:
            self.stroll.start()
            self.redraw()
        elif name != 'stroll':
            self.react(name, 20)

    def follow(self):
        dx = self.pointer()
        near, gaze = dx is not None, 0 if dx is None or abs(dx) < 30 else (1 if dx > 0 else -1)
        if (near, gaze) != (self.near, self.gaze):
            self.near, self.gaze = near, gaze
            self.redraw()

    def draw(self, area, cr, _width, _height):
        if self.stroll and self.stroll.walking and area is self.area:
            return  # it is out
        mood = self.mood()
        if mood == 'flee':
            offset = flee_offset(self.reaction_left)
            if offset is None:
                return
            cr.translate(offset, 0)
            mood = 'run'
        sprites = CAT_SPRITES[mood]
        speed = {'run': 1, 'carry': 1, 'sleep': 8, 'hungry': 6}.get(mood, 3)
        rows = sprites[(self.typing.beats if mood == 'type' else self.frame // speed) % len(sprites)]
        paint(cr, shift_eyes(rows, self.gaze) if mood == 'look' else rows)
        if mood == 'eat' and self.food:
            cr.translate(26, 0)
            paint(cr, FOOD_SPRITES[self.food])
