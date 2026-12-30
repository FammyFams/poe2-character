"""Build and validate a complete merge plan before clicking anything."""
from collections import Counter
from typing import NamedTuple
import re

from items import identify, describe, group
from stack_plan import plan_stacks


# English PoE2 clipboard text. Keep every other character in the identity,
# including the maximum, item level, modifiers and any restrictions.
_HINT = '\nShift click to unstack.'
_NUMBER = r"(?:[1-9][0-9]{0,2}(?:,[0-9]{3})+|[1-9][0-9]*)"
_SIZE = re.compile(r"^Stack Size: (" + _NUMBER + ")/(" + _NUMBER + r")$", re.M)


_PRICE = re.compile(r"\n--------\nNote: ~[^\n]*\Z")


class Merge(NamedTuple):
    source: int
    dest: int
    amount: int
    left: int
    total: int


def stack_info(text):
    """Return (exact identity, count, capacity), or None for non-stacks."""
    if 'Stack Size:' not in text:
        return None
    match = _SIZE.search(text)
    if not match or text.count('Stack Size:') != 1:
        raise ValueError('Unrecognized stack size. Stopping before moving items.')
    count, cap = (int(n.replace(',', '')) for n in match.groups())
    if count > cap:
        raise ValueError('Stack exceeds its listed capacity')
    identity = text[:match.start(1)] + '#' + text[match.end(1):]
    if count > 1 and identity.endswith(_HINT):
        identity = identity[:-len(_HINT)]
    return identity, count, cap


def with_count(text, count):
    _, original, cap = stack_info(text)
    if not 1 <= count <= cap:
        raise ValueError('Invalid replacement count')
    m = _SIZE.search(text)
    value = format(count, ',') if ',' in m[2] else str(count)
    result = text[:m.start(1)] + value + text[m.end(1):]
    if original == 1 and count > 1:
        return result + _HINT
    if original > 1 and count == 1 and result.endswith(_HINT):
        return result[:-len(_HINT)]
    return result


def without_prices(data):
    """Drop trade price notes. The game can clear one when it moves an item."""
    return {slot: _PRICE.sub('', text) for slot, text in data.items()}


def inventory(data):
    """Count each piece of gear once and each stack by its actual units."""
    totals = Counter()
    for item in identify(data).values():
        text = item['text']
        info = stack_info(text)
        if info:
            totals[('stack', info[0])] += info[1]
        else:
            totals[('single', text)] += 1
    return totals


def can_merge(text):
    """Leave pieces that may turn into another item at the cap untouched."""
    cls, name, _ = describe(text)
    if re.search(r'\b(?:splinters?|shards?|fragments?|combine[sd]?|automatically|'
                 r'full stack|when stacked|when full)\b', text, re.I):
        return False
    family = group(cls, name, 1, 1)[1]
    return family in {'Essences', 'Crafting materials', 'Bones', 'Catalysts',
                      'Omens', 'Liquid emotions', 'Runes', 'Soul cores',
                      'Other augments', 'Distilled emotions', 'Fossils'}


def apply_merge(board, move):
    """Check one whole-stack transfer, then update a simulated board in place."""
    s, d, units, left, total = move
    if s == d or s not in board or d not in board:
        raise ValueError('Invalid merge slots')
    src = stack_info(board[s])
    dst = stack_info(board[d])
    # Types that may convert at a full stack are safe only while below it.
    if (not can_merge(board[s]) or not can_merge(board[d])) and (not dst or total >= dst[2]):
        raise ValueError("Unsafe stack type")
    if not src or not dst or src[0] != dst[0] or src[2] != dst[2]:
        raise ValueError('Items do not match exactly')
    if (src[1] >= src[2] or units <= 0 or units != min(src[1], dst[2] - dst[1])
            or left != src[1] - units or total != dst[1] + units):
        raise ValueError('Unexpected merge quantities')
    board[d] = with_count(board[d], total)
    if left:
        board[s] = with_count(board[s], left)
    else:
        del board[s]


def consolidate(data):
    items = identify(data)
    found = {}
    sums = Counter()
    for slot, item in items.items():
        info = stack_info(item['text'])
        if info and info[2] > 1 and item['w'] == item['h'] == 1:
            found[slot] = info
            sums[info[0], info[2]] += info[1]
    # Other types merge only if everything found together stays below a full stack.
    stacks = {slot: info for slot, info in found.items()
              if can_merge(data[slot]) or sums[info[0], info[2]] < info[2]}

    board = dict(data)
    merges = []
    for s, d, units in plan_stacks(stacks):
        left = stack_info(board[s])[1] - units
        total = stack_info(board[d])[1] + units
        move = Merge(s, d, units, left, total)
        apply_merge(board, move)
        merges.append(move)
    if inventory(data) != inventory(board):
        raise ValueError('Stack plan changed the inventory')
    partial = set()
    for text in board.values():
        info = stack_info(text)
        if info and info[1] < info[2] and (
                can_merge(text) or sums[info[0], info[2]] < info[2]):
            if info[0] in partial:
                raise ValueError('Incomplete consolidation')
            partial.add(info[0])
    return board, merges
