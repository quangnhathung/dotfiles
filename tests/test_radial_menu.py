"""Pure window ordering/geometry tests; no running X server required."""
import math
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

MODULE = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'local/.local/bin/radial-menu'))


class RadialWindowTests(unittest.TestCase):
    def test_dynamic_sectors_and_dead_zones(self):
        sector = MODULE['sector']
        for total in (0, 1, 2, 3, 8, 10, 11, 23):
            for page in range(max(1, math.ceil(total / 10))):
                count = min(10, max(0, total - page * 10))
                self.assertIsNone(sector(0, 0, 0, 0, 30, 100, count))
                self.assertIsNone(sector(101, 0, 0, 0, 30, 100, count))
                if not count:
                    self.assertIsNone(sector(0, -70, 0, 0, 30, 100, count))
                for slot in range(count):
                    angle = -math.pi / 2 + slot * math.tau / count
                    self.assertEqual(sector(70 * math.cos(angle), 70 * math.sin(angle),
                                            0, 0, 30, 100, count), slot)

    def test_mru_multiple_workspaces_hidden_and_same_app(self):
        def client(wid, **extra):
            return dict(id=wid, client={'className': 'Code', 'instanceName': 'code'}, **extra)
        state = {'focusedMonitorId': 1, 'monitors': [
            {'id': 1, 'focusedDesktopId': 10, 'desktops': [
                {'id': 10, 'name': 'I', 'focusedNodeId': 101,
                 'root': {'id': 900, 'client': None, 'firstChild': client(101), 'secondChild': client(102)}},
                {'id': 11, 'name': 'II', 'root': client(103, hidden=True)},
                {'id': 12, 'name': 'III', 'root': None}]}],
            'focusHistory': [{'nodeId': n} for n in (102, 103, 102, 0, 999, 101)],
            'stackingList': [103, 102, 101]}
        items, current = MODULE['ordered_windows'](state)
        self.assertEqual(current, 101)
        self.assertEqual([i.id for i in items], [102, 103, 101])
        self.assertEqual(items[1].workspace, 'II')
        self.assertTrue(items[1].hidden)
        self.assertEqual(MODULE['ordered_windows']({'monitors': []}), ([], None))

    def test_filter_keeps_only_requested_windows_and_order(self):
        items = [
            MODULE['WindowItem'](102, 'Code', 'code', 'Editor', 'I', False),
            MODULE['WindowItem'](103, 'Code', 'code', 'Terminal', 'II', True),
            MODULE['WindowItem'](101, 'Code', 'code', 'Main', 'I', False),
        ]
        filtered = MODULE['filter_window_items'](items, {101, 103})
        self.assertEqual([item.id for item in filtered], [103, 101])
        self.assertEqual(MODULE['filter_window_items'](items), items)

    def test_windows_tucked_in_the_bubble_are_left_out(self):
        item = MODULE['WindowItem']
        items = [item(1, 'A', 'a', 'kept', 'I', True), item(2, 'A', 'a', 'opened', 'I', False),
                 item(3, 'A', 'a', 'hidden by hand', 'I', True)]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'window-bubble.json'
            self.assertEqual(MODULE['without_bubbled'](items, path), items)
            path.write_text('{"slots": [{"id": 1}, {"id": 2}]}')
            self.assertEqual([i.id for i in MODULE['without_bubbled'](items, path)], [2, 3])

    def test_title_unicode_escaping_and_fallback(self):
        item = MODULE['WindowItem'](1, 'Code', 'code', 'Code', 'I', False)
        with patch.object(MODULE['subprocess'], 'run', return_value=SimpleNamespace(
                stdout='_NET_WM_NAME = "Tiêu đề \\"đặc biệt\\"\\nDòng hai"\n')):
            self.assertEqual(MODULE['window_title'](item), 'Tiêu đề "đặc biệt" Dòng hai')
        with patch.object(MODULE['subprocess'], 'run', return_value=SimpleNamespace(stdout='')):
            self.assertEqual(MODULE['window_title'](item), 'Code')

    def test_closed_target_does_not_focus_another_window(self):
        focus = MODULE['focus_window']
        with patch.object(MODULE['subprocess'], 'run', return_value=SimpleNamespace(returncode=1)) as run:
            with patch.dict(focus.__globals__, notify=lambda *_: None):
                self.assertFalse(focus(123))
            self.assertEqual(run.call_count, 1)
            self.assertEqual(run.call_args.args[0], ['bspc', 'query', '-T', '-n', '0x7b'])

    def test_hidden_target_is_unhidden_before_focus(self):
        calls = [SimpleNamespace(returncode=0, stdout='{"client": {}, "hidden": true}')]
        # A nonempty client denotes a real managed window.
        calls[0].stdout = '{"client": {"className": "Code"}, "hidden": true}'
        calls += [SimpleNamespace(returncode=0)] * 3
        with patch.object(MODULE['subprocess'], 'run', side_effect=calls) as run:
            self.assertTrue(MODULE['focus_window'](123))
            self.assertEqual(run.call_args_list[1].args[0], ['bspc', 'node', '0x7b', '-g', 'hidden=off'])
            self.assertEqual(run.call_args_list[2].args[0], ['bspc', 'node', '0x7b', '-f'])


    def test_search_keys_and_filter(self):
        apply_key, search = MODULE['apply_key'], MODULE['search_windows']
        self.assertEqual(apply_key('', 0x20), '')          # no leading space
        self.assertEqual(apply_key('te', ord('p')), 'tep')
        self.assertEqual(apply_key('te', 0xff08), 't')
        self.assertEqual(apply_key('', 0xff08), '')
        self.assertEqual(apply_key('a', 0xff52), 'a')      # arrows are not text
        item = MODULE['WindowItem']
        items = [item(1, 'Code', 'code', 'main.py', '1', False), item(2, 'Firefox', 'f', 'Tệp mới', '2', False),
                 item(3, 'Alacritty', 'a', 'tep log', '3', False)]
        self.assertEqual([i.id for i in search(items, '')], [1, 2, 3])
        self.assertEqual([i.id for i in search(items, 'tep')], [2, 3])   # accent-insensitive; ties keep recent-first order
        self.assertEqual(search(items, 'zzz'), [])


if __name__ == '__main__':
    unittest.main()
