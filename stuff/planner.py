"""Offline Path of Exile 2 stash organizer planner (Python 3.8 stdlib).

Six 12x12 stash tabs indexed 0..863 in row-major order per tab:
    pos = tab * 144 + row * 12 + col
"""

import heapq
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

TABS = 6
TAB_DIM = 12
TAB_SIZE = TAB_DIM * TAB_DIM  # 144
TOTAL_SLOTS = TABS * TAB_SIZE  # 864
MAX_ITEM_DIM = 4

TAB_ORDERS = tuple(tuple((t + d) % TABS for d in range(TABS)) for t in range(TABS))

VALID_POS = {}  # type: Dict[Tuple[int, int], Tuple[int, ...]]
TAB_VALID_POS = {}  # type: Dict[Tuple[int, int, int], Tuple[int, ...]]
RECT_CELLS = {}  # type: Dict[Tuple[int, int], Dict[int, Tuple[int, ...]]]
RECT_MASK = {}  # type: Dict[Tuple[int, int], Dict[int, int]]
RECT_BORDER = {}  # type: Dict[Tuple[int, int], Dict[int, Tuple[int, int]]]


def _init_geometry() -> None:
    for w in range(1, MAX_ITEM_DIM + 1):
        for h in range(1, MAX_ITEM_DIM + 1):
            all_pos = []  # type: List[int]
            cells_map = {}  # type: Dict[int, Tuple[int, ...]]
            mask_map = {}  # type: Dict[int, int]
            border_map = {}  # type: Dict[int, Tuple[int, int]]
            for tab in range(TABS):
                base = tab * TAB_SIZE
                tab_pos = []  # type: List[int]
                for row in range(TAB_DIM - h + 1):
                    for col in range(TAB_DIM - w + 1):
                        pos = base + row * TAB_DIM + col
                        cells = tuple(
                            base + (row + dr) * TAB_DIM + (col + dc)
                            for dr in range(h)
                            for dc in range(w)
                        )
                        mask = 0
                        for c in cells:
                            mask |= 1 << c
                        border_mask = 0
                        wall_sides = 0
                        # Top and bottom edges
                        for dc in range(w):
                            if row == 0:
                                wall_sides += 1
                            else:
                                border_mask |= 1 << (base + (row - 1) * TAB_DIM + (col + dc))
                            if row + h == TAB_DIM:
                                wall_sides += 1
                            else:
                                border_mask |= 1 << (base + (row + h) * TAB_DIM + (col + dc))
                        # Left and right edges
                        for dr in range(h):
                            if col == 0:
                                wall_sides += 1
                            else:
                                border_mask |= 1 << (base + (row + dr) * TAB_DIM + (col - 1))
                            if col + w == TAB_DIM:
                                wall_sides += 1
                            else:
                                border_mask |= 1 << (base + (row + dr) * TAB_DIM + (col + w))

                        tab_pos.append(pos)
                        all_pos.append(pos)
                        cells_map[pos] = cells
                        mask_map[pos] = mask
                        border_map[pos] = (border_mask, wall_sides)
                TAB_VALID_POS[(w, h, tab)] = tuple(tab_pos)
            VALID_POS[(w, h)] = tuple(all_pos)
            RECT_CELLS[(w, h)] = cells_map
            RECT_MASK[(w, h)] = mask_map
            RECT_BORDER[(w, h)] = border_map


_init_geometry()


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _bitcount(mask: int) -> int:
    return bin(mask).count("1") if mask else 0


def _pos_rank(pref_tab: int, pos: int) -> Tuple[int, int]:
    tab, rem = divmod(pos, TAB_SIZE)
    return ((tab - pref_tab) % TABS, rem)


def _validate_items(items: Dict[int, Dict[str, Any]]) -> None:
    if not isinstance(items, dict):
        raise ValueError("items must be a dict")
    occupied = 0
    for item_id, spec in items.items():
        if not _is_int(item_id) or not (0 <= item_id < TOTAL_SLOTS):
            raise ValueError("Invalid item position ID: {!r}".format(item_id))
        if not isinstance(spec, dict):
            raise ValueError("Item spec must be a dict for ID {}".format(item_id))
        for field in ("w", "h", "tab", "key"):
            if field not in spec:
                raise ValueError("Missing {!r} for item ID {}".format(field, item_id))
        w = spec["w"]
        h = spec["h"]
        tab = spec["tab"]
        if not _is_int(w) or not (1 <= w <= MAX_ITEM_DIM):
            raise ValueError("Invalid width {!r} for item ID {}".format(w, item_id))
        if not _is_int(h) or not (1 <= h <= MAX_ITEM_DIM):
            raise ValueError("Invalid height {!r} for item ID {}".format(h, item_id))
        if not _is_int(tab) or not (0 <= tab < TABS):
            raise ValueError("Invalid preferred tab {!r} for item ID {}".format(tab, item_id))
        masks = RECT_MASK[(w, h)]
        if item_id not in masks:
            raise ValueError(
                "Item ID {} ({}x{}) does not fit within a single 12x12 tab".format(
                    item_id, w, h
                )
            )
        mask = masks[item_id]
        if occupied & mask:
            raise ValueError("Initial items overlap at item ID {}".format(item_id))
        occupied |= mask


def _pack_targets(items: Dict[int, Dict[str, Any]], reserve_first: bool = False) -> Dict[int, int]:
    def order(pref):
        tabs = TAB_ORDERS[pref]
        if reserve_first and pref == 1:
            tabs = (1, 5, 4, 3, 2)  # Extra gear goes to tab 6 first.
        return tuple(t for t in tabs if t != 0) + (0,) if reserve_first else tabs

    def rank(i):
        # Equal stacks must keep their relative order on a second sort.
        pref = items[i]["tab"]
        if not reserve_first:
            return _pos_rank(pref, i)
        tab, offset = divmod(i, TAB_SIZE)
        return order(pref).index(tab), -offset if tab == 0 else offset

    ordered = sorted(
        items.keys(),
        key=lambda i: (
            items[i]["tab"],
            items[i]["key"],
            -(items[i]["w"] * items[i]["h"]),
            -items[i]["h"],
            -items[i]["w"],
            rank(i),
        ),
    )

    packed_mask = 0
    targets = {}  # type: Dict[int, int]
    overflow = []  # type: List[int]

    # Pass 1: pack into preferred tabs first so one tab's overflow does not
    # displace another tab's preferred items.
    for item_id in ordered:
        spec = items[item_id]
        w, h, pref_tab = spec["w"], spec["h"], spec["tab"]
        masks = RECT_MASK[(w, h)]
        placed = False
        for pos in TAB_VALID_POS[(w, h, pref_tab)]:
            m = masks[pos]
            if (packed_mask & m) == 0:
                targets[item_id] = pos
                packed_mask |= m
                placed = True
                break
        if not placed:
            overflow.append(item_id)

    # Try every storage tab before the dump tab. Fill it from the bottom
    # right so the largest possible block at the top stays clear.
    for item_id in overflow:
        spec = items[item_id]
        w, h, pref_tab = spec["w"], spec["h"], spec["tab"]
        masks = RECT_MASK[(w, h)]
        placed = False
        for tab in order(pref_tab)[1:]:
            positions = TAB_VALID_POS[(w, h, tab)]
            for pos in reversed(positions) if reserve_first and tab == 0 else positions:
                m = masks[pos]
                if (packed_mask & m) == 0:
                    targets[item_id] = pos
                    packed_mask |= m
                    placed = True
                    break
            if placed:
                break
        if not placed:
            raise ValueError(
                "Cannot pack item ID {} ({}x{}) into {} tabs".format(item_id, w, h, TABS)
            )

    return targets


class _Board:
    def __init__(
        self, items: Dict[int, Dict[str, Any]], targets: Dict[int, int]
    ) -> None:
        self.all_ids = tuple(sorted(items.keys()))
        self.dims = {}  # type: Dict[int, Tuple[int, int]]
        self.area = {}  # type: Dict[int, int]
        self.cur = {}  # type: Dict[int, int]
        self.cur_mask = {}  # type: Dict[int, int]
        self.targets = targets
        self.target_mask = {}  # type: Dict[int, int]
        self.owner = [None] * TOTAL_SLOTS  # type: List[Optional[int]]
        self.board_mask = 0
        self.tab_free = [TAB_SIZE] * TABS
        self.total_free = TOTAL_SLOTS
        self.unplaced = set()  # type: Set[int]
        self.unplaced_targets_mask = 0
        self.steps = []  # type: List[Tuple[int, int, int]]

        for item_id, spec in items.items():
            w, h = spec["w"], spec["h"]
            self.dims[item_id] = (w, h)
            area = w * h
            self.area[item_id] = area
            self.cur[item_id] = item_id
            cm = RECT_MASK[(w, h)][item_id]
            self.cur_mask[item_id] = cm
            tm = RECT_MASK[(w, h)][targets[item_id]]
            self.target_mask[item_id] = tm
            for c in RECT_CELLS[(w, h)][item_id]:
                self.owner[c] = item_id
            self.board_mask |= cm
            self.tab_free[item_id // TAB_SIZE] -= area
            self.total_free -= area
            if item_id != targets[item_id]:
                self.unplaced.add(item_id)
                self.unplaced_targets_mask |= tm

    def _apply_move(self, item_id: int, dst: int, record: bool) -> None:
        src = self.cur[item_id]
        w, h = self.dims[item_id]
        sm = self.cur_mask[item_id]
        dm = RECT_MASK[(w, h)][dst]
        if src == dst or (self.board_mask & dm) != 0:
            raise ValueError("Illegal move ({}, {}, {})".format(item_id, src, dst))
        cells_map = RECT_CELLS[(w, h)]
        owner = self.owner
        for c in cells_map[src]:
            owner[c] = None
        for c in cells_map[dst]:
            owner[c] = item_id
        self.board_mask = (self.board_mask ^ sm) | dm
        area = self.area[item_id]
        self.tab_free[src // TAB_SIZE] += area
        self.tab_free[dst // TAB_SIZE] -= area
        self.cur[item_id] = dst
        self.cur_mask[item_id] = dm

        tgt = self.targets[item_id]
        if src == tgt:
            self.unplaced.add(item_id)
            self.unplaced_targets_mask |= self.target_mask[item_id]
        elif dst == tgt:
            self.unplaced.remove(item_id)
            self.unplaced_targets_mask ^= self.target_mask[item_id]

        if record:
            self.steps.append((item_id, src, dst))

    def move(self, item_id: int, dst: int) -> None:
        self._apply_move(item_id, dst, True)

    def checkpoint(self) -> int:
        return len(self.steps)

    def rollback(self, cp: int) -> None:
        while len(self.steps) > cp:
            item_id, src, _dst = self.steps.pop()
            self._apply_move(item_id, src, False)

    def state_key(self) -> Tuple[int, ...]:
        cur = self.cur
        return tuple(cur[i] for i in self.all_ids)

    def blockers_of_rect(self, pos: int, w: int, h: int) -> Set[int]:
        owner = self.owner
        res = set()  # type: Set[int]
        for c in RECT_CELLS[(w, h)][pos]:
            o = owner[c]
            if o is not None:
                res.add(o)
        return res

    def movable_shapes(self) -> Set[Tuple[int, int]]:
        """Return the set of item shapes that currently have an empty rectangle."""
        result = set()  # type: Set[Tuple[int, int]]
        checked = set()  # type: Set[Tuple[int, int]]
        board_mask = self.board_mask
        for dims in self.dims.values():
            if dims in checked:
                continue
            checked.add(dims)
            w, h = dims
            area = w * h
            if self.total_free < area:
                continue
            masks = RECT_MASK[dims]
            found = False
            for tab in range(TABS):
                if self.tab_free[tab] < area:
                    continue
                for pos in TAB_VALID_POS[(w, h, tab)]:
                    if (board_mask & masks[pos]) == 0:
                        found = True
                        break
                if found:
                    break
            if found:
                result.add(dims)
        return result

    def find_scratch(
        self, item_id: int, forbidden_mask: int = 0, compact: bool = False
    ) -> Optional[int]:
        w, h = self.dims[item_id]
        area = self.area[item_id]
        if self.total_free < area:
            return None

        blocked = self.board_mask | forbidden_mask
        masks = RECT_MASK[(w, h)]
        borders = RECT_BORDER[(w, h)]
        own_tmask = self.target_mask[item_id]
        unplaced_tmask = self.unplaced_targets_mask
        cur_tab = self.cur[item_id] // TAB_SIZE
        tgt_tab = self.targets[item_id] // TAB_SIZE

        best_pos = None  # type: Optional[int]
        best_score = None  # type: Optional[Tuple[int, ...]]

        for tab in range(TABS):
            if self.tab_free[tab] < area:
                continue
            same_tab = 0 if (tab == cur_tab or tab == tgt_tab) else 1
            t_free = self.tab_free[tab]
            for pos in TAB_VALID_POS[(w, h, tab)]:
                m = masks[pos]
                if blocked & m:
                    continue
                own_ov = 1 if (m & own_tmask) else 0
                tgt_ov_mask = m & unplaced_tmask
                tgt_ov = _bitcount(tgt_ov_mask) if tgt_ov_mask else 0
                if compact:
                    bmask, walls = borders[pos]
                    touch = walls + _bitcount(bmask & self.board_mask)
                    score = (own_ov, tgt_ov, -touch, t_free, same_tab, -pos)
                else:
                    score = (own_ov, tgt_ov, same_tab, -t_free, -pos)
                if best_score is None or score < best_score:
                    best_score = score
                    best_pos = pos
        return best_pos


def _drain_direct(board: _Board) -> None:
    while board.unplaced:
        ready = [
            u for u in board.unplaced if (board.board_mask & board.target_mask[u]) == 0
        ]
        if not ready:
            break
        ready.sort(
            key=lambda u: (
                0 if (board.cur_mask[u] & board.unplaced_targets_mask) else 1,
                -board.area[u],
                u,
            )
        )
        u = ready[0]
        board.move(u, board.targets[u])


def _try_direct_unblock(board: _Board) -> bool:
    candidates = []  # type: List[Tuple[int, int, int, Set[int]]]
    for v in board.unplaced:
        w, h = board.dims[v]
        blks = board.blockers_of_rect(board.targets[v], w, h)
        candidates.append((len(blks), -board.area[v], v, blks))
    candidates.sort()

    for _, _, v, blks in candidates:
        cp = board.checkpoint()
        forbidden = board.target_mask[v]
        ordered_blks = sorted(blks, key=lambda b: (-board.area[b], b))
        ok = True
        for b in ordered_blks:
            s = board.find_scratch(b, forbidden_mask=forbidden, compact=False)
            if s is None:
                ok = False
                break
            board.move(b, s)
        if ok:
            board.move(v, board.targets[v])
            return True
        board.rollback(cp)
    return False


def _evacuate_item(
    board: _Board,
    item_id: int,
    forbidden_mask: int,
    locked: Set[int],
    strict: bool,
    depth: int,
    max_depth: int,
) -> bool:
    s = board.find_scratch(
        item_id, forbidden_mask=forbidden_mask, compact=(depth < max_depth)
    )
    if s is not None:
        board.move(item_id, s)
        return True
    if depth <= 0:
        return False

    w, h = board.dims[item_id]
    area = board.area[item_id]
    if board.total_free < area:
        return False

    masks = RECT_MASK[(w, h)]
    avoid = forbidden_mask | board.cur_mask[item_id]
    own_tmask = board.target_mask[item_id]
    movable = board.movable_shapes() if depth == 1 else None

    candidates = []  # type: List[Tuple[Tuple[int, ...], int, Set[int]]]
    for pos in VALID_POS[(w, h)]:
        r_mask = masks[pos]
        if avoid & r_mask:
            continue
        occ = board.blockers_of_rect(pos, w, h)
        if not occ:
            board.move(item_id, pos)
            return True
        if occ & locked:
            continue
        if strict and any(board.area[y] >= area for y in occ):
            continue
        if any(board.total_free < board.area[y] for y in occ):
            continue
        if movable is not None and not any(board.dims[y] in movable for y in occ):
            continue
        num_placed = sum(1 for y in occ if y not in board.unplaced)
        max_occ_area = max(board.area[y] for y in occ)
        sum_occ_area = sum(board.area[y] for y in occ)
        own_ov = 1 if (r_mask & own_tmask) else 0
        score = (num_placed, max_occ_area, sum_occ_area, len(occ), own_ov, -pos)
        candidates.append((score, pos, occ))

    candidates.sort(key=lambda entry: entry[0])
    for _, pos, occ in candidates[:24]:
        r_mask = masks[pos]
        ordered_occ = sorted(occ, key=lambda y: (-board.area[y], y))
        # First try keeping parent's forbidden_mask clean; if that fails,
        # allow evacuated occupants to temporarily park outside r_mask.
        for sub_forbidden in (
            (forbidden_mask | r_mask, r_mask) if forbidden_mask else (r_mask,)
        ):
            cp = board.checkpoint()
            sub_locked = locked | {item_id}
            ok = True
            for idx, y in enumerate(ordered_occ):
                remaining = set(ordered_occ[idx + 1 :])
                if not _evacuate_item(
                    board,
                    y,
                    sub_forbidden,
                    sub_locked | remaining,
                    strict,
                    depth - 1,
                    max_depth,
                ):
                    ok = False
                    break
                sub_locked.add(y)
            if ok and (board.board_mask & r_mask) == 0:
                board.move(item_id, pos)
                return True
            board.rollback(cp)

    return False


def _try_clear_unblock(
    board: _Board, visited: Set[Tuple[int, ...]], strict: bool
) -> bool:
    candidates = []  # type: List[Tuple[int, int, int, Set[int]]]
    for v in board.unplaced:
        w, h = board.dims[v]
        blks = board.blockers_of_rect(board.targets[v], w, h)
        candidates.append((-board.area[v], len(blks), v, blks))
    candidates.sort()

    max_depth = 3 if strict else 2
    for _, _, v, blks in candidates:
        cp = board.checkpoint()
        forbidden = board.target_mask[v]
        if strict:
            locked = {
                p
                for p in board.all_ids
                if p not in board.unplaced and board.area[p] >= board.area[v]
            }
        else:
            locked = set()

        ordered_blks = sorted(blks, key=lambda b: (-board.area[b], b))
        ok = True
        for idx, b in enumerate(ordered_blks):
            # b might have moved already if another blocker's evacuation shifted it
            if (board.cur_mask[b] & forbidden) == 0:
                continue
            remaining = set(ordered_blks[idx + 1 :])
            if not _evacuate_item(
                board,
                b,
                forbidden,
                locked | remaining,
                strict,
                max_depth,
                max_depth,
            ):
                ok = False
                break
            locked.add(b)

        if ok:
            if (board.board_mask & forbidden) == 0:
                board.move(v, board.targets[v])
                visited.add(board.state_key())
                return True
            state = board.state_key()
            if state not in visited:
                visited.add(state)
                return True

        board.rollback(cp)
    return False


def _plan_moves(
    items: Dict[int, Dict[str, Any]], targets: Dict[int, int]
) -> List[Tuple[int, int, int]]:
    board = _Board(items, targets)
    visited = {board.state_key()}
    max_iters = max(2000, len(items) * 20)

    for _ in range(max_iters):
        _drain_direct(board)
        if not board.unplaced:
            return board.steps
        visited.add(board.state_key())

        if _try_direct_unblock(board):
            continue
        if not board.movable_shapes():
            raise ValueError(
                "Items are blocked and cannot be moved to target positions"
            )
        if _try_clear_unblock(board, visited, strict=True):
            continue
        if _try_clear_unblock(board, visited, strict=False):
            continue
        raise ValueError("Items are blocked and cannot be moved to target positions")

    raise ValueError("Move planning exceeded iteration limit (blocked configuration)")


def plan(
    items: Dict[int, Dict[str, Any]], *, reserve_first: bool = False
) -> Tuple[Dict[int, int], List[Tuple[int, int, int]]]:
    """Plan deterministic sorted stash packing and collision-free move steps.

    Args:
        items: Dict mapping original top-left position ID (0..863) to
            {'w': 1..4, 'h': 1..4, 'tab': 0..5, 'key': tuple sort key}.

        reserve_first: For classified Stuff items, use stable category rows
            with tab 1 reserved for loot and bottom-up overflow.

    Returns:
        (targets, steps):
            targets: Dict mapping each item ID to its final top-left position.
            steps: List of (item_id, src, dst) integer tuples where each move
                places the item into a currently empty rectangle within one tab,
                disjoint from all occupied cells including its own source.
    """
    _validate_items(items)
    if not items:
        return {}, []
    if reserve_first and any(spec["tab"] == 0 for spec in items.values()):
        raise ValueError("Reserved tab cannot be a preferred destination")
    if reserve_first and all('family' in spec for spec in items.values()):
        from category_rows import pack_rows
        targets = pack_rows(items, _pack_targets)
    else:
        targets = _pack_targets(items, reserve_first)
    steps = _plan_moves(items, targets)
    return targets, steps


def moves(
    before: Sequence[Optional[int]], after: Sequence[Optional[int]]
) -> List[Tuple[int, int]]:
    """Plan 1x1 moves from `before` to `after` using only currently empty holes.

    Args:
        before: Sequence of distinct ints or None holes.
        after: Equal-length sequence containing the exact same distinct ints
            and None holes in the desired final positions.

    Returns:
        List of (src, dst) index pairs moving an item into a currently None slot.

    Raises:
        ValueError: If inputs are invalid or the rearrangement is impossible.
    """
    if not isinstance(before, (list, tuple)) or not isinstance(after, (list, tuple)):
        raise ValueError("before and after must be sequences")
    n = len(before)
    if len(after) != n:
        raise ValueError("before and after must have equal length")

    cur = list(before)
    pos = {}  # type: Dict[int, int]
    for i, val in enumerate(cur):
        if val is None:
            continue
        if not _is_int(val):
            raise ValueError("Items must be ints or None, got {!r}".format(val))
        if val in pos:
            raise ValueError("Duplicate item {!r} in before".format(val))
        pos[val] = i

    seen_after = set()  # type: Set[int]
    for val in after:
        if val is None:
            continue
        if not _is_int(val):
            raise ValueError("Items must be ints or None, got {!r}".format(val))
        if val in seen_after:
            raise ValueError("Duplicate item {!r} in after".format(val))
        seen_after.add(val)

    if seen_after != set(pos.keys()):
        raise ValueError("before and after must contain the exact same items")

    if cur == list(after):
        return []

    ready = []  # type: List[int]
    idle = []  # type: List[int]
    for i, val in enumerate(cur):
        if val is None:
            if after[i] is not None:
                heapq.heappush(ready, i)
            else:
                heapq.heappush(idle, i)

    if not ready and not idle:
        raise ValueError("No free hole available to perform moves")

    result = []  # type: List[Tuple[int, int]]
    scan = 0

    while True:
        while ready:
            dst = heapq.heappop(ready)
            want = after[dst]
            assert want is not None
            src = pos[want]
            cur[dst] = want
            cur[src] = None
            pos[want] = dst
            result.append((src, dst))
            if after[src] is not None:
                heapq.heappush(ready, src)
            else:
                heapq.heappush(idle, src)

        while scan < n and (cur[scan] is None or cur[scan] == after[scan]):
            scan += 1
        if scan == n:
            break

        if not idle:
            raise ValueError("No free hole available to break cycle")

        dst = heapq.heappop(idle)
        val = cur[scan]
        assert val is not None
        cur[dst] = val
        cur[scan] = None
        pos[val] = dst
        result.append((scan, dst))
        heapq.heappush(ready, scan)

    return result
