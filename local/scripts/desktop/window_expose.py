"""Cinematic overview. The Bubble owns every window action and all Void slots."""
from dataclasses import dataclass
import math
import os

import cairo
from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk, Pango, PangoCairo

from gtk_render import icon_surface, prefer_cairo, restore_renderer
from search_match import fold

ALL, VOID = 'all', 'void'
BASE = (0.106, 0.106, 0.17)
TEXT = (0.90, 0.92, 1.0)
SUB = (0.69, 0.73, 0.86)
LAVENDER = (0.706, 0.745, 0.996)
MAUVE = (0.796, 0.651, 0.969)
TEAL = (0.58, 0.886, 0.835)
CSS = b"""
entry.expose-search {
    border-radius: 24px; background: rgba(25, 25, 39, .93);
    border: 1px solid rgba(180,190,254,.45); outline: none;
    color: #eff1ff; caret-color: #b4befe; font-size: 16px; padding: 0 20px;
    box-shadow: 0 6px 16px rgba(0,0,0,.20);
}
entry.expose-search image { color: #b4befe; margin-right: 12px; }
entry.expose-search placeholder { color: #bac2de; opacity: 1; }
"""


@dataclass(frozen=True)
class Card:
    wid: int
    group: int | str
    title: str
    app: str
    instance: str
    rect: tuple
    visible: bool


def clients(state):
    """Yield leaves only. Desktop names need not be unique across monitors."""
    for monitor in state['monitors']:
        for desktop in monitor['desktops']:
            pending = [desktop['root']]
            while pending:
                node = pending.pop()
                if not node:
                    continue
                if node.get('client'):
                    yield desktop['id'], node
                else:
                    pending.extend((node.get('secondChild'), node.get('firstChild')))


def matches(card, names, query):
    group = card.group
    group_text = 'Void Bubble' if group == VOID else f'{names[group]} {list(names).index(group)}'
    words = fold(f'{card.title} {card.app} {card.instance} {group_text}')
    return all(token in words for token in fold(query).split())


def grid(w, h, count):
    """Fit the biggest equal 16:10 cells and centre the last row."""
    if not count:
        return 1, []
    gap = min(30, w * .018, h * .06)
    def width(cols):
        rows = math.ceil(count / cols)
        return min((w + gap) / cols - gap, ((h + gap) / rows - gap) * 1.6, w * .62)
    cols = max(range(1, count + 1), key=width)
    cw = width(cols)
    ch = cw / 1.6
    rows = math.ceil(count / cols)
    top = (h - rows * (ch + gap) + gap) / 2
    boxes = []
    for index in range(count):
        row, col = divmod(index, cols)
        n = min(cols, count - row * cols)
        left = (w - n * (cw + gap) + gap) / 2
        boxes.append((left + col * (cw + gap), top + row * (ch + gap), cw, ch))
    return cols, boxes


def contains(rect, x, y):
    left, top, width, height = rect
    return left <= x < left + width and top <= y < top + height


def blend(start, end, k):
    return tuple(a + (b - a) * k for a, b in zip(start, end))


def rounded(cr, rect, r, color=None, alpha=1, line=0):
    x, y, w, h = rect
    r = min(r, h / 2, w / 2)
    cr.new_sub_path()
    for i, (cx, cy) in enumerate(((x+w-r, y+r), (x+w-r, y+h-r), (x+r, y+h-r), (x+r, y+r))):
        cr.arc(cx, cy, r, (i-1) * math.pi / 2, i * math.pi / 2)
    cr.close_path()
    if color is None:
        cr.clip()
    else:
        cr.set_source_rgba(*color, alpha)
        if line:
            cr.set_line_width(line)
            cr.stroke()
        else:
            cr.fill()


def text(cr, value, x, y, size, color, width, center=False, bold=False):
    layout = PangoCairo.create_layout(cr)
    font = Pango.FontDescription('Adwaita Sans Semi-Bold' if bold else 'Adwaita Sans')
    font.set_absolute_size(max(1, round(size)) * Pango.SCALE)
    layout.set_font_description(font)
    layout.set_text(value, -1)
    layout.set_ellipsize(Pango.EllipsizeMode.END)
    layout.set_width(max(1, round(width * Pango.SCALE)))
    if center:
        layout.set_alignment(Pango.Alignment.CENTER)
    cr.move_to(round(x), round(y - layout.get_pixel_size()[1] / 2))
    cr.set_source_rgb(*color)
    PangoCairo.show_layout(cr, layout)


def paint(cr, surface, box, cover=False):
    x, y, w, h = box
    iw, ih = surface.get_width(), surface.get_height()
    scale = (max if cover else min)(w / iw, h / ih)
    cr.save()
    cr.rectangle(x, y, w, h)
    cr.clip()
    cr.translate(x + (w - iw * scale) / 2, y + (h - ih * scale) / 2)
    cr.scale(scale, scale)
    cr.set_source_surface(surface)
    cr.get_source().set_filter(cairo.FILTER_BILINEAR)
    if cover:
        cr.get_source().set_extend(cairo.EXTEND_PAD)
    cr.paint()
    cr.restore()


def backdrop(previews, w, h):
    bg = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
    cr = cairo.Context(bg)
    cr.set_source_rgb(*BASE)
    cr.paint()
    custom = os.getenv('WINDOW_EXPOSE_WALLPAPER')
    image = None
    if custom:
        try:
            pix = GdkPixbuf.Pixbuf.new_from_file_at_scale(os.path.expanduser(custom), 160, 100, True)
            image = cairo.ImageSurface(cairo.FORMAT_RGB24, pix.get_width(), pix.get_height())
            source = cairo.Context(image)
            Gdk.cairo_set_source_pixbuf(source, pix, 0, 0)
            source.paint()
        except GLib.Error:
            pass
    image = image or previews.wallpaper()
    if image:
        paint(cr, image, (0, 0, w, h), cover=True)
    cr.set_source_rgba(.025, .025, .07, .45)
    cr.paint()
    return bg


class Overview:
    def __init__(self, bubble):
        self.bubble = bubble
        self.previews = bubble.previews
        self.view, self.selected, self.nav = ALL, None, None
        self.items, self.icons, self.boxes, self.starts = {}, {}, {}, {}
        self.page = self.scroll = 0
        self.hover = self.pressed = self.drag = self.target = None
        self.timer = self.tick_id = None
        self.refocus = False
        self.duration = 0
        self.opening = True
        self.closing = self.dead = False
        self.action = None
        self.progress = 1
        self.message = ''
        self.win = Gtk.Window(title='WindowExpose', decorated=False, resizable=False)
        self.area = Gtk.DrawingArea()
        self.area.set_draw_func(self.draw)
        self.entry = Gtk.Entry(placeholder_text='Search windows, apps or workspaces')
        self.entry.set_icon_from_icon_name(Gtk.EntryIconPosition.PRIMARY, 'system-search-symbolic')
        self.entry.set_halign(Gtk.Align.CENTER)
        self.entry.set_valign(Gtk.Align.END)
        self.entry.add_css_class('expose-search')
        self.entry.connect('changed', self.search)
        self.css = Gtk.CssProvider()
        self.css.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_display(self.win.get_display(), self.css,
                                                  Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        overlay = Gtk.Overlay(child=self.area)
        overlay.add_overlay(self.entry)
        self.win.set_child(overlay)
        keys = Gtk.EventControllerKey()
        keys.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        keys.connect('key-pressed', self.key)
        self.win.add_controller(keys)
        self.win.connect('close-request', lambda *_: self.close() or True)
        motion = Gtk.EventControllerMotion()
        motion.connect('motion', self.motion)
        self.area.add_controller(motion)
        scroll = Gtk.EventControllerScroll.new(Gtk.EventControllerScrollFlags.VERTICAL)
        scroll.connect('scroll', self.wheel)
        self.area.add_controller(scroll)
        gesture = Gtk.GestureDrag(button=1)
        gesture.connect('drag-begin', self.press)
        gesture.connect('drag-update', self.move)
        gesture.connect('drag-end', self.release)
        self.area.add_controller(gesture)

    def show(self):
        state = self.bubble.snapshot()
        if not state:
            self.destroy()
            return
        monitor = next(m for m in state['monitors'] if m['id'] == state['focusedMonitorId'])
        rect = monitor['rectangle']
        self.mx, self.my = rect['x'], rect['y']
        self.scale = self.win.get_scale_factor()
        self.monitor_id = monitor['id']
        self.w, self.h = rect['width'] // self.scale, rect['height'] // self.scale
        self.margin = min(self.w * .06, 104)
        self.top = min(160, self.h * .19)
        self.bottom = min(106, self.h * .15)
        self.capacity = min(5, max(2, self.w // 260)) * min(3, max(1, int((self.h-self.top-self.bottom) / 150)))
        self.entry.set_width_chars(1)
        self.entry.set_max_width_chars(1)
        self.entry.set_size_request(min(416, int(self.w * .65)), min(46, int(self.bottom * .56)))
        self.entry.set_margin_bottom(int(self.bottom * .24))
        self.bg = backdrop(self.previews, self.w, self.h)
        self.win.set_default_size(self.w, self.h)
        forced = prefer_cairo()
        try:
            self.win.realize()
        finally:
            restore_renderer(forced)
        self.win.get_display().sync()
        self.xid = self.win.get_surface().get_xid()
        self.bubble.x11.unmanage(self.xid)
        self.bubble.x11.move(self.xid, self.mx, self.my)
        self.refresh(state)
        self.win.set_opacity(.01)
        self.win.set_visible(True)
        self.win.get_display().sync()
        self.bubble.x11.raise_(self.xid)
        self.entry.grab_focus()
        self.previews.focus(self.xid)

    def schedule_refresh(self):
        if not self.timer and not self.closing and not self.dead:
            self.timer = GLib.timeout_add(40, self.refresh)

    def refresh(self, state=None):
        self.timer = None
        if self.dead or self.closing:
            return False
        state = state or self.bubble.snapshot()
        if not state:
            self.close()
            return False
        screen = next((m['rectangle'] for m in state['monitors'] if m['id'] == self.monitor_id), None)
        if not screen or (self.mx, self.my, self.w, self.h) != (
                screen['x'], screen['y'], screen['width']//self.scale, screen['height']//self.scale):
            self.close()
            return False
        names = {ALL: 'All Windows'}
        active = set()
        focused = None
        for monitor in state['monitors']:
            active.add(monitor['focusedDesktopId'])
            for desk in monitor['desktops']:
                names[desk['id']] = desk['name']
                if monitor['id'] == state['focusedMonitorId'] and desk['id'] == monitor['focusedDesktopId']:
                    focused = desk['focusedNodeId']
        names[VOID] = 'Void'
        self.active, self.names = active, names
        if self.view not in names:
            self.view = ALL
        if self.nav not in names:
            self.nav = None
        slots = {s['id']: s for s in self.bubble.slots}
        items = {}
        for desktop, node in clients(state):
            wid, client = node['id'], node['client']
            rect = self.previews.geometry(wid)
            if not rect or client['className'] in ('RadialMenu', 'WheelLauncher', 'WindowBubble', 'WindowExpose'):
                continue
            self.previews.watch(wid)
            slot = slots.get(wid)
            app = slot['cls'] if slot else client['className']
            instance = slot.get('inst', '') if slot else client['instanceName']
            visible = desktop in active and not node['hidden']
            old = self.items.get(wid)
            if visible and (not old or not old.visible or old.rect != rect):
                if not self.win.get_visible() or wid in self.previews.pixmaps:
                    self.previews.capture(wid)
            items[wid] = Card(wid, VOID if slot else desktop, self.previews.title(wid) or app,
                              app, instance, rect, visible)
        self.items = items
        if self.selected is None:
            self.selected = focused
        if self.pressed and self.pressed not in items and self.pressed not in names:
            self.cancel_drag()
        self.reflow()
        if self.refocus:
            self.refocus = False
            self.bubble.x11.raise_(self.xid)
            self.previews.focus(self.xid)
        return False

    def reflow(self):
        names = self.names
        self.groups = {group: [] for group in names}
        for wid, card in self.items.items():
            self.groups[card.group].append(wid)
        self.groups[ALL] = sorted(self.items, key=lambda w: self.items[w].group == VOID)
        query = self.entry.get_text()
        self.results = [wid for wid in self.groups[self.view] if matches(self.items[wid], names, query)]
        self.pages = max(1, math.ceil(len(self.results) / self.capacity))
        self.page = min(self.page, self.pages - 1)
        start = self.page * self.capacity
        self.shown = self.results[start:start + self.capacity]
        if self.selected not in self.shown:
            self.selected = self.shown[0] if self.shown else None
        gap = min(12, self.w * .007)
        tw = min(136, (self.w - self.margin * 1.4 + gap) / len(names) - gap)
        th = min(self.top * .65, tw * .55 + 34)
        left = (self.w - len(names) * (tw + gap) + gap) / 2
        self.tabs = {key: (left + i*(tw+gap), (self.top-th)/2, tw, th) for i, key in enumerate(names)}
        self.cols, cells = grid(self.w - self.margin * 2, self.h - self.top - self.bottom, len(self.shown))
        boxes = {wid: (x + self.margin, y + self.top, w, h) for wid, (x,y,w,h) in zip(self.shown, cells)}
        if not self.duration or boxes != self.boxes:
            self.starts = {wid: self.boxes.get(wid, self.origin(wid)) for wid in boxes}
            self.boxes = boxes
            self.animate(300 if not self.duration else 250)
        self.area.queue_draw()

    def origin(self, wid):
        card = self.items[wid]
        if card.visible and card.group != VOID:
            x, y, w, h = card.rect
            if self.mx <= x < self.mx + self.w*self.scale and self.my <= y < self.my + self.h*self.scale:
                return ((x-self.mx)/self.scale, (y-self.my)/self.scale, w/self.scale, h/self.scale)
        return self.tabs[card.group]

    def animate(self, duration):
        self.duration = duration * 1000
        self.started = GLib.get_monotonic_time()
        self.progress = 0
        if not self.tick_id:
            self.tick_id = self.area.add_tick_callback(self.tick)

    def tick(self, _widget, clock):
        elapsed = (clock.get_frame_time() - self.started) / self.duration
        self.progress = 1 - (1 - max(0, min(1, elapsed))) ** 3
        if self.opening and not self.closing:
            self.win.set_opacity(min(1, self.progress * 1.4))
        if self.closing:
            self.win.set_opacity(max(.01, 1 - self.progress ** 3))
        self.area.queue_draw()
        if self.progress < 1:
            return True
        self.tick_id = None
        self.opening = False
        if self.closing:
            self.destroy()
        return False

    def close(self, action=None):
        if self.closing or self.dead:
            return
        self.closing = True
        self.action = action
        self.cancel_drag()
        self.starts = self.boxes
        self.boxes = {wid: self.origin(wid) for wid in self.starts}
        self.animate(220)

    def destroy(self):
        if self.dead:
            return
        self.dead = True
        if self.timer:
            GLib.source_remove(self.timer)
        if self.tick_id:
            self.area.remove_tick_callback(self.tick_id)
        Gtk.StyleContext.remove_provider_for_display(self.win.get_display(), self.css)
        # GTK owns callbacks bound to this instance. Break those cycles now,
        # otherwise each closed overview retains a monitor-sized Cairo buffer.
        self.area.set_draw_func(None)
        self.win.destroy()
        self.win.get_display().sync()
        self.area = self.entry = self.win = self.bg = None
        self.icons.clear()
        self.bubble.overview = None
        self.bubble.changed()
        if self.action:
            self.action()
        else:
            self.bubble.restore_focus()

    def search(self, *_):
        if self.closing or self.dead:
            return
        self.page = 0
        self.nav = None
        self.reflow()

    def choose(self, key):
        if key in self.items:
            self.close(lambda: self.bubble.activate_window(key))
        elif key in self.names:
            if key == self.view and key not in (ALL, VOID):
                self.close(lambda: self.bubble.activate_desktop(key))
                return
            self.view, self.page, self.nav = key, 0, key if key not in (VOID, ALL) else None
            self.message = ''
            self.reflow()

    def key(self, _controller, key, _code, state):
        if self.closing:
            return True
        if key == Gdk.KEY_Escape:
            if self.pressed:
                self.cancel_drag()
            elif self.entry.get_text():
                self.entry.set_text('')
            else:
                self.close()
        elif self.pressed:
            return True
        elif key in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
            self.choose(self.nav or self.selected)
        elif key in (Gdk.KEY_Tab, Gdk.KEY_ISO_Left_Tab) or (
                self.nav and key in (Gdk.KEY_Right, Gdk.KEY_Left)):
            order = list(self.names)
            step = -1 if key in (Gdk.KEY_Left, Gdk.KEY_ISO_Left_Tab) else 1
            self.nav = order[(order.index(self.nav or self.view) + step) % len(order)]
        elif key in (Gdk.KEY_Left, Gdk.KEY_Right, Gdk.KEY_Up, Gdk.KEY_Down):
            if self.nav:
                self.nav = None
            elif self.selected:
                shift = {Gdk.KEY_Left: -1, Gdk.KEY_Right: 1, Gdk.KEY_Up: -self.cols, Gdk.KEY_Down: self.cols}
                index = self.results.index(self.selected) + shift[key]
                if index < 0 and key == Gdk.KEY_Up:
                    self.nav = self.view
                else:
                    index %= len(self.results)
                    self.selected, self.page = self.results[index], index // self.capacity
                    self.reflow()
        elif key in (Gdk.KEY_Page_Up, Gdk.KEY_Page_Down):
            self.turn(-1 if key == Gdk.KEY_Page_Up else 1)
        else:
            return False
        self.hover = None
        self.area.queue_draw()
        return True

    def turn(self, step):
        self.page = (self.page + step) % self.pages
        self.nav = self.hover = None
        self.reflow()

    def wheel(self, controller, _dx, dy):
        if not self.pressed and not self.closing and self.pages > 1:
            self.scroll += dy / 45 if controller.get_unit() == Gdk.ScrollUnit.SURFACE else dy
            if abs(self.scroll) >= 1:
                self.turn(1 if self.scroll > 0 else -1)
                self.scroll = 0
        return True

    def hit(self, x, y):
        for mapping in (self.tabs, self.boxes):
            for key, rect in mapping.items():
                if contains(rect, x, y):
                    return key

    def motion(self, _controller, x, y):
        if self.pressed or self.closing:
            return
        key = self.hit(x, y)
        if self.hover != key:
            self.hover = key
            self.area.set_cursor_from_name('pointer' if key else 'default')
            if key in self.boxes:
                self.selected, self.nav = key, None
            self.area.queue_draw()

    def press(self, _gesture, x, y):
        if not self.closing:
            self.at = x, y
            self.pressed = self.hit(x, y)
            self.message = ''

    def move(self, _gesture, dx, dy):
        if self.pressed not in self.items or (math.hypot(dx, dy) < 7 and not self.drag):
            return
        self.drag = self.at[0] + dx, self.at[1] + dy
        self.area.set_cursor_from_name('grabbing')
        key = self.hit(*self.drag)
        group = self.items[self.pressed].group
        self.target = key if key in self.tabs and key not in (ALL, group) else None
        if key == VOID and not self.bubble.enabled:
            self.target = None
        self.area.queue_draw()

    def cancel_drag(self):
        self.pressed = self.drag = self.target = self.hover = None
        self.area.set_cursor_from_name('default')
        self.area.queue_draw()

    def release(self, gesture, dx, dy):
        if not self.pressed or self.closing:
            return
        key = self.pressed
        self.move(gesture, dx, dy)
        target, dragging = self.target, bool(self.drag)
        self.cancel_drag()
        if dragging:
            if target:
                if not self.bubble.drop(key, target):
                    self.message = 'Move failed'
                self.schedule_refresh()
                self.previews.focus(self.xid)
        elif key == self.hit(self.at[0]+dx, self.at[1]+dy):
            self.choose(key)
        self.entry.grab_focus()

    def icon(self, item):
        key = (item.instance.lower(), item.app.lower())
        if key not in self.icons:
            theme = self.bubble.theme
            names = [s for s in (item.instance, item.app, *key) if s] + ['application-x-executable']
            icon = Gio.ThemedIcon.new_from_names(names)
            self.icons[key] = icon_surface(theme, icon, 64, self.scale)
        return self.icons[key]

    def tab(self, cr, key, rect):
        x, y, w, h = rect
        color = MAUVE if key == VOID else LAVENDER
        if key == self.target:
            color = TEAL
        highlighted = key in (self.view, self.nav, self.target)
        rounded(cr, rect, 15, BASE, .9)
        rounded(cr, rect, 15, color, .21 if highlighted else .1 if key == self.hover else 0)
        rounded(cr, rect, 15, color, 1 if highlighted else .32 if key == self.hover else .17, 2 if highlighted else 1)
        group = self.groups[key]
        special = key in (VOID, ALL)
        if special:
            cx, cy = x+w/2, y+(h-24)/2
            r = min(w*.19, h*.16)
            if key == VOID:
                for size, offset, alpha in ((1, 0, 1), (.6, .22, .75), (.23, .34, .5)):
                    cr.arc(cx+offset*r, cy-offset*r, size*r, 0, math.tau)
                    cr.set_source_rgba(*color, alpha)
                    cr.set_line_width(2)
                    cr.stroke()
            else:
                for i in range(4):
                    rounded(cr, (cx-r+i%2*(r+2), cy-r+i//2*(r+2), r-2, r-2), 3, color, .95-i*.1)
        else:
            preview = x+7, y+7, w-14, h-34
            rounded(cr, preview, 9, (0,0,0), .24)
            cr.save()
            rounded(cr, preview, 9)
            for i, wid in enumerate(group[:4]):
                cols, rows = min(2, len(group)), min(2, math.ceil(len(group)/2))
                sw, sh = preview[2] / cols, preview[3] / rows
                tile = preview[0] + i%cols*sw, preview[1] + i//cols*sh, sw-1, sh-1
                image = self.previews.images.get(wid)
                if image:
                    paint(cr, image, tile, cover=True)
                elif icon := self.icon(self.items[wid]):
                    paint(cr, icon, tile)
            cr.restore()
            if key in self.active:
                rounded(cr, (x+w/2-13, y+h-3, 26, 3), 2, LAVENDER)
        label = self.names[key] if key != VOID or self.bubble.enabled else 'Void · Off'
        count = len(group)
        if key == ALL and w < 112:
            label = 'All'
        text(cr, f'{label}   {count}', x+3, y+h-15, min(14, w*.17), color if highlighted or special else TEXT,
             w-6, True, True)

    def card(self, cr, wid, rect, ghost=False):
        item = self.items[wid]
        x, y, w, h = rect
        selected = (wid == self.selected and not self.nav and not self.drag) or ghost
        color = MAUVE if item.group == VOID else LAVENDER
        if self.hover == wid and not self.drag:
            grow = min(.02*w, self.w*.007)
            x, y, w, h = x-grow, y-grow*h/w, w+2*grow, h+2*grow*h/w
        size = min(1, w/264, h/144)
        if size <= 0:
            return
        bar = 48 * size
        for step in (3, 6, 10, 15):
            spread = step * size
            rounded(cr, (x-spread, y-spread*.45, w+2*spread, h+2*spread),
                    16+spread, (0,0,.06), .095 if selected else .06)
        rounded(cr, (x,y,w,h), 16, BASE)
        cr.save()
        rounded(cr, (x,y,w,h), 16)
        icon = self.icon(item)
        image = self.previews.images.get(wid)
        body = x, y, w, h-bar
        if image:
            paint(cr, image, body)
        else:
            gradient = cairo.LinearGradient(x, y, x+w, y+h)
            gradient.add_color_stop_rgba(0, *color, .19)
            gradient.add_color_stop_rgba(1, *color, .03)
            cr.set_source(gradient)
            cr.paint()
            if icon:
                paint(cr, icon, (x+w/2-32*size, y+(h-bar)/2-46*size, 64*size, 64*size))
            text(cr, item.app, x+8, y+(h-bar)/2+38*size, 16*size, TEXT, w-16, True, True)
        cy = y+h-bar/2
        rounded(cr, (x,y+h-bar,w,bar), 0, (.14,.14,.21))
        if icon:
            paint(cr, icon, (x+12*size, cy-14*size, 28*size, 28*size))
        label = 'Void • Open' if wid == self.bubble.opened else self.names[item.group]
        badge = min(w*.34, max(32, 20+8*len(label))*size)
        bx = x+w-badge-12*size
        rounded(cr, (bx,cy-12*size,badge,24*size), 9, color, .17)
        text(cr, label, bx+3, cy, 13*size, color, badge-6, True, True)
        text(cr, item.title, x+50*size, cy, 15*size, TEXT, bx-x-60*size, bold=True)
        if self.drag and wid == self.pressed and not ghost:
            cr.set_source_rgba(*BASE, .68)
            cr.paint()
        cr.restore()
        rounded(cr, (x,y,w,h), 16, color, 1 if selected else .24, 2.5 if selected else 1)

    def draw(self, _area, cr, w, h):
        if self.dead:
            return
        cr.set_source_surface(self.bg)
        cr.paint()
        for key, rect in self.tabs.items():
            self.tab(cr, key, rect)
        if not self.shown:
            message = 'No matching windows' if self.entry.get_text() else (
                'Void is empty' if self.view == VOID else 'No windows here')
            text(cr, message, 0, h/2, 26, TEXT, w, True, True)
            hint = 'Drag a window to Void to keep it in Bubble' if self.view == VOID and self.bubble.enabled else 'Select another workspace or search again'
            text(cr, hint, 0, h/2+36, 16, SUB, w, True)
        for wid, rect in self.boxes.items():
            self.card(cr, wid, blend(self.starts[wid], rect, self.progress))
        if self.drag:
            x, y = self.drag
            left = max(10, min(w - 242, x - 116))
            top = min(h - 155, max(self.top, y+14))
            self.card(cr, self.pressed, (left, top, 232, 145), ghost=True)
        footer = h - self.bottom*.46
        info = self.message or f'{len(self.results)} window' + ('s' if len(self.results) != 1 else '')
        if self.pages > 1:
            info += f'    ·    {self.page+1} / {self.pages}  ↕'
        if w < 900 and self.pages > 1:
            info = f'{self.page+1} / {self.pages}  ↕'
        text(cr, info, self.margin, footer, 15 if w >= 900 else 12, TEXT,
             min(w*.21, (w-min(416,w*.65))/2 - self.margin - 6), bold=True)
        if w >= 1050:
            hint = 'Drag to move    ·    Esc to close'
            text(cr, hint, w-self.margin-213, footer, 14, TEXT, 220)
