"""Rendering defaults for the small GTK overlays, local to their own windows."""
import os


def prefer_cairo():
    if 'GSK_RENDERER' in os.environ:
        return ()
    defaults = {'GSK_RENDERER': 'cairo'}
    if 'GDK_DISABLE' not in os.environ:
        defaults['GDK_DISABLE'] = 'gl,vulkan'
    os.environ.update(defaults)
    return tuple(defaults)


def restore_renderer(keys):
    # Gtk selects the renderer at realization. Do not pass our defaults to other apps.
    for key in keys:
        os.environ.pop(key, None)


def icon_surface(theme, gicon, size, scale):
    """Decode once at the requested device resolution, including alpha."""
    import cairo
    from gi.repository import Gdk, GdkPixbuf, GLib, Gtk

    paintable = theme.lookup_by_gicon(gicon, size, scale, Gtk.TextDirection.NONE, 0)
    file = paintable.get_file() if paintable else None
    path = file.get_path() if file else None
    if not path:
        return None
    try:
        pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(path, size * scale, size * scale, True)
        surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, pixbuf.get_width(), pixbuf.get_height())
        cr = cairo.Context(surface)
        Gdk.cairo_set_source_pixbuf(cr, pixbuf, 0, 0)
        cr.paint()
        return surface
    except (GLib.Error, cairo.Error):
        return None
