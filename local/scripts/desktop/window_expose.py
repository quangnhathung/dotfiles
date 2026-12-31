"""Cinematic overview. The Bubble owns every window action and all Void slots."""
from dataclasses import dataclass
import math
import os

import cairo
from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk, Pango, PangoCairo

from gtk_render import icon_surface, prefer_cairo, restore_renderer
from search_match import fold

VOID = 'void'
TILT = .095
BASE = (.10, .10, .125)
TEXT = (.97, .97, .99)
SUB = (.80, .81, .85)
TEAL = (.58, .95, .85)
BLACK = (0, 0, 0)
CSS = b"""
entry.expose-search {
    border-radius: 24px; background: rgba(26, 26, 31, .86);
    border: 1px solid rgba(240,240,245,.45); outline: none;
    color: #eff1ff; caret-color: #eaeaf0; font-size: 16px; padding: 0 20px;
    box-shadow: 0 6px 16px rgba(0,0,0,.20);
}
entry.expose-search image { color: #eaeaf0; margin-right: 12px; }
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
    group_text = 'Void Bubble' if group == VOID else f'{names[group]} {list(names).index(group) + 1}'
    words = fold(f'{card.title} {card.app} {card.instance} {group_text}')
    return all(token in words for token in fold(query).split())


def carousel(w, h, results, position, spread=1):
    """Slide consecutive slots past the center. Only the window lookup wraps."""
    count = min(len(results), 5)
    if not count:
        return []
    first, last = -(count // 2), (count - 1) // 2
    width = min(w * (.55 if count == 1 else .375), h * .93)
    height = min(width * .565, h * .52)
    center = ((w-width)/2, h*.482-height/2, width, height, 0)
    gap = (w - width) / 2 - w * .044
    slots = {0: center}
    for offset in range(first, last+1):
        if offset == 0:
            continue
        pair = abs(offset) == 1 and first < offset < last
        edge = w * .044 + (gap * .42 if pair else 0)
        span = gap * (.84 if pair else 1.02)
        ch = height * (.92 if abs(offset) == 1 else .85)
        x = edge if offset < 0 else w-edge-span
        slots[offset] = (x, h*.5-ch/2, span, ch, math.copysign(TILT, offset))

    # One extra slot crosses each edge during a turn, even for a short list.
    slots[first-1] = (-slots[first][2]-24, *slots[first][1:])
    slots[last+1] = (w+24, *slots[last or first][1:4], TILT)
    base = math.floor(position)
    fraction = position - base
    offsets = range(first, last+1+bool(fraction))
    cards = []
    for offset in sorted(offsets, key=lambda i: abs(i-fraction), reverse=True):
        rect = blend(slots[offset], slots[offset-1], fraction)
        if fraction and offset in (0, 1):
            # Narrow the two crossing cards so their depth swap stays unobtrusive.
            x, y, cw, ch, tilt = rect
            inset = cw * .09 * math.sin(math.pi*fraction)**2
            rect = x+inset, y, cw-2*inset, ch, tilt
        if spread < 1:
            # Let the outside pair unfold just after the inner pair.
            delay = .14 * max(0, abs(offset-fraction)-1)
            t = max(0, (spread-delay)/(1-delay))
            rect = blend(center, rect, t*t*(3-2*t))
        cards.append((results[(base+offset) % len(results)], rect))
    return cards


def advance(position, velocity, goal, dt):
    """Exact critically damped spring, with time in seconds."""
    rate = 28
    error = position - goal
    slope = velocity + rate*error
    decay = math.exp(-rate*dt)
    error = (error + slope*dt) * decay
    velocity = (velocity - rate*slope*dt) * decay
    if abs(error) < .002 and abs(velocity) < .06:
        return goal, 0
    return goal + error, velocity


def ui_scale(w):
    return min(1.35, max(.92, w / 1344))


def navigation(w, h, names):
    unit = ui_scale(w)
    widths = [max(54, 34 + min(12, len(name)) * 7) for name in names.values()]
    widths[-1] = 74
    factor = min(unit, w * .97 / (sum(widths) + 16))
    left = (w - sum(widths) * factor) / 2
    tabs = {}
    for key, width in zip(names, widths):
        tabs[key] = (left, min(24, h * .026), width * factor, 32 * unit)
        left += width * factor
    return tabs


def inset_at(rect, x):
    left, _, width, height, tilt = rect
    t = (x - left) / width
    return height * abs(tilt) * (t if tilt < 0 else 1 - t)


def card_at(boxes, x, y):
    for wid, rect in reversed(boxes):
        if contains(rect[:4], x, y):
            inset = inset_at(rect, x)
            if rect[1] + inset <= y < rect[1] + rect[3] - inset:
                return wid


def contains(rect, x, y):
    left, top, width, height = rect
    return left <= x < left + width and top <= y < top + height


def blend(start, end, k):
    return tuple(a + (b - a) * k for a, b in zip(start, end))


def rounded(cr, rect, r, color, alpha=1, line=0):
    x, y, w, h = rect
    r = min(r, h / 2, w / 2)
    cr.new_sub_path()
    for i, (cx, cy) in enumerate(((x+w-r, y+r), (x+w-r, y+h-r), (x+r, y+h-r), (x+r, y+r))):
        cr.arc(cx, cy, r, (i-1) * math.pi / 2, i * math.pi / 2)
    cr.close_path()
    cr.set_source_rgba(*color, alpha)
    if line:
        cr.set_line_width(line)
        cr.stroke()
    else:
        cr.fill()


def layout_for(cr, value, size, width, center=False, bold=False):
    layout = PangoCairo.create_layout(cr)
    font = Pango.FontDescription('Adwaita Sans Semi-Bold' if bold else 'Adwaita Sans')
    font.set_absolute_size(max(1, round(size)) * Pango.SCALE)
    layout.set_font_description(font)
    layout.set_text(value, -1)
    layout.set_ellipsize(Pango.EllipsizeMode.END)
    layout.set_width(max(1, round(width * Pango.SCALE)))
    if center:
        layout.set_alignment(Pango.Alignment.CENTER)
    return layout


def text(cr, value, x, y, size, color, width, center=False, bold=False):
    layout = layout_for(cr, value, size, width, center, bold)
    cr.move_to(round(x), round(y - layout.get_pixel_size()[1] / 2))
    cr.set_source_rgb(*color)
    PangoCairo.show_layout(cr, layout)


def outline(cr, rect, radius):
    x, y, w, h, tilt = rect
    left, right = inset_at(rect, x), inset_at(rect, x+w)
    r = min(radius, w/3, h/3)
    cr.new_sub_path()
    cr.move_to(x+r, y+left)
    cr.line_to(x+w-r, y+right)
    cr.curve_to(x+w, y+right, x+w, y+right, x+w, y+right+r)
    cr.line_to(x+w, y+h-right-r)
    cr.curve_to(x+w, y+h-right, x+w, y+h-right, x+w-r, y+h-right)
    cr.line_to(x+r, y+h-left)
    cr.curve_to(x, y+h-left, x, y+h-left, x, y+h-left-r)
    cr.line_to(x, y+left+r)
    cr.curve_to(x, y+left, x, y+left, x+r, y+left)
    cr.close_path()


def projection(cr, image, rect):
    """Cairo matrices are affine. Scale narrow strips inside one smooth clip."""
    x, y, w, h, tilt = rect
    if not tilt:
        paint(cr, image, rect[:4])
        return
    iw, ih = image.get_width(), image.get_height()
    # Side cards recede horizontally. Keep portrait windows fully visible.
    span = min(w, h * iw/ih)
    left = x + (w-span)/2
    strips = math.ceil(span / 5)
    cr.save()
    cr.set_antialias(cairo.ANTIALIAS_NONE)
    cr.set_source_surface(image)
    pattern = cr.get_source()
    pattern.set_extend(cairo.EXTEND_PAD)
    for i in range(strips):
        a, b = left + i*span/strips, left + (i+1)*span/strips
        inset = inset_at(rect, (a+b)/2)
        sx, sy = iw/span, ih/(h-2*inset)
        pattern.set_matrix(cairo.Matrix(sx, 0, 0, sy, -left*sx, -(y+inset)*sy))
        cr.rectangle(a, y, b-a, h)
        cr.fill()
    cr.restore()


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
            pix = GdkPixbuf.Pixbuf.new_from_file_at_scale(os.path.expanduser(custom), 256, 160, True)
            image = cairo.ImageSurface(cairo.FORMAT_RGB24, pix.get_width(), pix.get_height())
            source = cairo.Context(image)
            Gdk.cairo_set_source_pixbuf(source, pix, 0, 0)
            source.paint()
        except GLib.Error:
            pass
    image = image or previews.wallpaper()
    if image:
        paint(cr, image, (0, 0, w, h), cover=True)
    shade = cairo.LinearGradient(0, 0, 0, h)
    shade.add_color_stop_rgba(0, .02, .02, .04, .37)
    shade.add_color_stop_rgba(.55, .02, .02, .04, .45)
    shade.add_color_stop_rgba(1, .01, .01, .03, .68)
    cr.set_source(shade)
    cr.paint()
    return bg


class Overview:
    def __init__(self, bubble):
        self.bubble = bubble
        self.previews = bubble.previews
        self.view = self.selected = self.nav = None
        self.items, self.icons = {}, {}
        self.sides = {}
        self.results = []
        self.position = self.velocity = self.goal = 0
        self.spread = 0
        self.hover = self.pressed = self.drag = self.target = None
        self.timer = self.tick_id = None
        self.refocus = False
        self.opening = True
        self.closing = self.dead = False
        self.action = None
        self.message = ''
        self.win = Gtk.Window(title='WindowExpose', decorated=False, resizable=False)
        self.area = Gtk.DrawingArea()
        self.area.set_draw_func(self.draw)
        self.entry = Gtk.Entry(placeholder_text='Search windows, apps or workspaces')
        self.entry.set_icon_from_icon_name(Gtk.EntryIconPosition.PRIMARY, 'system-search-symbolic')
        self.entry.set_halign(Gtk.Align.CENTER)
        self.entry.set_valign(Gtk.Align.END)
        self.entry.set_opacity(0)
        self.entry.set_can_target(False)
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
        scroll = Gtk.EventControllerScroll.new(Gtk.EventControllerScrollFlags.BOTH_AXES)
        scroll.connect('scroll', self.wheel)
        scroll.connect('scroll-end', self.snap)
        scroll.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        self.win.add_controller(scroll)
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
        self.unit = ui_scale(self.w)
        self.margin = self.w * .055
        self.bottom = min(106, self.h * .10)
        self.entry.set_width_chars(1)
        self.entry.set_max_width_chars(1)
        self.entry.set_size_request(min(416, int(self.w * .65)), min(46, int(self.bottom * .56)))
        self.entry.set_margin_bottom(int(self.bottom * .34))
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
        names = {}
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
            self.view = next(m['focusedDesktopId'] for m in state['monitors'] if m['id'] == self.monitor_id)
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
        if self.opening and self.selected is None and focused in items and items[focused].group == self.view:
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
        query = self.entry.get_text()
        results = [wid for wid in self.groups[self.view] if matches(self.items[wid], names, query)]
        if results != self.results or (self.selected is not None and self.selected not in results):
            self.results = results
            if self.selected not in results:
                self.selected = results[0] if results else None
            self.position = self.goal = results.index(self.selected) if results else 0
            self.velocity = 0
            self.hover = None
            self.spread = 0
        self.tabs = navigation(self.w, self.h, names)
        if self.spread < 1:
            self.animate()
        self.area.queue_draw()

    def animate(self):
        if not self.tick_id:
            self.last_frame = GLib.get_monotonic_time()
            self.tick_id = self.area.add_tick_callback(self.tick)

    def tick(self, _widget, clock):
        now = clock.get_frame_time()
        dt = max(0, (now-self.last_frame) / 1_000_000)
        self.last_frame = now
        if self.closing:
            self.spread = max(0, self.spread - dt / .22)
            ease = self.spread * self.spread * (3 - 2 * self.spread)
            self.win.set_opacity(max(.01, ease))
        else:
            self.spread = min(1, self.spread + dt / .28)
            if self.opening:
                ease = 1 - (1 - self.spread) ** 3
                self.win.set_opacity(max(.01, min(1, ease)))
                self.opening = self.spread < 1
            self.position, self.velocity = advance(self.position, self.velocity, self.goal, dt)
        self.area.queue_draw()
        moving = self.spread < 1 or self.position != self.goal or self.velocity != 0
        if (self.closing and self.spread > 0) or (not self.closing and moving):
            return True
        self.tick_id = None
        if self.closing:
            self.destroy()
        return False

    def close(self, action=None):
        if self.closing or self.dead:
            return
        self.closing = True
        self.action = action
        self.cancel_drag()
        self.animate()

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
        self.sides.clear()
        self.bubble.overview = None
        self.bubble.changed()
        if self.action:
            self.action()
        else:
            self.bubble.restore_focus()

    def search(self, *_):
        if self.closing or self.dead:
            return
        searching = bool(self.entry.get_text())
        self.entry.set_opacity(float(searching))
        self.entry.set_can_target(searching)
        self.nav = None
        self.reflow()

    def choose(self, key):
        if key in self.items:
            self.close(lambda: self.bubble.activate_window(key))
        elif key in self.names:
            if key == self.view and key != VOID:
                self.close(lambda: self.bubble.activate_desktop(key))
                return
            self.view, self.nav = key, key if key != VOID else None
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
            elif key == Gdk.KEY_Up:
                self.nav = self.view
            else:
                self.turn(-1 if key == Gdk.KEY_Left else 1)
        elif key in (Gdk.KEY_Page_Up, Gdk.KEY_Page_Down):
            jump = 5 if len(self.results) > 5 else 1
            self.turn(-jump if key == Gdk.KEY_Page_Up else jump)
        else:
            return False
        self.hover = None
        self.area.queue_draw()
        return True

    def turn(self, step, smooth=False):
        if len(self.results) < 2:
            return
        self.goal = self.goal + step if smooth else round(self.goal) + step
        self.selected = self.results[round(self.goal) % len(self.results)]
        self.nav = self.hover = None
        self.animate()

    def wheel(self, controller, dx, dy):
        if not self.pressed and not self.closing:
            delta = dx if abs(dx) > abs(dy) else dy
            if controller.get_unit() == Gdk.ScrollUnit.SURFACE:
                self.turn(delta / 90, smooth=True)
            elif delta:
                self.turn(round(delta) or (1 if delta > 0 else -1))
        return True

    def snap(self, _controller):
        if not self.closing and self.goal != round(self.goal):
            self.turn(0)

    def positions(self):
        return carousel(self.w, self.h, self.results, self.position, self.spread)

    def hit(self, x, y):
        for key, rect in self.tabs.items():
            if contains(rect, x, y):
                return key
        return card_at(self.positions(), x, y)

    def motion(self, _controller, x, y):
        if self.pressed or self.closing:
            return
        key = self.hit(x, y)
        if self.hover != key:
            self.hover = key
            self.area.set_cursor_from_name('pointer' if key else 'default')
            if key in self.items:
                self.nav = None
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
        self.target = key if key in self.tabs and key != group else None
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

    def draw_navigation(self, cr):
        x, y, _, h = next(iter(self.tabs.values()))
        bar = (x - 8, y - 5, self.w - 2 * x + 16, h + 10)
        bar_r = bar[3] / 2
        for spread, alpha in ((6, .16), (2, .22)):
            rounded(cr, (bar[0] - spread, bar[1] + spread * .4, bar[2] + 2 * spread, bar[3] + spread),
                    bar_r + spread, BLACK, alpha)
        rounded(cr, bar, bar_r, BASE, .84)
        rounded(cr, bar, bar_r, TEXT, .14, 1)
        muted = (.58, .60, .66)
        for key, rect in self.tabs.items():
            x, y, w, h = rect
            is_void = key == VOID
            if is_void and len(self.tabs) > 1:
                cr.set_source_rgba(*TEXT, .18)
                cr.set_line_width(1)
                cr.move_to(round(x) + .5, y + 6)
                cr.line_to(round(x) + .5, y + h - 6)
                cr.stroke()
            pad_l = 6 if is_void and len(self.tabs) > 1 else 3
            pill = (x + pad_l, y + 1, max(1, w - pad_l - 3), max(1, h - 2))
            pill_r = pill[3] / 2
            is_view = key == self.view
            is_target = key == self.target
            is_hover = key == self.hover
            is_nav = key == self.nav
            accent = TEAL if is_void else TEXT
            if is_target:
                rounded(cr, pill, pill_r, TEAL, .22)
                rounded(cr, pill, pill_r, TEAL, .92, 1.5)
            elif is_view:
                rounded(cr, pill, pill_r, accent, .18)
                rounded(cr, pill, pill_r, accent, .28, 1)
            elif is_hover:
                rounded(cr, pill, pill_r, accent, .10)
            if is_nav and not is_target:
                rounded(cr, pill, pill_r, TEXT, .85, 1.5)
            label = 'Void off' if is_void and not self.bubble.enabled else self.names[key]
            count = len(self.groups[key])
            size = min(13 * self.unit, max(9.5, (w - 8) * .24))
            if count > 0:
                badge_text = str(count)
                badge_size = max(8.5, size * .82)
                bt_w, bt_h = layout_for(cr, badge_text, badge_size, pill[2], bold=True).get_pixel_size()
                badge_h = max(bt_h + 2, size * 1.18)
                badge_w = max(badge_h, bt_w + 10)
                gap = 6
                name_w = layout_for(cr, label, size, max(1, pill[2] - badge_w - gap - 10),
                                    bold=is_view).get_pixel_size()[0]
                start = pill[0] + (pill[2] - name_w - gap - badge_w) / 2
            else:
                name_w = layout_for(cr, label, size, max(1, pill[2] - 10), bold=is_view).get_pixel_size()[0]
                start = pill[0] + (pill[2] - name_w) / 2
            active_look = is_view or is_target or is_hover or is_nav or count > 0 or key in self.active
            label_color = (TEAL if is_void else TEXT) if active_look else muted
            text(cr, label, start, y + h / 2, size, label_color, name_w + 1, bold=is_view)
            if count > 0:
                bx = start + name_w + gap
                by = y + (h - badge_h) / 2
                rounded(cr, (bx, by, badge_w, badge_h), badge_h / 2, accent,
                        .20 if is_view or is_void else .13)
                text(cr, badge_text, bx, y + h / 2, badge_size, accent, badge_w, center=True, bold=True)
            if key in self.active:
                rounded(cr, (pill[0] + pill[2] / 2 - 7, y + h - 4, 14, 2.5), 1.25,
                        TEAL if is_view else TEXT, .95 if is_view else .65)
        key = None if self.drag else self.hover or self.nav
        if key in self.tabs and key != VOID and self.groups[key]:
            x, y, w, h = self.tabs[key]
            pw = min(self.h * .20, 160 * self.unit)
            px = max(6, min(self.w - pw - 6, x + (w - pw) / 2))
            py = y + h + 16
            box = (px - 6, py - 6, pw + 12, pw * .56 + 12)
            rounded(cr, (box[0] - 4, box[1] + 4, box[2] + 8, box[3] + 6), 14, BLACK, .24)
            rounded(cr, box, 12, BASE, .94)
            rounded(cr, box, 12, TEXT, .14, 1)
            group = self.groups[key]
            cols, rows = min(2, len(group)), min(2, math.ceil(len(group) / 2))
            for i, wid in enumerate(group[:4]):
                sw, sh = pw / cols, pw * .56 / rows
                tile = px + i % cols * sw, py + i // cols * sh, sw - 2, sh - 2
                image = self.previews.images.get(wid) or self.icon(self.items[wid])
                if image:
                    paint(cr, image, tile)

    def paint_preview(self, cr, wid, image, rect):
        x, y, w, h, tilt = rect
        if abs(tilt) != TILT:
            projection(cr, image, rect)
            return

        # All side slots use the same tilt. Cache the projection at thumbnail
        # resolution, then just scale and translate it while scrolling.
        key = wid, tilt
        cached = self.sides.get(key)
        if not cached or cached[0] is not image:
            sw, sh = image.get_width(), image.get_height()
            side = cairo.ImageSurface(cairo.FORMAT_RGB24, sw, sh)
            projection(cairo.Context(side), image, (0, 0, sw, sh, tilt))
            self.sides[key] = image, side
        side = self.sides[key][1]
        span = min(w, h*side.get_width()/side.get_height())
        cr.save()
        cr.translate(x+(w-span)/2, y)
        cr.scale(span/side.get_width(), h/side.get_height())
        cr.set_source_surface(side)
        cr.paint()
        cr.restore()

    def card(self, cr, wid, rect, ghost=False):
        item = self.items[wid]
        x, y, w, h, tilt = rect
        focus = 1 if ghost else max(0, 1-abs(tilt)/TILT)
        hover = wid == self.hover and not self.drag
        if hover:
            grow = .012*w
            x, y, w, h = x-grow, y-grow*h/w, w+2*grow, h+2*grow*h/w
            rect = x, y, w, h, tilt
        radius = min(16, .04*h)
        cr.save()
        cr.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        for spread in (3, 9, 15):
            outline(cr, (x-spread, y-spread*.55, w+2*spread, h+2*spread, tilt), radius+spread)
            outline(cr, rect, radius)
            cr.set_source_rgba(*BLACK, (22-spread) * .005 * (1+focus))
            cr.fill()
        cr.restore()
        outline(cr, rect, radius)
        cr.save()
        cr.clip()
        cr.set_source_rgb(*BASE)
        cr.paint()
        image = self.previews.images.get(wid)
        if image:
            self.paint_preview(cr, wid, image, rect)
        else:
            gradient = cairo.LinearGradient(x, y, x+w, y+h)
            gradient.add_color_stop_rgb(0, .22, .23, .29)
            gradient.add_color_stop_rgb(1, .09, .09, .12)
            cr.set_source(gradient)
            cr.paint()
            size = min(64*self.unit, w*.33, h*.48)
            if icon := self.icon(item):
                paint(cr, icon, (x+(w-size)/2, y+(h-size)/2, size, size))
        dimmed = self.drag and wid == self.pressed and not ghost
        if focus < 1 or dimmed:
            cr.set_source_rgba(*BLACK, .58 if dimmed else (.04 if hover else .22) * (1-focus))
            cr.paint()
        cr.restore()
        pad = 4*self.unit*focus
        outline(cr, (x-pad, y-pad, w+2*pad, h+2*pad, tilt), radius+pad)
        cr.set_source_rgba(*TEXT, .82 if hover else .20 + focus*.62)
        cr.set_line_width(1+focus)
        cr.stroke()

    def caption(self, cr, wid, rect, front):
        item = self.items[wid]
        x, y, w, h, tilt = rect
        left, right = max(x, 0), min(x+w, self.w)
        for other in front:
            if tilt < 0:
                right = min(right, other[0])
            elif tilt > 0:
                left = max(left, other[0]+other[2])
        size = 12*self.unit
        icon = self.icon(item)
        space = size*1.9 if icon else 0
        label = 'Void · Open' if wid == self.bubble.opened else self.names[item.group]
        available = right-left-space-12
        if available < size*4:
            return
        suffix = layout_for(cr, '  ·  ' + label, size, available*.55)
        sw = suffix.get_pixel_size()[0]
        title = layout_for(cr, item.title, size, available-sw)
        tw = title.get_pixel_size()[0]
        cy = y+h+min(46*self.unit, self.h*.055) * (1 - 2*abs(tilt))
        start = (left+right-space-sw-tw)/2
        if icon:
            paint(cr, icon, (start, cy-size*.65, size*1.3, size*1.3))
        for layout, pos, color in ((title, start+space, TEXT), (suffix, start+space+tw, SUB)):
            top = round(cy-layout.get_pixel_size()[1]/2)
            cr.move_to(round(pos), top+1)
            cr.set_source_rgba(*BLACK, .7)
            PangoCairo.show_layout(cr, layout)
            cr.move_to(round(pos), top)
            cr.set_source_rgb(*color)
            PangoCairo.show_layout(cr, layout)

    def draw(self, _area, cr, w, h):
        if self.dead:
            return
        cr.set_source_surface(self.bg)
        cr.paint()
        if not self.results:
            message = 'No matching windows' if self.entry.get_text() else (
                'Void is empty' if self.view == VOID else 'No windows here')
            text(cr, message, 0, h/2, 26, TEXT, w, True, True)
            empty_void = self.view == VOID and self.bubble.enabled and not self.groups[VOID]
            hint = 'Drag a window to Void to keep it in Bubble' if empty_void else 'Select another workspace or search again'
            text(cr, hint, 0, h/2+36, 16, SUB, w, True)
        ease = self.spread * self.spread * (3 - 2 * self.spread) if self.closing else 1 - (1 - self.spread) ** 3
        cards = self.positions()
        visible = {(wid, rect[4]) for wid, rect in cards}
        self.sides = {key: value for key, value in self.sides.items() if key in visible}
        cr.save()
        if self.spread < 1:
            scale = .93 + .07 * ease
            dy = (1 - ease) * h * .055
            cr.translate(w / 2, h / 2 + dy)
            cr.scale(scale, scale)
            cr.translate(-w / 2, -h / 2)
        for wid, rect in cards:
            self.card(cr, wid, rect)
        if self.spread > .7 and not self.closing:
            front = []
            for wid, rect in reversed(cards):
                self.caption(cr, wid, rect, front)
                front.append(rect)
        cr.restore()
        if self.drag:
            x, y = self.drag
            left = max(10, min(w - 242, x - 116))
            top = min(h - 155, max(85, y+14))
            self.card(cr, self.pressed, (left, top, 232, 132, 0), ghost=True)
        cr.save()
        if self.spread < 1:
            cr.translate(0, -(1 - ease) * 36)
        self.draw_navigation(cr)
        cr.restore()
        footer = h - self.bottom*.46
        info = self.message or f'{len(self.results)} window' + ('s' if len(self.results) != 1 else '')
        if len(self.results) > 5:
            info += f'    ·    {round(self.position) % len(self.results)+1} / {len(self.results)}  ↔'
        room = (w-min(416, w*.65))/2 - self.margin - 6 if self.entry.get_text() else w*.35
        text(cr, info, self.margin, footer, 12*self.unit, TEXT, room)
        if w >= 900 or not self.entry.get_text():
            hint = 'Drag to move    ·    Esc to close'
            text(cr, hint, w-self.margin-163*self.unit, footer, 12*self.unit, TEXT, 185*self.unit)
