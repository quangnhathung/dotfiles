"""Overview layout, search and RAM limits. No display or bspwm required."""
import ctypes as C
from pathlib import Path
import runpy
import sys
import unittest
from unittest.mock import patch

import cairo
import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Gdk', '4.0')
gi.require_version('GdkPixbuf', '2.0')
gi.require_version('PangoCairo', '1.0')
ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'local/scripts'
sys.path[:0] = [str(SCRIPTS / name) for name in ('shared', 'desktop')]
from window_expose import ALL, VOID, Card, clients, grid, matches
from window_previews import Thumbnails, scaled_image


class ExposeTests(unittest.TestCase):
    def test_grid_never_overlaps_or_overflows(self):
        for w, h in ((704, 344), (1200, 512), (1690, 820), (880, 1560)):
            for n in (0, 1, 2, 5, 9, 10, 11, 14, 15, 16, 30, 50):
                cols, rects = grid(w, h, n)
                self.assertEqual(len(rects), n)
                self.assertGreaterEqual(cols, 1)
                for i, (x, y, a, b) in enumerate(rects):
                    self.assertTrue(a > 0 and b > 0)
                    self.assertGreaterEqual(min(x, y), -1e-6)
                    self.assertLessEqual(max(x+a-w, y+b-h), 1e-6)
                    for xx, yy, aa, bb in rects[:i]:
                        self.assertTrue(x >= xx+aa or y >= yy+bb or x+a <= xx or y+b <= yy)

    def test_clients_use_ids_even_with_duplicate_names(self):
        def desk(i, root):
            return {'id': i, 'name': 'I', 'root': root}
        def node(i):
            return {'id': i, 'client': {'className': 'Code'}}
        tree = {'firstChild': node(2), 'secondChild': node(3)}
        state = {'monitors': [{'desktops': [desk(10, node(1)), desk(11, None)]},
                              {'desktops': [desk(12, tree)]}]}
        self.assertEqual([(d, n['id']) for d, n in clients(state)], [(10, 1), (12, 2), (12, 3)])

    def test_search_title_app_instance_workspace_and_void(self):
        names = {ALL: 'All Windows', 15: 'I', 11: 'Work', VOID: 'Void'}
        item = Card(10, 11, 'Ghi chú', 'Chrome', 'Zalo', (), False)
        for query in ('', 'GHI CHU', 'zalo chrome', 'work', '2'):
            self.assertTrue(matches(item, names, query))
        self.assertFalse(matches(item, names, 'void'))
        kept = Card(10, VOID, 'Ghi chú', 'Chrome', 'Zalo', (), True)
        for query in ('void', 'bubble', 'ghi void'):
            self.assertTrue(matches(kept, names, query))
        self.assertFalse(matches(kept, names, 'Work'))

    def test_lru_handles_exact_limit_replacement_and_oversize(self):
        cache = Thumbnails(16)
        small = cairo.ImageSurface(cairo.FORMAT_RGB24, 2, 1)
        cache.put(1, small)
        cache.put(2, small)
        self.assertEqual(cache.size, 16)
        cache.get(1)
        cache.put(3, small)
        self.assertIsNone(cache.get(2))
        cache.put(1, small)
        self.assertEqual(cache.size, 16)
        cache.discard(1)
        cache.discard(1)
        self.assertEqual(cache.size, 8)
        cache.put(4, cairo.ImageSurface(cairo.FORMAT_RGB24, 5, 1))
        self.assertEqual(cache.size, 0)

    def test_scaled_image_copies_pixels_before_xcb_frees_reply(self):
        pixels = (C.c_uint32 * (800 * 600))()
        C.memset(pixels, 0x33, C.sizeof(pixels))
        image = scaled_image(C.addressof(pixels), 800, 600, 480, 300)
        C.memset(pixels, 0, C.sizeof(pixels))
        self.assertEqual((image.get_width(), image.get_height()), (400, 300))
        self.assertEqual(image.get_data().cast('I')[0] & 0xffffff, 0x333333)

    def test_destination_is_verified_from_actual_node_desktop(self):
        check = runpy.run_path(str(ROOT / 'local/.local/bin/window-bubble'))['on_desktop']
        for result, expected in [('0x000000AB\n', True), ('0x000000AC\n', False), (None, False)]:
            with patch.dict(check.__globals__, bspc=lambda *args: result):
                self.assertEqual(check('0x123', '0xab'), expected)
