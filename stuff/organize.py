"""On-demand local organizer for Stuff. No API, AI or network dependencies."""
import argparse
from collections import Counter
import json
from pathlib import Path
import time

from game import Game, clipboard, occupied, header, check, screen, center
from items import identify
from arrange import cells, schedule, switches, occupied_map

OUT=Path(__file__).resolve().parent/'local'
def save(name,values):
    OUT.mkdir(exist_ok=True)
    tmp=OUT/(name+'.tmp')
    tmp.write_text(json.dumps(values,ensure_ascii=False,indent=1),encoding='utf8')
    tmp.replace(OUT/name)

def scan(game,name='scan.json'):
    cells={}
    for tab in range(4):
        frame=game.panel(tab)
        slots=[i for i in range(144*tab,144*(tab+1)) if occupied(frame,i)]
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
    print(len(items),'items;',576-len(cells),'free cells')
    print("1 Dump tab (overflow only)")
    for t in range(1,4):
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
    print('Free by tab:',[144-sum(x//144==t for x in occupied_map(items,targets)) for t in range(4)])
    save('moves.json',[[address(s),address(d),items[i]['name']] for i,s,d in steps])
    save('targets.json',targets)
    print('Preview saved to', OUT/'moves.json')
    return items,targets,steps

def verify_board(frame,tab,board):
    check(header(frame)==tab,'Wrong tab')
    for p in range(144*tab,144*(tab+1)):
        check(occupied(frame,p)==(p in board),'Unexpected contents at '+address(p))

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
        verify_board(f,b,board)
        game.carry=False
        active_tab=b
        with (OUT/'progress.txt').open('a',encoding='utf-8') as log:
            log.write('%d %s -> %s %s\n' % (index,address(s),address(d),it['name']))

def expected(items,targets):
    return {slot:items[i]['text'] for slot,i in occupied_map(items,targets).items()}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['scan','plan','sort'],nargs='?',default='plan')
    mode=parser.parse_args().mode
    if mode=='plan':
        prepare(load_scan(),0)
        return
    print('PoE2 automation risks account penalties. Open Stuff 1 2 3 4, empty cursor, clear search.')
    print('Mouse and Ctrl+C in 5 seconds. Hold F12 or move mouse to stop.',flush=True)
    time.sleep(5)
    game=Game()
    try:
        with clipboard():
            game.enter()
            data=scan(game)
            items,targets,steps=prepare(data,game.original)
            if mode=='sort' and steps:
                (OUT/'progress.txt').write_text('',encoding='utf-8')
                execute(game,items,steps)
                print('Verifying contents of all four tabs...')
                after=scan(game,'after.json')
                check(after==expected(items,targets),'Final item text differs. Review before rerunning.')
                print('Verified all items in their target slots.')
    finally:
        game.finish()

if __name__=='__main__':
    try:
        main()
    except (ValueError,RuntimeError,OSError) as exc:
        raise SystemExit('Stopped: '+str(exc))
