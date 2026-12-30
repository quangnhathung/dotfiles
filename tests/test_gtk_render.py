"""Renderer overrides and icon decoding without opening a display."""
import os
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import Mock, patch

import cairo
import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Gdk', '4.0')
gi.require_version('GdkPixbuf', '2.0')
from gi.repository import Gio

render = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'local/scripts/shared/gtk_render.py'))


class RendererTests(unittest.TestCase):
    def test_do_not_override_user_settings_or_leak_defaults_to_apps(self):
        for env in ({}, {'GSK_RENDERER': 'gl'}, {'GDK_DISABLE': 'vulkan'}):
            with self.subTest(env=env), patch.dict(os.environ, env, clear=True):
                keys = render['prefer_cairo']()
                self.assertEqual(os.environ['GSK_RENDERER'], env.get('GSK_RENDERER', 'cairo'))
                if 'GSK_RENDERER' in env:
                    self.assertNotIn('GDK_DISABLE', os.environ)
                else:
                    self.assertEqual(os.environ['GDK_DISABLE'], env.get('GDK_DISABLE', 'gl,vulkan'))
                render['restore_renderer'](keys)
                self.assertEqual(dict(os.environ), env)

    def test_icon_alpha_scale_and_missing_file(self):
        theme = Mock()
        icon = Gio.ThemedIcon.new('test')
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'sample.png'
            theme.lookup_by_gicon.return_value.get_file.return_value = Gio.File.new_for_path(str(path))
            self.assertIsNone(render['icon_surface'](theme, icon, 32, 1))
            source = cairo.ImageSurface(cairo.FORMAT_ARGB32, 64, 64)
            cr = cairo.Context(source)
            cr.set_source_rgba(1, 0, 0, 0.5)
            cr.paint()
            source.write_to_png(str(path))
            for scale in (1, 2):
                target = render['icon_surface'](theme, icon, 32, scale)
                self.assertEqual((target.get_width(), target.get_height()), (32 * scale,) * 2)
                self.assertEqual(target.get_data().cast('I')[0], 0x80800000)
