"""Offline checks for the classifier and whole-folder scheduler. No game required."""
import unittest

from arrange import replay, schedule, switches
from items import identify, area
from planner import plan

def sample(kind,name):
    return 'Item Class: %s\nRarity: Normal\n%s\n--------\nItem Level: 75' % (kind,name)

class StuffTests(unittest.TestCase):
    def test_adjacent_identical_items(self):
        data={p:sample('Wombgifts','Signet Wombgift') for p in (6,7,18,19)}
        self.assertEqual(len(identify(data)),4)

    def test_grouping(self):
        cases=[('Augment','Greater Mind Rune',3),('Jewels','Vicious Ruby of Raging',4),
               ('Charms','Sapphire Charm',3),('Rings','Pearl Ring',1),
               ('Stackable Currency','Essence of the Breach',2),
               ('Tablet','Expedition Tablet of Verisium',4),('Omen',"Uhtred's Saga",2)]
        for kind,name,tab in cases:
            self.assertEqual(identify({0:sample(kind,name)})[0]['tab'],tab)

    def test_dump_tab(self):
        for count in (142,720,733):
            items=identify({i:sample('Jewels','Ruby') for i in range(count)})
            targets,steps=plan(items,reserve_first=True)
            replay(items,targets,steps)
            overflow=max(0,count-720)
            self.assertEqual({p for p in targets.values() if p<144},set(range(144-overflow,144)))
            after=identify({p:items[i]['text'] for i,p in targets.items()})
            self.assertEqual(plan(after,reserve_first=True)[1],[])

    def test_thin_staff_and_tall_focus(self):
        staff,focus=sample('Staves','Thin Staff'),sample('Foci','Tall Focus')
        data={p:staff for p in (0,12,24,36)}
        data.update({p:focus for p in (2,3,14,15,26,27)})
        found=identify(data)
        self.assertEqual({p:(i['w'],i['h']) for p,i in found.items()},{0:(1,4),2:(2,3)})

    def test_dump_groups(self):
        for cls in ('Trial Coins','Inscribed Ultimatum','Wombgifts'):
            self.assertEqual(identify({0:sample(cls,'Example')})[0]['tab'],5)

    def test_partial_gear_fails(self):
        with self.assertRaises(ValueError):
            identify({1:sample('Bows','Crude Bow')})
        with self.assertRaises(ValueError):
            area(143,2,2)

    def test_blocked_move_fails(self):
        items=identify({0:sample('Rings','Pearl Ring'),1:sample('Charms','Gold Charm')})
        with self.assertRaises(ValueError):
            replay(items,{0:1,1:0},[(0,0,1)])

    def test_whole_folder(self):
        data={p:sample('Bows','Crude Bow') for p in area(0,2,4)}
        for i,(kind,name) in enumerate([('Charms','Silver Charm'),('Jewels','Ruby'),
             ('Stackable Currency','Liquid Fear'),('Rings','Gold Ring')]):
            data[(i+1)%4*144+10]=sample(kind,name)
        items=identify(data)
        self.assertEqual(len(items),5)
        targets,steps=plan(items)
        arranged=schedule(items,targets,steps,1)
        self.assertLessEqual(switches(arranged,1),switches(steps,1))
        replay(items,targets,arranged)
        after={p:items[i]['text'] for i,t in targets.items()
               for p in area(t,items[i]['w'],items[i]['h'])}
        self.assertEqual(plan(identify(after))[1],[])

if __name__=='__main__':
    unittest.main()
