import unittest

from items import identify

CRADLE = """Item Class: Pinnacle Keys
Rarity: Currency
Origin Cradle
--------
Life itself."""


class BigKey(unittest.TestCase):
    def test_origin_cradle_takes_four_cells(self):
        cells = {p: CRADLE for p in (2, 3, 14, 15, 4, 5, 16, 17)}
        found = identify(cells)
        self.assertEqual(sorted(found), [2, 4])
        self.assertEqual({(i['w'], i['h'], i['tab']) for i in found.values()}, {(2, 2, 3)})

    def test_head_of_the_king_takes_two_cells(self):
        head = CRADLE.replace('Pinnacle Keys', 'Map Fragments').replace('Currency', 'Normal').replace('Origin Cradle', 'Head of the King')
        found = identify({54: head, 55: head})
        self.assertEqual({(p, i['w'], i['h'], i['tab']) for p, i in found.items()}, {(54, 2, 1, 3)})

    def test_half_a_cradle_is_refused(self):
        with self.assertRaises(ValueError):
            identify({2: CRADLE, 3: CRADLE})


if __name__ == '__main__':
    unittest.main()
