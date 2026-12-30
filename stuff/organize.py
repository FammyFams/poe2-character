"""On-demand local organizer for Stuff. No API, AI or network dependencies."""
import argparse
from collections import Counter
import json
from pathlib import Path
import time

from game import TABS, Game, clipboard, occupied, header, check, screen, center
from items import identify, describe
from stacking import apply_merge, consolidate, inventory, without_prices
from arrange import cells, schedule, switches, occupied_map

OUT=Path(__file__).resolve().parent/'local'
def save(name,values):
    OUT.mkdir(exist_ok=True)
    tmp=OUT/(name+'.tmp')
    tmp.write_text(json.dumps(values,ensure_ascii=False,indent=1),encoding='utf8')
    tmp.replace(OUT/name)

def scan_slots(game, tab):
    # A tab label can appear before its contents. Require two matching grids.
    previous = None
    frame = game.panel(tab)
    for _ in range(8):
        check(header(frame) == tab, 'Wrong tab during scan')
        try:
            slots = [p for p in range(144*tab, 144*(tab+1)) if occupied(frame,p)]
        except RuntimeError:
            previous = None
        else:
            if previous == slots:
                return slots
            previous = slots
        time.sleep(.13)
        frame = game.panel()
    raise RuntimeError('Unstable grid on tab %d' % (tab+1))


def scan(game,name='scan.json'):
    cells={}
    for tab in range(TABS):
        slots = scan_slots(game, tab)
        print('Stuff',tab+1,'-',len(slots),'occupied cells',flush=True)
        for i,pos in enumerate(slots):
            if i and i%30==0:
                check(header(game.panel())==tab,'Selected tab changed')
            cells[pos]=game.read(pos)
        check(header(game.panel())==tab,'Selected tab changed')
        save('partial.json',cells)
    game.panel(game.original)
    save(name,cells)
    return cells

def load_scan(name='scan.json'):
    return {int(k):v for k,v in json.loads((OUT/name).read_text(encoding='utf8')).items()}

def summary(cells):
    items=identify(cells)
    print(len(items),'items;',144*TABS-len(cells),'free cells')
    print("1 Dump tab (overflow only)")
    for t in range(1,TABS):
        print(t+1,Counter(i['family'] for i in items.values() if i['tab']==t))
    return items

def address(pos):
    return '%d %s%d' % (1+pos//144,chr(65+pos%12),1+pos%144//12)

def prepare(data,tab):
    from planner import plan
    items=summary(data)
    targets,raw=plan(items,reserve_first=True)
    steps=schedule(items,targets,raw,tab)
    print(len(steps),'moves. Tab switches:',switches(raw,tab),'->',switches(steps,tab))
    print('Free by tab:',[144-sum(x//144==t for x in occupied_map(items,targets)) for t in range(TABS)])
    save('moves.json',[[address(s),address(d),items[i]['name']] for i,s,d in steps])
    save('targets.json',targets)
    print('Preview saved to', OUT/'moves.json')
    return items,targets,steps

def verify_board(frame,tab,board,game=None):
    # The client can draw a pickup or placement late. Look again briefly, then judge.
    for _ in range(6 if game else 0):
        if header(frame)==tab and all(occupied(frame,p)==(p in board) for p in range(144*tab,144*(tab+1))):
            break
        time.sleep(.15)
        frame=game.panel()
    check(header(frame)==tab,'Wrong tab')
    for p in range(144*tab,144*(tab+1)):
        check(occupied(frame,p)==(p in board),'Unexpected contents at '+address(p))


def merge_stacks(game, data, moves, result):
    """Verify both ends before pickup and read back both counts after placement."""
    board = dict(data)

    def inspect(pos):
        verify_board(game.panel(pos // 144), pos // 144, board)
        check(game.read(pos) == board[pos], 'Stack changed at ' + address(pos))

    for index, move in enumerate(moves, 1):
        s, d = move.source, move.dest
        a, b = s // 144, d // 144
        print('Merge %d/%d  %s -> %s  %d units' %
              (index, len(moves), address(s), address(d), move.amount), flush=True)
        inspect(d)
        inspect(s)
        updated = dict(board)
        apply_merge(updated, move)
        game.carry = True
        game.click(center(s))
        del board[s]
        verify_board(game.panel(), a, board, game)
        if a != b:
            verify_board(game.panel(b), b, board, game)
        game.click(center(d))
        # When a stack overflows, return the remainder to its original cell.
        # Some clients may already have returned it. Never click a filled cell.
        frame = game.panel()
        if move.left:
            if a != b:
                verify_board(frame, b, board)
                frame = game.panel(a)
            check(header(frame) == a, 'Unexpected tab after combining')
            if not occupied(frame, s):
                verify_board(frame, a, board)
                game.click(center(s))
                frame = game.panel()
            verify_board(frame, a, updated, game)
        else:
            verify_board(frame, b, updated, game)
        board = updated
        if move.left:
            inspect(s)
        inspect(d)
        if a != b and not move.left:
            verify_board(game.panel(a), a, board, game)
        game.carry = False
        with (OUT/'progress.txt').open('a', encoding='utf-8') as log:
            log.write('Merge %s -> %s (%d units, %d left, %d combined)\n' %
                      (address(s), address(d), move.amount, move.left, move.total))
    check(board == result, 'Unexpected stack results')


def preview_merges(data):
    merged, merges = consolidate(data)
    summary_rows = []
    for move in merges:
        name = describe(data[move.source])[1]
        summary_rows.append(dict(item=name, source=address(move.source),
                                 destination=address(move.dest), transferred=move.amount,
                                 source_left=move.left, destination_total=move.total))
    save('merges.json', summary_rows)
    print(len(merges), 'merges;', len(data)-len(merged), 'cells freed.')
    return merged, merges

def execute(game,items,steps):
    board=occupied_map(items,{i:i for i in items})
    active_tab=None
    for index,(i,s,d) in enumerate(steps,1):
        it=items[i]
        a,b=s//144,d//144
        src,dst=cells(items,i,s),cells(items,i,d)
        check(all(board.get(x)==i for x in src) and dst.isdisjoint(board),'Stale move')
        print('%d/%d  %s -> %s  %s' % (index,len(steps),address(s),address(d),it['name']),flush=True)
        f=game.panel(a) if active_tab!=a else screen()
        verify_board(f,a,board)
        check(game.read(s)==it['text'],'Source changed at '+address(s))
        game.carry=True
        game.click(center(s,it['w'],it['h']))
        f=game.panel()
        for _ in range(6):
            if all(not occupied(f,p) for p in src):
                break
            time.sleep(.15)
            f=game.panel()
        check(header(f)==a and all(not occupied(f,p) for p in src),'Pickup not confirmed')
        for x in src:
            del board[x]
        if a!=b:
            f=game.panel(b)
        verify_board(f,b,board)
        check(all(not occupied(f,p) for p in dst),'Destination occupied')
        game.click(center(d,it['w'],it['h']))
        f=game.panel()
        for x in dst:
            board[x]=i
        verify_board(f,b,board,game)
        game.carry=False
        active_tab=b
        with (OUT/'progress.txt').open('a',encoding='utf-8') as log:
            log.write('%d %s -> %s %s\n' % (index,address(s),address(d),it['name']))

def expected(items,targets):
    return {slot:items[i]['text'] for slot,i in occupied_map(items,targets).items()}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['scan','plan','stack','sort'],nargs='?',default='plan')
    mode=parser.parse_args().mode
    if mode=='plan':
        merged, _ = preview_merges(load_scan())
        prepare(merged,0)
        return
    print('PoE2 automation risks account penalties. Open Stuff 1 to 6, empty cursor, clear search.')
    print('Mouse and Ctrl+C in 5 seconds. Hold F12 or move mouse to stop.',flush=True)
    time.sleep(5)
    game=Game()
    try:
        with clipboard():
            game.enter()
            data=scan(game)
            merged, merges = preview_merges(data)
            steps = []
            if mode != 'stack':
                items, targets, steps = prepare(merged, game.original)
            if mode in ('stack','sort') and (merges or steps):
                (OUT/'progress.txt').write_text('', encoding='utf-8')
                merge_stacks(game, data, merges, merged)
                wanted = merged
                if steps:
                    execute(game, items, steps)
                    wanted = expected(items, targets)
                print('Verifying contents of all six tabs...')
                after = scan(game, 'after.json')
                plain, target = without_prices(after), without_prices(wanted)
                check(inventory(plain) == inventory(without_prices(data)), 'Item totals differ. Review the scans.')
                check(plain == target, 'Final item text differs. Review before rerunning.')
                for pos, item in identify(wanted).items():
                    if after[pos] != wanted[pos]:
                        print('Price note changed on %s at %s.' % (item['name'],address(pos)))
                print('Verified all quantities and item positions.')
            elif mode in ('stack','sort'):
                print('Nothing to change.')
    finally:
        game.finish()

if __name__=='__main__':
    try:
        main()
    except (ValueError,RuntimeError,OSError) as exc:
        raise SystemExit('Stopped: '+str(exc))
