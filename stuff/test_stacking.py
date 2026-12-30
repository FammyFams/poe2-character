"""Offline acceptance tests for whole-stack clicks and item text verification."""
from collections import Counter
import random
import unittest
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

from stack_plan import plan_stacks
from stacking import Merge, apply_merge, consolidate, inventory, stack_info, without_prices


def item(n, limit=10, name='Essence of Haste', extra=''):
    return ('Item Class: Stackable Currency\nRarity: Currency\n' + name +
            '\n--------\nStack Size: {:,}/{:,}\n--------\n'.format(n, limit) + extra + ('\nShift click to unstack.' if n > 1 else ''))


class StackTests(unittest.TestCase):
    def test_random_transfers(self):
        rng = random.Random(150)
        for _ in range(500):
            data = {}
            totals = Counter()
            for pos in rng.sample(range(576), rng.randrange(90)):
                name = rng.choice(['alpha', 'beta', 'gamma'])
                cap = rng.choice([1, 2, 10, 1000])
                qty = rng.randint(1, cap)
                data[pos] = (name, qty, cap)
                totals[name, cap] += qty
            current = dict(data)
            steps = plan_stacks(data)
            self.assertEqual(current, data)
            self.assertEqual(steps, plan_stacks(dict(reversed(list(data.items())))))
            for s, d, units in steps:
                self.assertNotEqual(s, d)
                name, q, cap = current[s]
                other, r, limit = current[d]
                self.assertEqual((name, cap), (other, limit))
                self.assertTrue(0 < q < cap and 0 < r < cap)
                self.assertEqual(units, min(q, cap - r))
                current[d] = (name, r+units, cap)
                del current[s]
                if q > units:
                    current[s] = (name, q-units, cap)
            counts = Counter()
            partials = Counter()
            for name, q, cap in current.values():
                counts[name, cap] += q
                partials[name, cap] += q < cap
            self.assertEqual(counts, totals)
            self.assertTrue(all(n <= 1 for n in partials.values()))
            self.assertEqual(plan_stacks(current), [])

    def test_invalid_stacks(self):
        for n, cap in [(0, 1), (-1, 2), (1, 0), (3, 2), (False, 10), (1, True),
                       (1.0, 2), (1, '10')]:
            with self.assertRaises(ValueError):
                plan_stacks({5: ('a', n, cap)})

    def test_three_partials(self):
        start = {1:item(3), 155:item(4), 570:item(8)}
        end, moves = consolidate(start)
        self.assertEqual(end, {155:item(5), 570:item(10)})
        self.assertEqual(len(moves), 2)
        self.assertEqual(inventory(end), inventory(start))
        self.assertEqual(consolidate(end), (end, []))

    def test_thousand(self):
        start = {3:item(793, 1000), 4:item(358, 1000), 5:item(1000, 1000)}
        end, moves = consolidate(start)
        self.assertEqual(end, {3:item(1000,1000), 4:item(151,1000), 5:start[5]})
        self.assertEqual(moves, [Merge(4, 3, 207, 151, 1000)])

    def test_unstack_hint_depends_on_count(self):
        data = {1:item(1), 2:item(2), 3:item(8)}
        merged, moves = consolidate(data)
        self.assertEqual(merged, {2:item(1),3:item(10)})
        self.assertEqual(inventory(data),inventory(merged))

    def test_keep_lower_position(self):
        self.assertEqual(consolidate({500:item(1), 30:item(1)})[0], {30:item(2)})

    def test_variants_and_equipment(self):
        bow = 'Item Class: Bows\nRarity: Normal\nCrude Bow\n--------\nItem Level: 30'
        start = {p:bow for p in (0,1,12,13,24,25,36,37)}
        start.update({2:item(2), 3:item(2, 20), 4:item(3, extra='Item Level: 90'),
                      5:item(3, name='Greater Essence of Haste')})
        self.assertEqual(consolidate(start), (start, []))
        for move in (Merge(3,2,2,0,4), Merge(5,2,3,0,5), Merge(4,2,3,0,5)):
            with self.assertRaises(ValueError):
                apply_merge(start, move)

    def test_auto_converting_stacks_are_never_clicked(self):
        for name, extra in [('Breach Splinter', 'Combine 300 Splinters to create a Revelatory Wombgift.'),
                            ('Orb Shard', ''), ('Unknown material', ''),
                            ('Essence of Haste', 'Combine 300 to create an item.')]:
            data = {0:item(54,300,name,extra), 476:item(268,300,name,extra)}
            self.assertEqual(consolidate(data), (data, []))
            with self.assertRaises(ValueError):
                apply_merge(data, Merge(0,476,32,22,300))

    def test_converting_types_merge_only_below_a_full_stack(self):
        def splinters(counts):
            return {i*7: item(n, 300, 'Breach Splinter',
                              'Combine 300 Splinters to create a Revelatory Wombgift.')
                    for i, n in enumerate(counts)}
        data = splinters([96, 33, 70, 22, 1])
        board, merges = consolidate(data)
        self.assertEqual([stack_info(t)[1] for t in board.values()], [222])
        self.assertEqual(inventory(board), inventory(data))
        self.assertEqual(consolidate(board), (board, []))
        for counts in ([200, 100], [200, 150], [300, 1], [299, 1]):
            data = splinters(counts)
            self.assertEqual(consolidate(data), (data, []))
        self.assertEqual(len(consolidate(splinters([298, 1]))[0]), 1)

    def test_malformed(self):
        for bad in ['2/1', '0/10', '1,1/20', '5/?', 'two', '2/10\nStack Size: 1/2']:
            with self.assertRaises(ValueError):
                stack_info('Stack Size: '+bad)


@unittest.skipUnless(sys.platform == "win32", "Windows game adapter")
class MergeExecutionTests(unittest.TestCase):
    def test_wait_for_stable_grid(self):
        import organize
        from unittest.mock import Mock
        game = Mock()
        game.panel.side_effect = [None, {1}, {1,2}, {1,2}]
        def sample(frame, pos):
            if frame is None:
                raise RuntimeError('Still loading')
            return pos in frame
        with patch.object(organize.time, 'sleep'), patch.multiple(
                organize, header=lambda frame:0, occupied=sample):
            self.assertEqual(organize.scan_slots(game, 0), [1,2])
            game.panel.side_effect = None
            game.panel.return_value = None
            with self.assertRaises(RuntimeError):
                organize.scan_slots(game, 0)

    def simulate(self, board, auto_return=False, stale=False, failed=False):
        import organize
        end, moves = consolidate(board)
        class FakeGame:
            def __init__(self):
                self.carry = False
                self.tab = 0
                self.slots = dict(board)
                self.held = None
                self.clicks = []
            def panel(self, tab=None):
                if tab is not None:
                    self.tab = tab
                return self.tab, dict(self.slots)
            def read(self, pos):
                self_test.assertEqual(pos // 144, self.tab)
                if stale:
                    return item(2, name='Unrelated')
                return self.slots[pos]
            def click(self, pos):
                self_test.assertEqual(pos // 144, self.tab)
                self.clicks.append(pos)
                if self.held is None:
                    self.origin = pos
                    self.held = self.slots.pop(pos)
                elif pos not in self.slots:
                    self_test.assertEqual(pos, self.origin)
                    self.slots[pos] = self.held
                    self.held = None
                elif not failed:
                    _, n, cap = stack_info(self.held)
                    _, m, _ = stack_info(self.slots[pos])
                    self.slots[pos] = item(min(cap,n+m),cap)
                    self.held = item(n+m-cap,cap) if n+m>cap else None
                    if self.held and auto_return:
                        self.slots[self.origin] = self.held
                        self.held = None
        self_test = self
        fake = FakeGame()
        with tempfile.TemporaryDirectory() as temp, patch.multiple(
                organize, OUT=Path(temp), center=lambda slot:slot,
                header=lambda frame:frame[0], occupied=lambda frame,p:p in frame[1]):
            if stale or failed:
                with self.assertRaises(RuntimeError):
                    organize.merge_stacks(fake,board,moves,end)
                self.assertEqual(len(fake.clicks),0 if stale else 2)
                return
            organize.merge_stacks(fake,board,moves,end)
            self.assertEqual(fake.slots,end)
            self.assertIsNone(fake.held)
            self.assertFalse(fake.carry)

    def test_price_note_can_disappear(self):
        ring='Item Class: Rings\nRarity: Normal\nEmerald Ring\n--------\nItem Level: 26'
        priced={5: ring+'\n--------\nNote: ~price 1 exalted'}
        self.assertEqual(without_prices(priced),{5: ring})
        self.assertEqual(without_prices({5: ring, 6: item(3)}),{5: ring, 6: item(3)})

    def test_return_excess_across_tabs(self):
        self.simulate({1:item(3), 155:item(4), 570:item(8)})

    def test_auto_return_same_tab(self):
        self.simulate({1:item(8), 2:item(5)}, auto_return=True)

    def test_source_changed_or_click_failed(self):
        self.simulate({1:item(3), 2:item(2)}, stale=True)
        self.simulate({1:item(3), 2:item(2)}, failed=True)


if __name__ == '__main__':
    unittest.main()
