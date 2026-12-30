"""Windows input and pixel checks for the 1920x1080 English PoE2 Stuff folder."""
import ctypes as c
from ctypes import wintypes as w
import struct
import time

u, g, k = c.windll.user32, c.windll.gdi32, c.windll.kernel32
u.SetProcessDPIAware()
ptr = c.c_void_p
for fn in (u.FindWindowW, u.GetForegroundWindow, u.GetDC, g.CreateCompatibleDC,
           g.CreateDIBSection, g.SelectObject, u.GetClipboardData, k.GlobalLock,
           k.GlobalAlloc, u.SetClipboardData):
    fn.restype = ptr
g.CreateDIBSection.argtypes = [ptr, ptr, w.UINT, ptr, ptr, w.DWORD]
g.SelectObject.argtypes = [ptr, ptr]
g.BitBlt.argtypes = [ptr, c.c_int, c.c_int, c.c_int, c.c_int, ptr, c.c_int, c.c_int, w.DWORD]
g.DeleteObject.argtypes = g.DeleteDC.argtypes = [ptr]
g.CreateCompatibleDC.argtypes = [ptr]
u.ReleaseDC.argtypes = [ptr, ptr]
k.GlobalLock.argtypes = k.GlobalUnlock.argtypes = k.GlobalFree.argtypes = [ptr]
u.SetClipboardData.argtypes = [w.UINT, ptr]
W, H = 660, 800
PARK = (12, 42)
TABS = 6
# The numbered tabs are centred above the grid, 60 pixels apart.
FIRST = 332-30*(TABS-1)
STUFF = [8375186227200, 7537667605440, 837518624608, 837518673456, 4327384080432,
         4327656906864, 837995774432, 837927617504, 837927618432, 837927618304,
         837994726912, 837994726912, 838053906224, 838523667440]
DIGITS = [[96,112,64,64,64,64,64,64,64,64,64,0],
          [504,408,392,384,384,192,192,96,48,504,1016,0],
          [496,784,768,768,384,448,768,768,768,768,256,192],
          [384,384,448,416,416,400,400,408,2040,256,256,256],
          [992,240,48,48,240,896,768,768,768,768,256,192],
          [32,48,48,984,1848,1560,1560,1560,1584,560,480,0]]
stuff_x = 133

def check(ok, why):
    if not ok:
        raise RuntimeError(why)

def center(slot, width=1, height=1):
    row, col = divmod(slot % 144, 12)
    return round(17+(col+width/2)*52.5), round(162+(row+height/2)*52.5)

def screen():
    dc = u.GetDC(None)
    mem = g.CreateCompatibleDC(dc)
    info = c.create_string_buffer(struct.pack('<IiiHH6I',40,W,-H,1,32,0,0,0,0,0,0))
    bits = ptr()
    bmp = g.CreateDIBSection(dc, info, 0, c.byref(bits), None, 0)
    old = g.SelectObject(mem,bmp)
    try:
        check(bits and g.BitBlt(mem,0,0,W,H,dc,0,0,0xCC0020), 'Cannot capture stash')
        g.GdiFlush()
        return c.string_at(bits,W*H*4)
    finally:
        g.SelectObject(mem,old)
        g.DeleteObject(bmp)
        g.DeleteDC(mem)
        u.ReleaseDC(None,dc)

def red(frame,x,y):
    return frame[4*(W*y+x)+2]

def glyph(frame,x,y,width,height):
    return [sum(1<<j for j in range(width) if red(frame,x+j,i)>145)
            for i in range(y,y+height)]

def mismatch(a,b):
    return sum(bin(x^y).count('1') for x,y in zip(a,b))

def stuff_open(frame):
    # The folder label shifts when other stash tabs are added or removed.
    global stuff_x
    for x in [stuff_x]+list(range(60,300)):
        if mismatch(glyph(frame,x,102,46,14),STUFF)<35:
            stuff_x = x
            return True
    return False

def header(frame):
    check(stuff_open(frame), 'Open Stuff at default UI scale')
    tabs = [i for i in range(TABS) if red(frame,FIRST-14+60*i,157)>65]
    check(len(tabs)==1,'Cannot identify selected tab')
    for i,ref in enumerate(DIGITS):
        # Selected number can shift slightly when its tab rises.
        errors = [min(mismatch(glyph(frame,FIRST-6+60*i+d,140,14,12),target)
                      for d in (-1,0,1)) for target in DIGITS]
        check(errors[i]<=13 and errors[i]==min(errors), 'Expected Stuff tabs 1 to %d, left to right' % TABS)
    return tabs[0]

def occupied(frame,slot):
    x,y = center(slot)
    score = sum(max(frame[p:p+3])>23 for p in
                (4*(W*j+i) for j in range(y-20,y+21,5) for i in range(x-20,x+21,5)))
    check(score==0 or score>=12, 'Ambiguous cell %s' % (slot%144+1))
    return score>0

def cursor():
    p=w.POINT()
    check(u.GetCursorPos(c.byref(p)), 'Mouse unavailable')
    return p.x,p.y

def held(vk):
    return u.GetAsyncKeyState(vk)&0x8000

class Game:
    def __init__(self):
        self.h=u.FindWindowW(None,'Path of Exile 2')
        check(self.h, 'Path of Exile 2 is not open')
        self.last=None
        self.carry=False
        self.start=cursor()

    def guard(self):
        check(not any(held(v) for v in (0x1b,0x7b,1,2,16,17,18,91,92)), 'Stop key or mouse button pressed')
        check(u.GetForegroundWindow()==self.h,'Game lost focus')
        r,p=w.RECT(),w.POINT()
        u.GetClientRect(self.h,c.byref(r))
        u.ClientToScreen(self.h,c.byref(p))
        check((p.x,p.y,r.right,r.bottom)==(0,0,1920,1080),'Need 1920x1080 on main display')
        check(self.last is None or cursor()==self.last, 'Mouse moved by user')

    def move(self,xy,delay=.085):
        self.guard()
        check(u.SetCursorPos(*xy),'Mouse move failed')
        self.last=xy
        time.sleep(delay)
        self.guard()

    def click(self,xy):
        self.move(xy,.055 if xy!=self.last else .012)
        u.mouse_event(2,0,0,0,0)
        try:
            time.sleep(.029)
        finally:
            u.mouse_event(4,0,0,0,0)
        time.sleep(.058)
        self.guard()

    def panel(self,tab=None):
        self.move(PARK,.070)
        f=screen()
        selected=header(f)
        if tab is not None and selected!=tab:
            self.click((FIRST+tab*60,146))
            self.move(PARK,.121)
            f=screen()
            check(header(f)==tab, 'Tab switch failed')
        return f

    def enter(self):
        if u.GetForegroundWindow()!=self.h:
            u.SetForegroundWindow(self.h)
            time.sleep(.35)
        self.guard()
        self.original=header(self.panel())

    def finish(self):
        if self.carry:
            print('STOP. An item may be on your cursor. Put it in a free stash space before rerunning.')
        elif self.last is not None and cursor()==self.last and u.GetForegroundWindow()==self.h:
            u.SetCursorPos(*self.start)


    def read(self,pos):
        self.move(center(pos),.068)
        for attempt in range(2):
            self.guard()
            seq=u.GetClipboardSequenceNumber()
            u.keybd_event(0x11,0x1d,0,0)
            try:
                time.sleep(.016)
                if u.GetForegroundWindow()==self.h:
                    u.keybd_event(0x43,0x2e,0,0)
                    time.sleep(.022)
                    u.keybd_event(0x43,0x2e,2,0)
            finally:
                u.keybd_event(0x11,0x1d,2,0)
            for _ in range(12):
                time.sleep(.014)
                self.guard()
                if seq!=u.GetClipboardSequenceNumber() and u.OpenClipboard(None):
                    try:
                        handle=u.GetClipboardData(13)
                        p=k.GlobalLock(handle) if handle else None
                        if p:
                            try:
                                s=c.wstring_at(p).strip().replace('\r','')
                                if s.startswith('Item Class: ') and '\nRarity: ' in s:
                                    return s
                            finally:
                                k.GlobalUnlock(handle)
                    finally:
                        u.CloseClipboard()
        raise RuntimeError('Could not copy item at tab %d cell %d' % (pos//144+1,pos%144+1))

# Preserve common clipboard formats (Unicode text, file lists, bitmap data and HTML).
from contextlib import contextmanager
k.GlobalSize.argtypes=[ptr]
k.GlobalSize.restype=c.c_size_t
k.GlobalAlloc.argtypes=[w.UINT,c.c_size_t]

def open_clip():
    for _ in range(25):
        if u.OpenClipboard(u.GetDesktopWindow()):
            return
        time.sleep(.02)
    raise RuntimeError('Clipboard is in use')

@contextmanager
def clipboard():
    saved={}
    open_clip()
    try:
        formats=(13,15,8,17,u.RegisterClipboardFormatW("HTML Format"),
                 u.RegisterClipboardFormatW("Rich Text Format"),u.RegisterClipboardFormatW("PNG"))
        for fmt in formats:
            if not u.IsClipboardFormatAvailable(fmt):
                continue
            h=u.GetClipboardData(fmt)
            p=k.GlobalLock(h) if h else None
            if p:
                try:
                    size=k.GlobalSize(h)
                    check(0<size<=128*1024*1024,'Large clipboard. Copy a little plain text first.')
                    saved[fmt]=c.string_at(p,size)
                finally:
                    k.GlobalUnlock(h)
        check(saved or not u.CountClipboardFormats(),'Unsupported clipboard. Copy plain text first.')
    finally:
        u.CloseClipboard()
    seq=u.GetClipboardSequenceNumber()
    try:
        yield
    finally:
        if seq!=u.GetClipboardSequenceNumber():
            open_clip()
            try:
                u.EmptyClipboard()
                for fmt,data in saved.items():
                    h=k.GlobalAlloc(2,len(data))
                    p=k.GlobalLock(h)
                    check(p,'Cannot restore clipboard')
                    c.memmove(p,data,len(data))
                    k.GlobalUnlock(h)
                    if not u.SetClipboardData(fmt,h):
                        k.GlobalFree(h)
                        print('Could not restore clipboard format',fmt)
            finally:
                u.CloseClipboard()
