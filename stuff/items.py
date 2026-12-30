"""Identify item footprints and assign stable sort groups from English Ctrl+C text."""
import re

SIZE = {
    'belts':(2,1), 'body armours':(2,3), 'gloves':(2,2), 'boots':(2,2),
    'helmets':(2,2), 'bows':(2,4), 'quivers':(2,3), 'wands':(1,3),
    'staves':(2,4), 'quarterstaves':(2,4), 'crossbows':(2,4),
    'life flasks':(1,2), 'mana flasks':(1,2), 'foci':(2,2),
}
SMALL = {'rings','amulets','charms','jewels','socketables','runes','soul cores',
         'idols','augments','waystones','map fragments','stackable currency',
         'currency','uncut skill gems','uncut spirit gems','uncut support gems',
         'skill gems','support gems','omens','essences','abyssal eyes','grafts','wombgifts','tablet','omen','augment','trial coins','inscribed ultimatum','expedition logbook','vault keys','pinnacle keys'}

# Items whose class is normally one cell but that take more.
BIG = {'origin cradle':(2,2), 'head of the king':(2,1)}

def describe(text):
    head=text.split('--------')[0].strip().splitlines()
    if len(head)<3 or not head[0].startswith('Item Class: ') or not head[1].startswith('Rarity: '):
        raise ValueError('Unrecognized item text')
    cls=head[0][12:].strip().lower()
    name=head[-1].strip()
    rarity=head[1][8:].strip()
    return cls,name,rarity

def group(cls,name,w,h):
    n=name.lower()
    if cls in ('rings','amulets','trinkets'):
        return 1,'Jewellery'
    if cls in ('wombgifts','trial coins','inscribed ultimatum'):
        return 5,cls.title()
    if cls in ('pinnacle keys','map fragments'):
        return 3,cls.title()
    if cls=='charms':
        return 3,'Charms'
    if w*h>1 or cls=='belts':
        return 1,'Equipment'
    if 'jewel' in cls:
        return 4,'Jewels'
    if 'rune' in cls or re.search(r'\brune\b',n):
        return 3,'Runes'
    if 'soul core' in n or 'soul core' in cls:
        return 3,'Soul cores'
    if 'idol' in n or cls in ('socketables','augments','idols'):
        return 3,'Other augments'
    if cls=='tablet': return 4,'Tablets'
    if cls=='omen': return 2,'Omens'
    if 'splinter' in n: return 3,'Map Fragments'
    if any(t in n for t in ('crest of','saga','flux','alloy','verisium',' iron',' gold',' hide','thread')):
        return 2,'Crafting materials'
    if 'liquid ' in n:
        return 2,'Liquid emotions'
    if 'rib' in n.split() or 'jawbone' in n or 'collarbone' in n:
        return 2,'Bones'
    for token,label in [('essence','Essences'),('omen','Omens'),('catalyst','Catalysts'),
                        ('distilled','Distilled emotions'),('bone','Bones'),('fossil','Fossils')]:
        if token in n or token in cls:
            return 2,label
    if any(token in cls+' '+n for token in ('fragment','splinter','breach','tablet','waystone',
           'key','logbook','simulacrum','barya','inscribed','ultimatum','relic','gem','map','trial')):
        return 3,cls.title()
    if 'currency' in cls:
        return 2,'Other currency'
    return 3,cls.title()

def area(pos,w,h):
    row,col=divmod(pos%144,12)
    if not (0<=pos<864 and 1<=w<=4 and 1<=h<=4 and row+h<=12 and col+w<=12):
        raise ValueError('Invalid placement at %s' % pos)
    return {pos+dy*12+dx for dy in range(h) for dx in range(w)}

def identify(cells):
    """Every covered cell must have yielded the same text. Reject unknown adjacent duplicates."""
    seen=set()
    out={}
    for pos,text in sorted(cells.items()):
        if pos in seen:
            continue
        cls,name,rarity=describe(text)
        if name.lower() in BIG:
            w,h=BIG[name.lower()]
        elif cls in SMALL or 'Stack Size:' in text or 'gem' in cls:
            w,h=1,1
        elif cls in SIZE:
            w,h=SIZE[cls]
            # Some staves are one cell wide and some foci three tall.
            if cls in ('staves','quarterstaves') and cells.get(pos+1)!=text: w=1
            if cls=='foci' and cells.get(pos+24)==text: h=3
        else:
            # Variable-size shields, weapons and relics. Only accept one solid footprint.
            w=h=1
            while pos%12+w<12 and cells.get(pos+w)==text:
                w+=1
            while pos%144//12+h<12 and cells.get(pos+h*12)==text:
                h+=1
            if w*h>1 and not any(t in cls for t in ('shield','sceptre','sword','axe','mace',
                   'staff','stave','spear','buckler','relic','dagger','claw','flail','trap','talisman','focus','targe')):
                raise ValueError('Check adjacent identical items at %d: %s (%s)' % (pos,name,cls))
        tile=area(pos,w,h)
        if seen & tile or any(cells.get(i)!=text for i in tile):
            raise ValueError('Footprint mismatch at %d: %s (%s, %sx%s)' % (pos,name,cls,w,h))
        seen.update(tile)
        tab,family=group(cls,name,w,h)
        stack=re.search(r'Stack Size: ([\d,]+)',text)
        count=int(stack[1].replace(',','')) if stack else 1
        base=re.sub(r'^(lesser|greater|perfect|minor|major|grand|pristine|ancient) ','',name.lower())
        kind=''
        if cls in ('jewels','tablet','charms','rings','amulets'):
            stem=base.split(' of ')[0].split()
            kind=stem[-1] if cls=='jewels' else ' '.join(stem[-2:])
        level=re.search(r'(?:Area|Item) Level: (\d+)',text)
        grade=next((i for i,p in enumerate(('lesser ','','greater ','perfect ')) if p and name.lower().startswith(p)),1)
        key=(-h,-w,family,cls,kind,base,grade,name.lower(),rarity,-count,-int(level[1]) if level else 0,text)
        out[pos]=dict(text=text,name=name,cls=cls,w=w,h=h,tab=tab,family=family,key=key)
    return out
