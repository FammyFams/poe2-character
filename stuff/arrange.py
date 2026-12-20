"""Simulate all moves, then schedule independent moves to reduce tab switching."""
from items import area

def cells(items,i,p):
    it=items[i]
    return area(p,it['w'],it['h'])

def occupied_map(items,placements):
    result={}
    if set(placements)!=set(items):
        raise ValueError('Missing item IDs')
    for i,p in placements.items():
        for slot in cells(items,i,p):
            if slot in result:
                raise ValueError('Two items overlap')
            result[slot]=i
    return result

def replay(items,targets,steps):
    current={i:i for i in items}
    board=occupied_map(items,current)
    for i,s,d in steps:
        if current[i]!=s or any(x in board for x in cells(items,i,d)):
            raise ValueError('Unsafe move in plan')
        for x in cells(items,i,s):
            del board[x]
        for x in cells(items,i,d):
            board[x]=i
        current[i]=d
    if current!=targets or board!=occupied_map(items,targets):
        raise ValueError('Plan does not match targets')

def switches(steps,tab):
    n=0
    for _,s,d in steps:
        n+=(tab!=s//144)+(s//144!=d//144)
        tab=d//144
    return n

def schedule(items,targets,steps,tab):
    steps=list(steps)
    replay(items,targets,steps)
    # Only two moves touching the same cell can constrain one another.
    last={}
    waiting={}
    for j,(i,s,d) in enumerate(steps):
        touched=cells(items,i,s)|cells(items,i,d)
        waiting[j]={last[x] for x in touched if x in last}
        last.update(dict.fromkeys(touched,j))
    start=tab
    result=[]
    while waiting:
        ready=[j for j,deps in waiting.items() if not deps]
        starts={steps[j][1]//144 for j in ready}
        def cost(j):
            _,s,d=steps[j]
            a,b=s//144,d//144
            return (a!=tab,a!=b,b not in starts,j)
        j=min(ready,key=cost)
        result.append(steps[j])
        tab=steps[j][2]//144
        del waiting[j]
        for deps in waiting.values():
            deps.discard(j)
    replay(items,targets,result)
    return min((steps,result),key=lambda x:switches(x,start))
