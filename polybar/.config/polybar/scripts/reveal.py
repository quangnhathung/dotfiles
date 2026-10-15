#!/usr/bin/python
"""Reveal an existing Polybar window without resizing its contents."""
import ctypes as C
import ctypes.util
import math
import signal
import subprocess
import sys
import time

OPEN_SECONDS = 0.240
CLOSE_SECONDS = 0.180
FPS = 60


class AnimationError(Exception):
    pass


class Rectangle(C.Structure):
    _fields_ = [('x', C.c_short), ('y', C.c_short),
                ('width', C.c_ushort), ('height', C.c_ushort)]


def reveal_rectangle(width, height, progress):
    """A centered, monotonically growing mask; never change the window geometry."""
    visible = max(0, min(width, round(width * progress)))
    return ((width - visible) // 2, 0, visible, height)


def animate_frames(duration, opening, apply, clock=time.monotonic, sleep=time.sleep):
    start = clock()
    while True:
        progress = min(1.0, (clock() - start) / duration)
        eased = 1.0 - (1.0 - progress) ** 3
        apply(eased if opening else 1.0 - eased)
        if progress >= 1.0:
            return
        frame = math.floor((clock() - start) * FPS) + 1
        sleep(max(0, start + frame / FPS - clock()))


class ShapeWindow:
    def __init__(self, pid):
        self.display = None
        self.original = None
        self.x = C.CDLL(ctypes.util.find_library('X11') or 'libX11.so.6')
        self.shape = C.CDLL(ctypes.util.find_library('Xext') or 'libXext.so.6')
        self.x.XOpenDisplay.argtypes = [C.c_char_p]
        self.x.XOpenDisplay.restype = C.c_void_p
        self.x.XCloseDisplay.argtypes = [C.c_void_p]
        self.x.XSync.argtypes = [C.c_void_p, C.c_int]
        self.x.XFree.argtypes = [C.c_void_p]
        self.x.XGetGeometry.argtypes = [C.c_void_p, C.c_ulong,
            C.POINTER(C.c_ulong), C.POINTER(C.c_int), C.POINTER(C.c_int),
            *([C.POINTER(C.c_uint)] * 4)]
        self.shape.XShapeQueryExtension.argtypes = [C.c_void_p, C.POINTER(C.c_int), C.POINTER(C.c_int)]
        self.shape.XShapeGetRectangles.argtypes = [C.c_void_p, C.c_ulong, C.c_int,
            C.POINTER(C.c_int), C.POINTER(C.c_int)]
        self.shape.XShapeGetRectangles.restype = C.POINTER(Rectangle)
        self.shape.XShapeCombineRectangles.argtypes = [C.c_void_p, C.c_ulong,
            C.c_int, C.c_int, C.c_int, C.POINTER(Rectangle), C.c_int, C.c_int, C.c_int]
        self.error_callback_type = C.CFUNCTYPE(C.c_int, C.c_void_p, C.c_void_p)
        self.x.XSetErrorHandler.argtypes = [self.error_callback_type]
        self.failed = False
        self.error_callback = self.error_callback_type(self.on_error)
        self.x.XSetErrorHandler(self.error_callback)
        self.display = self.x.XOpenDisplay(None)
        if not self.display:
            raise AnimationError('Cannot open X11 display')
        try:
            event, error = C.c_int(), C.c_int()
            if not self.shape.XShapeQueryExtension(self.display, C.byref(event), C.byref(error)):
                raise AnimationError('X11 Shape extension unavailable')
            result = subprocess.run(['xdotool', 'search', '--all', '--pid', str(pid),
                '--class', '^Polybar$'], capture_output=True, text=True, timeout=1, check=True)
            self.window = int(result.stdout.splitlines()[0])
            root, x, y = C.c_ulong(), C.c_int(), C.c_int()
            width, height, border, depth = (C.c_uint() for _ in range(4))
            self.x.XGetGeometry(self.display, self.window, C.byref(root), C.byref(x),
                C.byref(y), C.byref(width), C.byref(height), C.byref(border), C.byref(depth))
            self.width, self.height = width.value, height.value
            count, ordering = C.c_int(), C.c_int()
            rects = self.shape.XShapeGetRectangles(self.display, self.window, 0,
                C.byref(count), C.byref(ordering))
            self.sync()
            if not rects or count.value <= 0 or not self.width or not self.height:
                raise AnimationError('Cannot read original window shape')
            try:
                self.original = (Rectangle * count.value)(*rects[:count.value])
            finally:
                self.x.XFree(rects)
        except BaseException:
            self.close()
            raise

    def on_error(self, display, event):
        self.failed = True
        return 0

    def sync(self):
        self.x.XSync(self.display, 0)
        if self.failed:
            raise AnimationError('Polybar window disappeared or X11 rejected shape')

    def combine(self, rectangles, operation):
        self.shape.XShapeCombineRectangles(self.display, self.window, 0, 0, 0,
            rectangles, len(rectangles), operation, 0)

    def apply(self, progress):
        mask = (Rectangle * 1)(Rectangle(*reveal_rectangle(self.width, self.height, progress)))
        self.combine(self.original, 0)  # ShapeSet: preserve Polybar's original corners.
        self.combine(mask, 2)  # ShapeIntersect: clip contents and the clickable region.
        self.sync()

    def close(self):
        if self.display:
            if self.original is not None:
                self.combine(self.original, 0)
                self.x.XSync(self.display, 0)
            self.x.XCloseDisplay(self.display)
            self.display = None


def ipc(pid, action):
    subprocess.run(['polybar-msg', '-p', str(pid), 'cmd', action],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=1, check=True)


def interrupted(signum, frame):
    raise AnimationError('Animation interrupted')


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in ('show', 'hide'):
        return 2
    action, pid = sys.argv[1], int(sys.argv[2])
    if pid <= 0:
        return 2
    signal.signal(signal.SIGTERM, interrupted)
    signal.signal(signal.SIGINT, interrupted)
    window = None
    try:
        window = ShapeWindow(pid)
        if action == 'show':
            window.apply(0)
            ipc(pid, 'show')
            animate_frames(OPEN_SECONDS, True, window.apply)
        else:
            animate_frames(CLOSE_SECONDS, False, window.apply)
            ipc(pid, 'hide')
        return 0
    except (AnimationError, OSError, subprocess.SubprocessError, ValueError, IndexError) as error:
        print(f'Polybar reveal: {error}', file=sys.stderr)
        return 1
    finally:
        if window is not None:
            window.close()


if __name__ == '__main__':
    sys.exit(main())
