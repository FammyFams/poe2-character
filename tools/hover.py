"""Hovers the mouse over each equipped item / skill (never clicks or types) and screenshots the tooltip.

Positions are for the inventory panel open on the main monitor (1920 x 1080 at x 0..1919).
Screenshots go to screenshots\hover-<slot>.png (the main monitor only). The mouse goes back where it was.

    python hover.py [slot ...]      (default: every slot below)
"""
import ctypes, os, sys, time
from PIL import ImageGrab

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "screenshots")
os.makedirs(OUT, exist_ok=True)

SLOTS = {   # screen coordinates on the main monitor
    "bow": (1380, 225), "quiver": (1793, 225), "helmet": (1587, 160), "body": (1587, 305),
    "amulet": (1690, 240), "ring_left": (1483, 305), "ring_right": (1690, 305),
    "gloves": (1457, 395), "boots": (1715, 395), "belt": (1587, 425), "charm": (1535, 513),
    "skill_lmb": (1557, 975), "skill_rmb": (1658, 975), "skill_q": (1453, 1042),
    "skill_e": (1505, 1042), "skill_r": (1557, 1042),
}


class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


def main():
    user32 = ctypes.windll.user32
    user32.SetProcessDPIAware()
    old = POINT()
    user32.GetCursorPos(ctypes.byref(old))
    try:
        for name in (sys.argv[1:] or SLOTS):
            x, y = SLOTS[name]
            user32.SetCursorPos(x + 3, y + 3)       # a small nudge so the game sees the mouse move in
            time.sleep(0.15)
            user32.SetCursorPos(x, y)
            time.sleep(1.4)
            img = ImageGrab.grab(all_screens=True).crop((1920, 0, 3840, 1080))   # the main monitor sits 1920 px into the full picture
            path = os.path.join(OUT, f"hover-{name}.png")
            img.save(path)
            print(path)
    finally:
        user32.SetCursorPos(old.x, old.y)


if __name__ == "__main__":
    main()
