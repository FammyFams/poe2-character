import unittest

from items import identify

TARGE = """Item Class: Targes
Rarity: Rare
Doom Ward
Mammoth Targe
--------
Item Level: 80"""


class Targe(unittest.TestCase):
    def test_targe_is_one_solid_footprint(self):
        found = identify({p: TARGE for p in (58, 59, 70, 71)})
        self.assertEqual({(p, i['w'], i['h'], i['family']) for p, i in found.items()}, {(58, 2, 2, 'Equipment')})


if __name__ == '__main__':
    unittest.main()
