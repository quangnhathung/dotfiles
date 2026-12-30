"""X11 previews for Window Bubble. Only scaled snapshots survive an unmap."""
from collections import OrderedDict
import ctypes as C
import struct
import sys

import cairo
from gi.repository import GLib


class Thumbnails:
    def __init__(self, limit=32 * 1024 * 1024):
        self.images = OrderedDict()
        self.limit = limit
        self.size = 0

    def get(self, wid):
        if wid in self.images:
            self.images.move_to_end(wid)
            return self.images[wid]

    def discard(self, wid):
        old = self.images.pop(wid, None)
        if old:
            self.size -= old.get_stride() * old.get_height()

    def put(self, wid, image):
        self.discard(wid)
        self.images[wid] = image
        self.size += image.get_stride() * image.get_height()
        while self.size > self.limit:
            self.discard(next(iter(self.images)))


# XCB replies report vanished windows as errors on this connection, without
# replacing GTK's process-wide Xlib error handler. Cookies are one uint32.
ptr, u32 = C.c_void_p, C.c_uint32
xcb = C.CDLL('libxcb.so.1')
composite = C.CDLL('libxcb-composite.so.0')
free = C.CDLL(None).free
free.argtypes, free.restype = [ptr], None
for lib, fn, result, args in (
    (xcb, 'connect', ptr, [ptr, ptr]),
    (xcb, 'connection_has_error', C.c_int, [ptr]),
    (xcb, 'get_file_descriptor', C.c_int, [ptr]),
    (xcb, 'flush', C.c_int, [ptr]),
    (xcb, 'poll_for_event', ptr, [ptr]),
    (xcb, 'change_window_attributes', u32, [ptr, u32, u32, ptr]),
    (xcb, 'generate_id', u32, [ptr]),
    (xcb, 'free_pixmap', u32, [ptr, u32]),
    (xcb, 'request_check', ptr, [ptr, u32]),
    (xcb, 'intern_atom', u32, [ptr, C.c_uint8, C.c_uint16, C.c_char_p]),
    (xcb, 'get_property', u32, [ptr, C.c_uint8, u32, u32, u32, u32, u32]),
    (xcb, 'get_geometry', u32, [ptr, u32]),
    (xcb, 'get_image', u32, [ptr, C.c_uint8, u32, C.c_int16, C.c_int16, C.c_uint16, C.c_uint16, u32]),
    (xcb, 'set_input_focus_checked', u32, [ptr, C.c_uint8, u32, u32]),
    (composite, 'composite_query_version', u32, [ptr, u32, u32]),
    (composite, 'composite_name_window_pixmap_checked', u32, [ptr, u32, u32]),
):
    call = getattr(lib, 'xcb_' + fn)
    call.restype, call.argtypes = result, args
    if fn in ('intern_atom', 'get_property', 'get_geometry', 'get_image', 'composite_query_version'):
        reply = getattr(lib, 'xcb_' + fn + '_reply')
        reply.restype, reply.argtypes = ptr, [ptr, u32, ptr]


def scaled_image(address, w, h, max_w, max_h, filter_mode=cairo.FILTER_BILINEAR):
    """Copy the 24/32-bit TrueColor X image before its reply is freed."""
    factor = min(1, max_w / w, max_h / h)
    sw, sh = max(1, round(w * factor)), max(1, round(h * factor))
    data = (C.c_ubyte * (w * h * 4)).from_address(address)
    src = cairo.ImageSurface.create_for_data(data, cairo.FORMAT_RGB24, w, h)
    image = cairo.ImageSurface(cairo.FORMAT_RGB24, sw, sh)
    cr = cairo.Context(image)
    cr.scale(sw / w, sh / h)
    cr.set_source_surface(src)
    cr.get_source().set_filter(filter_mode)
    cr.paint()
    return image


class Previews:
    def __init__(self, root, changed):
        self.root, self.changed = root, changed
        self.images = Thumbnails()
        self.watched = {}  # XID -> last configured (width, height, border)
        self.pixmaps = {}
        # Separate events from synchronous reads so replies never drain the
        # file descriptor that GLib watches.
        self.conn = xcb.xcb_connect(None, None)
        self.events = xcb.xcb_connect(None, None)
        if any(xcb.xcb_connection_has_error(c) for c in (self.conn, self.events)):
            raise RuntimeError('Cannot open X11 preview connection')
        version = self.reply('composite_query_version', 0, 4)
        self.composited = bool(version)
        free(version)
        self.net_name = self.atom(b'_NET_WM_NAME')
        self.background = self.atom(b'_XROOTPMAP_ID')
        GLib.io_add_watch(xcb.xcb_get_file_descriptor(self.events), GLib.IO_IN, self.drain)

    def reply(self, name, *args):
        lib = composite if name.startswith('composite_') else xcb
        cookie = getattr(lib, 'xcb_' + name)(self.conn, *args)
        return getattr(lib, 'xcb_' + name + '_reply')(self.conn, cookie, None)

    def checked(self, cookie):
        error = xcb.xcb_request_check(self.conn, cookie)
        free(error)
        return not error

    def focus(self, wid):
        return self.checked(xcb.xcb_set_input_focus_checked(self.conn, 1, wid, 0))

    def atom(self, name):
        reply = self.reply('intern_atom', 0, len(name), name)
        if not reply:
            return 0
        value = u32.from_address(reply + 8).value
        free(reply)
        return value

    def prop(self, wid, atom):
        reply = self.reply('get_property', 0, wid, atom, 0, 0, 1024)
        if not reply:
            return b''
        try:
            unit = C.c_ubyte.from_address(reply + 1).value // 8
            return C.string_at(reply + 32, u32.from_address(reply + 16).value * unit)
        finally:
            free(reply)

    def title(self, wid):
        raw = self.prop(wid, self.net_name) or self.prop(wid, 39)  # WM_NAME
        return ' '.join(raw.decode('utf-8', 'replace').replace('\0', ' ').split())

    def geometry(self, drawable):
        reply = self.reply('get_geometry', drawable)
        if not reply:
            return None
        rect = struct.unpack('=hhHH', C.string_at(reply + 12, 8))
        free(reply)
        return rect

    def read(self, drawable, max_w, max_h, filter_mode=cairo.FILTER_BILINEAR):
        rect = self.geometry(drawable)
        if not rect:
            return None
        w, h = rect[2:]
        if not w or not h or w * h > 16_777_216:
            return None
        reply = self.reply('get_image', 2, drawable, 0, 0, w, h, 0xffffffff)
        if reply:
            try:
                depth = C.c_ubyte.from_address(reply + 1).value
                if depth in (24, 32) and u32.from_address(reply + 4).value == w * h:
                    return scaled_image(reply + 32, w, h, max_w, max_h, filter_mode)
            finally:
                free(reply)

    def wallpaper(self):
        data = self.prop(self.root, self.background)
        if len(data) == 4:
            return self.read(int.from_bytes(data, sys.byteorder), 256, 160, cairo.FILTER_GOOD)

    def capture(self, wid):
        image = self.read(self.pixmaps.get(wid, wid), 480, 300)
        if image:
            self.images.put(wid, image)

    def unpin(self, wid):
        pixmap = self.pixmaps.pop(wid, None)
        if pixmap:
            xcb.xcb_free_pixmap(self.conn, pixmap)
            xcb.xcb_flush(self.conn)

    def pin(self, wid):
        # Name Picom's existing backing store. Never redirect other clients.
        self.unpin(wid)
        if self.composited:
            pixmap = xcb.xcb_generate_id(self.conn)
            if self.checked(composite.xcb_composite_name_window_pixmap_checked(self.conn, wid, pixmap)):
                self.pixmaps[wid] = pixmap

    def watch(self, wid):
        if wid not in self.watched:
            self.watched[wid] = None
            mask = u32((1 << 17) | (1 << 22))  # StructureNotify | PropertyChange
            xcb.xcb_change_window_attributes(self.events, wid, 1 << 11, C.byref(mask))
            xcb.xcb_flush(self.events)
            self.pin(wid)

    def forget(self, wid):
        self.watched.pop(wid, None)
        self.unpin(wid)
        self.images.discard(wid)

    def drain(self, *_):
        while event := xcb.xcb_poll_for_event(self.events):
            data = C.string_at(event, 32)
            free(event)
            kind, first, second = struct.unpack_from('=B3xII', data)
            kind &= 127
            if kind == 28 and first in self.watched and second in (self.net_name, 39):
                self.changed(first)
            elif second in self.watched:
                if kind == 17:  # DestroyNotify
                    self.forget(second)
                    self.changed(second)
                elif kind == 18:  # UnmapNotify: the named pixmap still holds the last frame.
                    if second in self.pixmaps:
                        self.capture(second)
                    self.unpin(second)
                elif kind == 19:  # MapNotify always allocates a new backing store.
                    self.pin(second)
                elif kind == 22:  # A move alone doesn't invalidate the pixmap.
                    size = struct.unpack_from('=HHH', data, 20)
                    if self.watched[second] != size:
                        self.watched[second] = size
                        self.pin(second)
        return True
