"""Regression checks for the offline Stuff category-row layout."""
import random
import unittest

from arrange import replay, schedule
from category_rows import category
from items import area, identify
from organize import expected
from planner import plan
from stacking import inventory
from test_stuff import sample


def fill(cells, start, count, cls, name):
    for p in range(start, start + count):
        cells[p] = sample(cls, name + ' ' + str(p))


class RowTests(unittest.TestCase):
    def arrange(self, cells):
        items = identify(cells)
        targets, steps = plan(items, reserve_first=True)
        replay(items, targets, schedule(items, targets, steps, 0))
        result = expected(items, targets)
        self.assertEqual(inventory(result), inventory(cells))
        self.assertEqual(plan(identify(result), reserve_first=True)[1], [])
        return result, steps

    def test_next_category_starts_on_new_row(self):
        data = {}
        fill(data, 0, 17, 'Jewels', 'Ruby')
        fill(data, 17, 7, 'Runes', 'Mind Rune')
        fill(data, 24, 5, 'Tablet', 'Breach Tablet')
        after, _ = self.arrange(data)
        self.assertEqual(set(after), set(range(576, 593)) |
                         set(range(600, 605)) | set(range(432, 439)))
        for row in {p//12 for p in after}:
            self.assertEqual(len({category(it) for p, it in identify(after).items()
                                  if p//12 == row}), 1)

    def test_early_name_and_internal_hole_do_not_shift_neighbors(self):
        data = {}
        fill(data, 576, 10, 'Jewels', 'Zeta')
        fill(data, 588, 11, 'Tablet', 'Breach Tablet')
        for target in (586, 579):
            with self.subTest(target=target):
                cells = dict(data)
                cells.pop(target, None)
                cells[0] = sample('Jewels', 'AAA')
                _, steps = self.arrange(cells)
                self.assertEqual(steps, [(0, 0, target)])

    def test_full_row_grows_without_pushing_next_family(self):
        data = {}
        fill(data, 576, 12, 'Jewels', 'Zeta')
        fill(data, 588, 8, 'Tablet', 'Breach Tablet')
        data[0] = sample('Jewels', 'AAA')
        _, steps = self.arrange(data)
        self.assertEqual(steps, [(0, 0, 600)])

    def test_small_related_types_share_a_row(self):
        data = {}
        fill(data, 0, 4, 'Trial Coins', 'Barya')
        fill(data, 4, 5, 'Inscribed Ultimatum', 'Trial')
        fill(data, 9, 6, 'Essences', 'Essence')
        after, _ = self.arrange(data)
        self.assertEqual(sorted(sum(p//12 == r for p in after) for r in (24, 60)), [6, 9])
        self.assertEqual(len({p//12 for p,it in identify(after).items()
                              if category(it)[1] == 'Trials'}), 1)

    def test_belts_share_accessory_space_and_bow_stays_whole(self):
        data = {p:sample('Bows', 'Crude Bow') for p in area(0, 2, 4)}
        fill(data, 60, 5, 'Rings', 'Ring')
        # A full row of bows forces a belt onto its own line.
        for col in range(2, 12, 2):
            data.update({p:sample('Bows', 'Bow '+str(col)) for p in area(col, 2, 4)})
        data.update({p:sample('Belts', 'Belt') for p in area(70, 2, 1)})
        after, _ = self.arrange(data)
        self.assertEqual(set(after), set(range(144, 144+55)))

    def test_full_storage_and_existing_overflow_stay_stable(self):
        data = {}
        fill(data, 144, 144, 'Rings', 'Ring')
        fill(data, 288, 144, 'Essences', 'Essence')
        fill(data, 432, 144, 'Runes', 'Full Rune')
        fill(data, 576, 144, 'Jewels', 'Jewel')
        fill(data, 720, 144, 'Wombgifts', 'Wombgift')
        fill(data, 140, 4, 'Runes', 'Rune')
        data[0] = sample('Jewels', 'AAA')
        _, steps = self.arrange(data)
        self.assertEqual(steps, [(0, 0, 131)])

    def test_many_incremental_drops(self):
        rng = random.Random(3080)
        kinds = [('Jewels','Ruby'),('Runes','Rune'),('Essences','Essence'),
                 ('Tablet','Breach Tablet'),('Rings','Pearl Ring')]
        data = {}
        for _ in range(80):
            data[0] = sample(*rng.choice(kinds))
            data, steps = self.arrange(data)
            self.assertEqual(len(steps), 1)
            self.assertEqual(steps[0][:2], (0, 0))

    def test_extra_gear_goes_to_tab_6(self):
        data = {}
        for n in range(20):
            tab, k = divmod(n, 18)
            data.update({p: sample('Bows', 'Bow %d' % n) for p in
                         area(288 + 144*tab + (k//6)*48 + (k % 6)*2, 2, 4)})
        after, _ = self.arrange(data)
        self.assertEqual({p//144 for p in after}, {1, 5})

if __name__ == '__main__':
    unittest.main()

