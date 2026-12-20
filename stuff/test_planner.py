"""Comprehensive offline unit tests for planner.py."""

import copy
import random
import unittest

import planner


def rect_cells(pos, w, h):
    """Return tuple of cells occupied by (pos, w, h) or raise AssertionError."""
    if not (isinstance(pos, int) and not isinstance(pos, bool)):
        raise AssertionError("Position must be int, got {!r}".format(pos))
    if not (0 <= pos < 576):
        raise AssertionError("Position out of range: {}".format(pos))
    tab, rem = divmod(pos, 144)
    row, col = divmod(rem, 12)
    if col + w > 12 or row + h > 12:
        raise AssertionError(
            "Rectangle ({}x{}) at pos {} (tab={}, row={}, col={}) crosses tab edge".format(
                w, h, pos, tab, row, col
            )
        )
    base = tab * 144
    return tuple(
        base + (row + dr) * 12 + (col + dc)
        for dr in range(h)
        for dc in range(w)
    )


def simulate_plan(testcase, items, targets, steps):
    """Independently simulate and verify every invariant of plan(items)."""
    testcase.assertIsInstance(targets, dict)
    testcase.assertIsInstance(steps, list)
    testcase.assertEqual(set(targets.keys()), set(items.keys()))

    # Verify target rectangles are valid and mutually disjoint.
    target_occupied = set()
    for item_id, tgt in targets.items():
        spec = items[item_id]
        cells = rect_cells(tgt, spec["w"], spec["h"])
        for c in cells:
            testcase.assertNotIn(
                c, target_occupied, "Target overlap at cell {}".format(c)
            )
            target_occupied.add(c)

    # Initialize board state from original positions.
    cur = {item_id: item_id for item_id in items}
    grid = [None] * 576
    for item_id, spec in items.items():
        for c in rect_cells(item_id, spec["w"], spec["h"]):
            testcase.assertIsNone(grid[c], "Initial overlap at cell {}".format(c))
            grid[c] = item_id

    # Execute every step strictly.
    for idx, step in enumerate(steps):
        testcase.assertIsInstance(step, tuple)
        testcase.assertEqual(len(step), 3)
        item_id, src, dst = step
        for val in (item_id, src, dst):
            testcase.assertIsInstance(val, int)
            testcase.assertFalse(isinstance(val, bool))
        testcase.assertIn(item_id, items)
        testcase.assertEqual(
            cur[item_id],
            src,
            "Step {}: item {} is at {}, not {}".format(idx, item_id, cur[item_id], src),
        )
        testcase.assertNotEqual(src, dst, "Step {}: no-op move".format(idx))

        spec = items[item_id]
        w, h = spec["w"], spec["h"]
        src_cells = rect_cells(src, w, h)
        dst_cells = rect_cells(dst, w, h)

        # Must be strictly disjoint from ALL occupied cells, including own source.
        testcase.assertTrue(
            set(src_cells).isdisjoint(dst_cells),
            "Step {}: dst {} overlaps src {} for item {}".format(idx, dst, src, item_id),
        )
        for c in dst_cells:
            testcase.assertIsNone(
                grid[c],
                "Step {}: destination cell {} is occupied by {}".format(idx, c, grid[c]),
            )

        for c in src_cells:
            testcase.assertEqual(grid[c], item_id)
            grid[c] = None
        for c in dst_cells:
            grid[c] = item_id
        cur[item_id] = dst

    testcase.assertEqual(cur, targets)


def check_idempotent(testcase, items, targets):
    """Running plan() on the resulting layout must produce identity and 0 steps."""
    after_items = {targets[item_id]: dict(spec) for item_id, spec in items.items()}
    targets2, steps2 = planner.plan(after_items)
    testcase.assertEqual(targets2, {pos: pos for pos in after_items})
    testcase.assertEqual(steps2, [])


def simulate_moves(testcase, before, after, pairs):
    """Independently simulate moves(before, after)."""
    cur = list(before)
    for idx, pair in enumerate(pairs):
        testcase.assertIsInstance(pair, tuple)
        testcase.assertEqual(len(pair), 2)
        src, dst = pair
        testcase.assertIsInstance(src, int)
        testcase.assertIsInstance(dst, int)
        testcase.assertTrue(0 <= src < len(cur))
        testcase.assertTrue(0 <= dst < len(cur))
        testcase.assertNotEqual(src, dst)
        testcase.assertIsNotNone(cur[src], "Step {}: src {} is empty".format(idx, src))
        testcase.assertIsNone(cur[dst], "Step {}: dst {} is occupied".format(idx, dst))
        cur[dst] = cur[src]
        cur[src] = None
    testcase.assertEqual(cur, list(after))


def place_random_items(rng, specs):
    """Place a list of (w, h, tab, key) specs randomly on the 4x12x12 board."""
    occupied = set()
    items = {}
    for w, h, tab, key in specs:
        candidates = []
        for t in range(4):
            base = t * 144
            for r in range(12 - h + 1):
                for c in range(12 - w + 1):
                    pos = base + r * 12 + c
                    cells = rect_cells(pos, w, h)
                    if not any(cell in occupied for cell in cells):
                        candidates.append((pos, cells))
        if not candidates:
            raise RuntimeError("Could not place random test item")
        pos, cells = rng.choice(candidates)
        occupied.update(cells)
        items[pos] = {"w": w, "h": h, "tab": tab, "key": key}
    return items


class TestPlan(unittest.TestCase):
    def test_empty(self):
        targets, steps = planner.plan({})
        self.assertEqual(targets, {})
        self.assertEqual(steps, [])

    def test_single_item_already_placed_and_moved(self):
        items = {0: {"w": 2, "h": 3, "tab": 0, "key": (1,)}}
        targets, steps = planner.plan(items)
        self.assertEqual(targets, {0: 0})
        self.assertEqual(steps, [])

        items2 = {200: {"w": 2, "h": 3, "tab": 0, "key": (1,)}}
        targets2, steps2 = planner.plan(items2)
        self.assertEqual(targets2, {200: 0})
        self.assertEqual(steps2, [(200, 200, 0)])
        simulate_plan(self, items2, targets2, steps2)
        check_idempotent(self, items2, targets2)

    def test_142_singles_in_single_tab(self):
        """142 1x1 items shuffled inside tab 0 (only 2 free slots in tab 0)."""
        for seed in (1, 7, 42):
            rng = random.Random(seed)
            slots = list(range(144))
            rng.shuffle(slots)
            chosen = slots[:142]
            keys = [(i,) for i in range(142)]
            rng.shuffle(keys)
            items = {
                pos: {"w": 1, "h": 1, "tab": 0, "key": key}
                for pos, key in zip(chosen, keys)
            }
            snapshot = copy.deepcopy(items)
            targets, steps = planner.plan(items)
            self.assertEqual(items, snapshot)  # no mutation
            simulate_plan(self, items, targets, steps)
            check_idempotent(self, items, targets)
            # All 142 should land in tab 0 slots 0..141 in sorted key order.
            self.assertEqual(set(targets.values()), set(range(142)))
            for item_id, tgt in targets.items():
                self.assertEqual(tgt, items[item_id]["key"][0])

    def test_142_singles_scattered_across_all_tabs(self):
        rng = random.Random(101)
        chosen = rng.sample(range(576), 142)
        items = {
            pos: {"w": 1, "h": 1, "tab": 0, "key": (idx % 20, idx)}
            for idx, pos in enumerate(chosen)
        }
        targets, steps = planner.plan(items)
        simulate_plan(self, items, targets, steps)
        check_idempotent(self, items, targets)
        self.assertEqual(set(targets.values()), set(range(142)))

    def test_144_full_tab_uses_cross_tab_scratch(self):
        """Tab 0 is completely full (144 singles), reversed order."""
        items = {
            pos: {"w": 1, "h": 1, "tab": 0, "key": (143 - pos,)}
            for pos in range(144)
        }
        targets, steps = planner.plan(items)
        simulate_plan(self, items, targets, steps)
        check_idempotent(self, items, targets)
        for pos in range(144):
            self.assertEqual(targets[pos], 143 - pos)

    def test_575_singles_single_free_slot_total(self):
        """Extreme tight case: 575 1x1 items across 4 tabs, only 1 free cell."""
        rng = random.Random(2026)
        positions = list(range(576))
        rng.shuffle(positions)
        used = positions[:575]
        items = {}
        for idx, pos in enumerate(used):
            items[pos] = {
                "w": 1,
                "h": 1,
                "tab": idx // 144,
                "key": (idx % 144,),
            }
        targets, steps = planner.plan(items)
        simulate_plan(self, items, targets, steps)
        check_idempotent(self, items, targets)

    def test_30_mixed_size_gear_multiple_seeds(self):
        """30 mixed-size PoE2 gear items (1x1..4x4) across tabs with sorting & idempotence."""
        shapes = [
            (1, 1), (1, 2), (1, 3), (1, 4),
            (2, 1), (2, 2), (2, 3), (2, 4),
            (3, 2), (3, 3), (4, 2), (4, 4),
        ]
        for seed in (3, 19, 99, 777):
            rng = random.Random(seed)
            specs = []
            for i in range(30):
                w, h = rng.choice(shapes)
                tab = rng.randrange(4)
                key = (rng.randrange(5), "item_{:02d}".format(i))
                specs.append((w, h, tab, key))
            items = place_random_items(rng, specs)
            targets, steps = planner.plan(items)
            simulate_plan(self, items, targets, steps)
            check_idempotent(self, items, targets)

    def test_30_mixed_gear_overflow_single_preferred_tab(self):
        """30 large gear items all preferring tab 0 so they overflow into later tabs."""
        rng = random.Random(555)
        shapes = [(2, 4), (2, 3), (2, 2), (3, 2), (1, 3), (1, 1)]
        specs = []
        for i in range(30):
            w, h = shapes[i % len(shapes)]
            specs.append((w, h, 0, (i // 3, i % 3)))
        items = place_random_items(rng, specs)
        targets, steps = planner.plan(items)
        simulate_plan(self, items, targets, steps)
        check_idempotent(self, items, targets)
        tabs_used = {tgt // 144 for tgt in targets.values()}
        self.assertIn(0, tabs_used)
        self.assertTrue(len(tabs_used) >= 2)

    def test_overflow_respects_other_tabs_preferred_items(self):
        """Tab 0 overflow (150 singles) must not push Tab 1's 140 preferred items out of Tab 1."""
        items = {}
        # Place 150 items preferring tab 0 at positions 0..149
        for i in range(150):
            items[i] = {"w": 1, "h": 1, "tab": 0, "key": (i,)}
        # Place 140 items preferring tab 1 at positions 288..427
        for i in range(140):
            items[288 + i] = {"w": 1, "h": 1, "tab": 1, "key": (i,)}

        targets, steps = planner.plan(items)
        simulate_plan(self, items, targets, steps)
        check_idempotent(self, items, targets)

        # First 144 of tab 0 stay in tab 0.
        for i in range(144):
            self.assertEqual(targets[i], i)
        # All 140 of tab 1 land in tab 1 at 144..283.
        for i in range(140):
            self.assertEqual(targets[288 + i], 144 + i)
        # Remaining 6 overflow items from tab 0 fill 284..287 (tab 1) and 288..289 (tab 2).
        self.assertEqual([targets[144 + k] for k in range(6)], [284, 285, 286, 287, 288, 289])

    def test_tab3_overflow_wraps_to_tab0_idempotently(self):
        """Tab 3 overflowing into Tab 0 must remain idempotent."""
        items = {}
        for i in range(150):
            items[i] = {"w": 1, "h": 1, "tab": 3, "key": (0,)}  # identical keys!
        targets, steps = planner.plan(items)
        simulate_plan(self, items, targets, steps)
        check_idempotent(self, items, targets)
        tab3_count = sum(1 for tgt in targets.values() if tgt // 144 == 3)
        tab0_count = sum(1 for tgt in targets.values() if tgt // 144 == 0)
        self.assertEqual(tab3_count, 144)
        self.assertEqual(tab0_count, 6)

    def test_self_overlapping_rectangle_shifts(self):
        """A 2x4 shifting 1 column right cannot overlap its own source; must use scratch."""
        items = {
            0: {"w": 2, "h": 4, "tab": 0, "key": (2,)},
            200: {"w": 1, "h": 1, "tab": 0, "key": (1,)},
        }
        # Item 200 (1x1) goes to pos 0, item 0 (2x4) shifts from pos 0 to pos 1 (self-overlap!).
        targets, steps = planner.plan(items)
        self.assertEqual(targets[200], 0)
        self.assertEqual(targets[0], 1)
        simulate_plan(self, items, targets, steps)
        check_idempotent(self, items, targets)
        # Item 0 must make at least 2 moves because pos 0 and pos 1 overlap.
        moves_of_0 = [s for s in steps if s[0] == 0]
        self.assertGreaterEqual(len(moves_of_0), 2)

    def test_equal_key_mixed_shapes_idempotence(self):
        """Counterexample scenario where different shapes share identical (tab, key)."""
        # Build obstacles at (0,1), (0,3) via earlier key=(0,), then put 2x1 and 1x2 with key=(1,).
        items = {
            1: {"w": 1, "h": 1, "tab": 0, "key": (0, 0)},
            3: {"w": 1, "h": 1, "tab": 0, "key": (0, 1)},
            10: {"w": 2, "h": 1, "tab": 0, "key": (1,)},
            20: {"w": 1, "h": 2, "tab": 0, "key": (1,)},
            30: {"w": 1, "h": 1, "tab": 0, "key": (1,)},
            40: {"w": 2, "h": 2, "tab": 0, "key": (1,)},
        }
        targets, steps = planner.plan(items)
        simulate_plan(self, items, targets, steps)
        check_idempotent(self, items, targets)

    def test_determinism_independent_of_dict_insertion_order(self):
        rng = random.Random(88)
        specs = [
            (rng.randint(1, 3), rng.randint(1, 3), rng.randrange(4), (rng.randrange(4),))
            for _ in range(35)
        ]
        items_a = place_random_items(rng, specs)
        keys_shuffled = list(items_a.keys())
        rng.shuffle(keys_shuffled)
        items_b = {k: dict(items_a[k]) for k in keys_shuffled}

        res_a = planner.plan(items_a)
        res_b = planner.plan(items_b)
        self.assertEqual(res_a, res_b)
        simulate_plan(self, items_a, res_a[0], res_a[1])
        check_idempotent(self, items_a, res_a[0])

    def test_tight_evacuation_creates_2x2_scratch_from_scattered_holes(self):
        """No empty 2x2 exists initially; planner must temporarily evacuate 1x1s to swap 2x2s."""
        items = {}
        # Fill tab 0: two 2x2 items at (0,0) and (0,2) that must swap!
        items[0] = {"w": 2, "h": 2, "tab": 0, "key": (1,)}  # wants (0,2) -> pos 2
        items[2] = {"w": 2, "h": 2, "tab": 0, "key": (0,)}  # wants (0,0) -> pos 0

        # Fill rest of all 4 tabs with 1x1 items EXCEPT 6 scattered 1x1 holes (no 2x2 empty).
        holes = {143, 287, 431, 575, 560, 545}
        for pos in range(576):
            if pos in (0, 1, 12, 13, 2, 3, 14, 15) or pos in holes:
                continue
            tab = pos // 144
            items[pos] = {"w": 1, "h": 1, "tab": tab, "key": (10, pos)}

        targets, steps = planner.plan(items)
        simulate_plan(self, items, targets, steps)
        check_idempotent(self, items, targets)
        self.assertEqual(targets[2], 0)
        self.assertEqual(targets[0], 2)

    def test_five_2x2_self_overlap_cascade_and_mixed_cycle(self):
        """Five 2x2 items all shifting 1 col right + 2x4 swapping with four 1x2s."""
        items_cascade = {
            0: {"w": 2, "h": 2, "tab": 0, "key": (1, 0)},
            2: {"w": 2, "h": 2, "tab": 0, "key": (1, 1)},
            4: {"w": 2, "h": 2, "tab": 0, "key": (1, 2)},
            6: {"w": 2, "h": 2, "tab": 0, "key": (1, 3)},
            8: {"w": 2, "h": 2, "tab": 0, "key": (1, 4)},
            200: {"w": 1, "h": 2, "tab": 0, "key": (0, 0)},
        }
        t_c, s_c = planner.plan(items_cascade)
        simulate_plan(self, items_cascade, t_c, s_c)
        check_idempotent(self, items_cascade, t_c)

        items_mixed = {
            0: {"w": 2, "h": 4, "tab": 0, "key": (2,)},
            2: {"w": 1, "h": 2, "tab": 0, "key": (1, 0)},
            3: {"w": 1, "h": 2, "tab": 0, "key": (1, 1)},
            26: {"w": 1, "h": 2, "tab": 0, "key": (1, 2)},
            27: {"w": 1, "h": 2, "tab": 0, "key": (1, 3)},
        }
        t_m, s_m = planner.plan(items_mixed)
        simulate_plan(self, items_mixed, t_m, s_m)
        check_idempotent(self, items_mixed, t_m)

    def test_dense_mixed_size_random_stashes(self):
        """Dense (~430/576 cells) mixed-size stashes pack, simulate, and stay idempotent."""
        shapes = [(1, 1), (1, 1), (1, 2), (2, 1), (2, 2), (2, 3), (2, 4), (1, 3), (3, 2)]
        for seed in (3000, 3001, 3002):
            rng = random.Random(seed)
            specs = []
            area = 0
            idx = 0
            while area < 430:
                w, h = rng.choice(shapes)
                if area + w * h > 450:
                    continue
                specs.append((w, h, rng.randrange(4), (rng.randrange(8), idx)))
                area += w * h
                idx += 1
            specs_placed = sorted(specs, key=lambda x: -(x[0] * x[1]))
            items = place_random_items(rng, specs_placed)
            targets, steps = planner.plan(items)
            simulate_plan(self, items, targets, steps)
            check_idempotent(self, items, targets)

    def test_dead_board_24_unplaced_2x2_rejects_quickly(self):
        """Four scattered 1x1 holes with all items of area >= 2 cannot make any legal move."""
        items = {}
        for tab in range(4):
            base = tab * 144
            for r in (0, 2, 4, 6):
                for c in (0, 2, 4, 6, 8, 10):
                    pos = base + r * 12 + c
                    items[pos] = {"w": 2, "h": 2, "tab": tab, "key": (10, pos)}
            for r in (8, 10):
                for c in (0, 2, 4, 6):
                    pos = base + r * 12 + c
                    items[pos] = {"w": 2, "h": 2, "tab": tab, "key": (10, pos)}
            items[base + 8 * 12 + 8] = {"w": 1, "h": 4, "tab": tab, "key": (10, base + 104)}
            items[base + 8 * 12 + 9] = {"w": 3, "h": 1, "tab": tab, "key": (10, base + 105)}
            items[base + 9 * 12 + 9] = {"w": 2, "h": 2, "tab": tab, "key": (10, base + 117)}
            items[base + 9 * 12 + 11] = {"w": 1, "h": 2, "tab": tab, "key": (10, base + 119)}
            items[base + 11 * 12 + 9] = {"w": 2, "h": 1, "tab": tab, "key": (10, base + 141)}
        for r in (0, 2, 4, 6):
            for c in (0, 2, 4, 6, 8, 10):
                pos = r * 12 + c
                items[pos]["key"] = (0, 1000 - pos)
        with self.assertRaises(ValueError):
            planner.plan(items)

    def test_blocked_576_singles_raises_value_error(self):
        """All 576 cells occupied: already sorted succeeds; needing a swap raises ValueError."""
        sorted_items = {
            pos: {"w": 1, "h": 1, "tab": pos // 144, "key": (pos % 144,)}
            for pos in range(576)
        }
        targets, steps = planner.plan(sorted_items)
        self.assertEqual(targets, {pos: pos for pos in range(576)})
        self.assertEqual(steps, [])

        swapped_items = copy.deepcopy(sorted_items)
        swapped_items[0]["key"], swapped_items[1]["key"] = (
            swapped_items[1]["key"],
            swapped_items[0]["key"],
        )
        with self.assertRaises(ValueError):
            planner.plan(swapped_items)

    def test_blocked_2x2_with_only_one_free_cell_raises_value_error(self):
        """575 occupied cells (1 free cell) and two 2x2 items need to swap -> impossible."""
        items = {
            0: {"w": 2, "h": 2, "tab": 0, "key": (1,)},
            2: {"w": 2, "h": 2, "tab": 0, "key": (0,)},
        }
        for pos in range(576):
            if pos in (0, 1, 12, 13, 2, 3, 14, 15, 575):
                continue
            items[pos] = {"w": 1, "h": 1, "tab": pos // 144, "key": (10, pos)}
        with self.assertRaises(ValueError):
            planner.plan(items)

    def test_blocked_all_2x2_with_scattered_holes_raises_value_error(self):
        """Four 1x1 holes scattered across tabs with only 2x2 items needing a swap -> impossible."""
        items = {}
        # Pack 35 of 36 2x2 slots in tabs 0..2 and 35 in tab 3, leaving 1x1s?
        # Even cleaner: fill every 2x2 block except leave 4 non-2x2 cells?
        # Fill 143 2x2 blocks (572 cells) aligned on even (r, c), leave 4 cells in ONE 2x2 block
        # Wait: 4 cells in one 2x2 block WOULD allow moving!
        # Instead, put 142 2x2 blocks + two 1x2 blocks offset so no 2x2 is empty,
        # OR simply fill 143 2x2 blocks (572 cells) and put two 1x1s? No, 1x1s can move.
        # Put 71 2x4 blocks (568 cells) + two 2x2 blocks (8 cells) = 576 -> remove one 2x2 = 4 free,
        # wait if only 2x4 items need to swap and total free = 4 < 8, impossible!
        items[0] = {"w": 2, "h": 4, "tab": 0, "key": (1,)}
        items[2] = {"w": 2, "h": 4, "tab": 0, "key": (0,)}
        # Fill remaining 2x4 blocks across all 4 tabs except leave 4 cells empty (one 2x2 hole at 550)
        for tab in range(4):
            base = tab * 144
            for r in (0, 4, 8):
                for c in (0, 2, 4, 6, 8, 10):
                    pos = base + r * 12 + c
                    if pos in (0, 2):
                        continue
                    if tab == 3 and r == 8 and c == 10:
                        # Put one 2x2 here, leaving 4 cells empty below it (total_free = 4 < 8)
                        items[pos] = {"w": 2, "h": 2, "tab": 3, "key": (20, pos)}
                        continue
                    items[pos] = {"w": 2, "h": 4, "tab": tab, "key": (10, pos)}
        with self.assertRaises(ValueError):
            planner.plan(items)

    def test_invalid_inputs_raise_value_error(self):
        # Out-of-bounds position
        with self.assertRaises(ValueError):
            planner.plan({576: {"w": 1, "h": 1, "tab": 0, "key": (0,)}})
        with self.assertRaises(ValueError):
            planner.plan({-1: {"w": 1, "h": 1, "tab": 0, "key": (0,)}})
        # Bool ID
        with self.assertRaises(ValueError):
            planner.plan({True: {"w": 1, "h": 1, "tab": 0, "key": (0,)}})
        # Rectangle wraps right edge of 12x12 tab (col 11 with w=2)
        with self.assertRaises(ValueError):
            planner.plan({11: {"w": 2, "h": 1, "tab": 0, "key": (0,)}})
        # Rectangle wraps bottom edge of 12x12 tab (row 11 with h=2)
        with self.assertRaises(ValueError):
            planner.plan({132: {"w": 1, "h": 2, "tab": 0, "key": (0,)}})
        # Initial overlap
        with self.assertRaises(ValueError):
            planner.plan(
                {
                    0: {"w": 2, "h": 2, "tab": 0, "key": (0,)},
                    13: {"w": 1, "h": 1, "tab": 0, "key": (1,)},
                }
            )
        # Invalid dimensions / tab
        with self.assertRaises(ValueError):
            planner.plan({0: {"w": 5, "h": 1, "tab": 0, "key": (0,)}})
        with self.assertRaises(ValueError):
            planner.plan({0: {"w": 1, "h": 0, "tab": 0, "key": (0,)}})
        with self.assertRaises(ValueError):
            planner.plan({0: {"w": 1, "h": 1, "tab": 4, "key": (0,)}})
        # Missing field
        with self.assertRaises(ValueError):
            planner.plan({0: {"w": 1, "h": 1, "tab": 0}})


class TestMoves(unittest.TestCase):
    def test_empty_and_noop(self):
        self.assertEqual(planner.moves([], []), [])
        self.assertEqual(planner.moves([None], [None]), [])
        self.assertEqual(planner.moves([1, 2, 3], [1, 2, 3]), [])
        self.assertEqual(planner.moves([1, None, 2], [1, None, 2]), [])

    def test_chain_and_simple_cycles(self):
        # Simple chain into a hole
        before = [10, 20, None]
        after = [None, 10, 20]
        pairs = planner.moves(before, after)
        simulate_moves(self, before, after, pairs)
        self.assertEqual(len(pairs), 2)

        # Pure 2-cycle with 1 hole -> 3 moves
        before = [1, 2, None]
        after = [2, 1, None]
        pairs = planner.moves(before, after)
        simulate_moves(self, before, after, pairs)
        self.assertEqual(len(pairs), 3)

        # Two disjoint cycles (len 2 and len 3) with 1 hole -> (2+1) + (3+1) = 7 moves
        before = [1, 2, 3, 4, 5, None]
        after = [2, 1, 4, 5, 3, None]
        pairs = planner.moves(before, after)
        simulate_moves(self, before, after, pairs)
        self.assertEqual(len(pairs), 7)

    def test_negative_and_large_ints(self):
        before = [-100, 0, 999999, None, -1]
        after = [999999, -1, None, -100, 0]
        pairs = planner.moves(before, after)
        simulate_moves(self, before, after, pairs)

    def test_random_arbitrary_lengths_and_one_hole(self):
        rng = random.Random(12345)
        for length in (2, 5, 17, 64, 200):
            for holes in (1, max(1, length // 5), length - 1):
                items = list(range(100, 100 + length - holes))
                before = items + [None] * holes
                after = list(before)
                rng.shuffle(before)
                rng.shuffle(after)
                before_copy = list(before)
                after_copy = list(after)
                pairs = planner.moves(before, after)
                self.assertEqual(before, before_copy)
                self.assertEqual(after, after_copy)
                simulate_moves(self, before, after, pairs)

    def test_impossible_and_invalid(self):
        # No hole and differs -> impossible
        with self.assertRaises(ValueError):
            planner.moves([1, 2], [2, 1])
        # Different lengths
        with self.assertRaises(ValueError):
            planner.moves([1, None], [1])
        # Mismatched items
        with self.assertRaises(ValueError):
            planner.moves([1, None], [2, None])
        # Different number of holes
        with self.assertRaises(ValueError):
            planner.moves([1, 2, None], [1, None, None])
        # Duplicate ints
        with self.assertRaises(ValueError):
            planner.moves([1, 1, None], [1, 1, None])
        with self.assertRaises(ValueError):
            planner.moves([1, 2, None], [1, 1, None])
        # Non-int / bool elements
        with self.assertRaises(ValueError):
            planner.moves(["a", None], [None, "a"])
        with self.assertRaises(ValueError):
            planner.moves([True, None], [None, True])


if __name__ == "__main__":
    unittest.main()
