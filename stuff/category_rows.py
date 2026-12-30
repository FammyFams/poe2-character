"""Stable category rows for the six Stuff tabs. No game input."""
from collections import defaultdict

from items import area


# Each of the large families still owns its own rows. Small, related items
# share a row budget so the dump tab can take another inventory.
RELATED = {
    'Crafting materials': 'Materials', 'Bones': 'Materials',
    'Trial Coins': 'Trials', 'Inscribed Ultimatum': 'Trials',
    'Catalysts': 'Crafting extras', 'Omens': 'Crafting extras',
    'Liquid emotions': 'Crafting extras', 'Distilled emotions': 'Crafting extras',
    'Fossils': 'Crafting extras', 'Other currency': 'Crafting extras',
    'Map Fragments': 'Map access', 'Breachstones': 'Map access',
    'Expedition Logbook': 'Map access', 'Waystones': 'Map access',
    'Vault Keys': 'Map access', 'Pinnacle Keys': 'Map access',
    'Charms': 'Charms and augments', 'Other augments': 'Charms and augments',
    'Soul cores': 'Charms and augments',
}


def category(spec):
    family = spec['family']
    return spec['tab'], RELATED.get(family, family)


def assign(items, ids, slots, targets):
    """Preserve every item already in a legal slot, even if its name sorts later."""
    if len(ids) != len(slots):
        raise ValueError('Wrong number of category slots')
    fixed = set(ids).intersection(slots)
    for i in sorted(fixed):
        targets[i] = i
    todo = sorted((i for i in ids if i not in fixed), key=lambda i: (items[i]['key'], i))
    for i, p in zip(todo, (p for p in slots if p not in fixed)):
        targets[i] = p


def pack_rows(items, pack_gear):
    targets = {}
    gear, groups = {}, defaultdict(list)
    for i, it in sorted(items.items()):
        if it['w'] * it['h'] > 1:
            gear[i] = it
        else:
            groups[category(it)].append(i)

    # Keep the existing rectangle packer, without alphabetizing equal shapes
    # all over again every time a new piece of gear is added.
    rectangles = pack_gear(gear, True)
    shapes = defaultdict(list)
    occupied = defaultdict(dict)
    for i, p in rectangles.items():
        it = gear[i]
        shapes[it['tab'], it['w'], it['h'], it['family']].append(i)
        for cell in area(p, it['w'], it['h']):
            occupied[cell // 12][cell] = it.get('cls')
    for ids in shapes.values():
        assign(gear, ids, [rectangles[i] for i in ids], targets)

    rows = {r: list(range(12*r, 12*r+12)) for r in range(72) if r not in occupied}
    slots = {g: [] for g in groups}
    # A belt-only row can also hold rings and amulets. Never put jewels,
    # runes or crafting supplies in a gap between large pieces of equipment.
    accessories = (1, 'Jewellery')
    if accessories in groups:
        for r, used in sorted(occupied.items()):
            if r // 12 == 1 and set(used.values()) == {'belts'}:
                free = [p for p in range(12*r, 12*r+12) if p not in used]
                remaining = len(groups[accessories]) - len(slots[accessories])
                slots[accessories].extend(free[:remaining])

    # A category owns whole rows. Claim existing rows before allocating new
    # ones, so crossing a 12-item boundary does not shift the next category.
    need = {g: (len(ids)-len(slots[g])+11)//12 for g, ids in groups.items()}
    owners = defaultdict(list)

    counts = defaultdict(lambda: defaultdict(int))
    for g, ids in groups.items():
        for i in ids:
            counts[i // 12][g] += 1

    def allocate(available, eligible, dump=False):
        def claim(g, r):
            owners[g].append(r)
            available.remove(r)
            need[g] -= 1

        # When converting the old mixed layout, give larger groups whole
        # blocks first. Keep their old order where possible. Once dedicated
        # rows exist, reuse them even when a family needs another row.
        mixed = sum(len(counts[r]) > 1 for r in available)
        if not dump and mixed > 1:
            sizes = {}
            room = len(available)
            by_size = sorted(eligible, key=lambda k: (-len(groups[k]), k))
            for g in by_size:
                if 0 < need[g] <= room:
                    sizes[g] = need[g]
                    room -= need[g]
            for g in by_size:
                if room and g not in sizes and need[g]:
                    sizes[g] = min(room, need[g])
                    room -= sizes[g]

            def first_seen(g):
                return min((r for r in available if counts[r].get(g)), default=72), g

            for g in sorted(sizes, key=first_seen):
                for _ in range(sizes[g]):
                    claim(g, min(available))
            return

        scores = [(-n, g, r) for r in available for g, n in counts[r].items()
                  if g in eligible and (not dump or r*12+11 in groups[g])]
        for _, g, r in sorted(scores):
            if need[g] and r in available:
                claim(g, r)
        for g in sorted(eligible, key=lambda k: (-len(groups[k]), k)):
            while need[g] and available:
                def proximity(r):
                    distance = min((abs(r-o) for o in owners[g] if r//12 == o//12), default=72)
                    return distance, -r if dump else r
                claim(g, min(available, key=proximity))

    spare = set()
    for tab in range(1, 6):
        available = {r for r in rows if r//12 == tab}
        allocate(available, [g for g in groups if g[0] == tab])
        spare.update(available)
    allocate(spare, [g for g in groups if need[g]])

    # The dump grows up from the bottom. Assign its rows by their existing
    # occupants too, so adding a row below a full storage tab costs one move.
    bottom = [r for r in reversed(range(12)) if r in rows]
    # A dump row is established only if it reaches the right edge. Loose
    # loot at the left should not dictate a new overflow layout.
    if sum(need.values()) <= len(bottom):
        allocate(set(bottom[:sum(need.values())]), [g for g in groups if need[g]], dump=True)

    for g in groups:
        def rank(r):
            return (r//12 == 0, r//12 != g[0], -r if r < 12 else r)
        for r in sorted(owners[g], key=rank):
            free = rows[r][::-1] if r < 12 else rows[r]
            slots[g].extend(free[:len(groups[g]) - len(slots[g])])

    # Only if dedicated rows physically cannot fit, compact the overflow
    # in tab 1. Storage tabs still keep every category boundary.
    if any(need.values()):
        dump = [p for r in bottom for p in reversed(rows[r])]
        for g in sorted(groups):
            count = len(groups[g])-len(slots[g])
            if count > len(dump):
                raise ValueError('Not enough room for category rows. Free some space in Stuff.')
            slots[g].extend(dump[:count])
            del dump[:count]

    for g, ids in groups.items():
        assign(items, ids, slots[g], targets)
    return targets

