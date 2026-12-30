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
from window_expose import VOID, Card, advance, card_at, carousel, clients, matches, navigation
from window_previews import Thumbnails, scaled_image


class ExposeTests(unittest.TestCase):
    def test_carousel_centers_selection_and_keeps_all_visible_cards_clickable(self):
        for w, h in ((800, 480), (1344, 756), (1920, 1080), (880, 1560), (3440, 1440)):
            for n in (0, 1, 2, 3, 4, 5, 6, 10, 50):
                ids = list(range(n))
                for selected in ids or [None]:
                    boxes = carousel(w, h, ids, selected)
                    self.assertEqual(len(boxes), min(5, n))
                    self.assertEqual(card_at(boxes, w/2, h/2), selected)
                    for wid, (x, y, cw, ch, tilt) in boxes:
                        self.assertTrue(0 <= x < x+cw <= w and 0 <= y < y+ch <= h)
                        self.assertEqual(tilt == 0, wid == selected)
                        edge = x+10 if tilt <= 0 else x+cw-10
                        self.assertEqual(card_at(boxes, edge, y+ch/2), wid)

    def test_wrap_is_continuous_in_both_directions(self):
        for n in (2, 3, 4, 5, 6, 20):
            ids = list(range(n))
            for step in (-1, 1):
                frames = [carousel(1344, 756, ids, step*i/20) for i in range(21)]
                self.assertEqual(frames[-1], carousel(1344, 756, ids, step % n))
                for before, after in zip(frames, frames[1:]):
                    # Match visible copies at the seam by x, since a card can
                    # briefly occupy both edges of the screen while wrapping.
                    for wid, (x, y, w, h, tilt) in before:
                        if x+w < 40 or x > 1304:
                            continue
                        dx = min((r[0]-x for k, r in after if k == wid), key=abs)
                        self.assertLessEqual(dx*step, 1e-6)
                        self.assertLess(abs(dx), 1344/20)

    def test_cards_unfold_from_center(self):
        frames = [carousel(1344, 756, list(range(5)), 2, i/10) for i in range(11)]
        self.assertEqual(len({rect for _, rect in frames[0]}), 1)
        for wid in range(5):
            distances = []
            for frame in frames:
                x, _, width, _, _ = dict(frame)[wid]
                distances.append(abs(x+width/2-672))
            self.assertEqual(distances, sorted(distances))
            self.assertEqual(distances[-1] == 0, wid == 2)

    def test_scroll_spring_preserves_velocity_and_converges(self):
        for fps in (30, 60, 120):
            x = speed = 0
            for _ in range(fps//10):
                x, speed = advance(x, speed, 1, 1/fps)
            self.assertGreater(speed, 0)
            self.assertAlmostEqual(x, advance(0, 0, 1, .1)[0])
            for _ in range(fps):
                x, speed = advance(x, speed, -4, 1/fps)
            self.assertEqual((x, speed), (-4, 0))

    def test_card_hit_respects_stacking_and_slanted_edges(self):
        boxes = carousel(1344, 756, [1, 2, 3, 4], 2)
        self.assertEqual(card_at(boxes, 440, 380), 3)
        self.assertEqual(card_at(boxes, 225, 380), 2)
        self.assertIsNone(card_at(boxes, 950, 253))
        self.assertEqual(card_at(boxes, 1260, 253), 4)

    def test_navigation_stays_centered_and_in_bounds(self):
        for width in (640, 1344, 1920):
            names = {**{i: 'Workspace '+str(i) for i in range(12)}, VOID: 'Void'}
            tabs = navigation(width, 768, names)
            end = tabs[0][0]
            for x, y, w, h in tabs.values():
                self.assertAlmostEqual(x, end)
                self.assertGreater(min(y, w, h), 0)
                end = x+w
            self.assertAlmostEqual(width-end, tabs[0][0])
            self.assertGreater(tabs[0][0], 0)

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
        names = {15: 'I', 11: 'Work', VOID: 'Void'}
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
