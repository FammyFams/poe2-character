"""Brings the Path of Exile 2 window to the front, opens the character sheet (C), screenshots the main monitor,
then closes it again (C). Stops without pressing anything if the game isn't the window in front.

    python charsheet.py [key] [name]      (default key C, picture screenshots\charsheet.png)
"""
import ctypes, os, sys, time
from ctypes import wintypes
from PIL import ImageGrab

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "screenshots")
user32 = ctypes.windll.user32
user32.SetProcessDPIAware()

SCAN = {"C": 0x2E, "P": 0x19}
KEYEVENTF_SCANCODE, KEYEVENTF_KEYUP = 0x0008, 0x0002


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]


class INPUT(ctypes.Structure):
    class _U(ctypes.Union):
        _fields_ = [("ki", KEYBDINPUT), ("pad", ctypes.c_byte * 32)]
    _anonymous_ = ("u",)
    _fields_ = [("type", wintypes.DWORD), ("u", _U)]


def key(scan):
    for flags in (KEYEVENTF_SCANCODE, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP):
        inp = INPUT(type=1)
        inp.ki = KEYBDINPUT(0, scan, flags, 0, None)
        user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
        time.sleep(0.05)


def title(h):
    buf = ctypes.create_unicode_buffer(256)
    user32.GetWindowTextW(h, buf, 256)
    return buf.value


def main():
    k = (sys.argv[1] if len(sys.argv) > 1 else "C").upper()
    name = sys.argv[2] if len(sys.argv) > 2 else "charsheet"
    game = user32.FindWindowW(None, "Path of Exile 2")
    if not game:
        sys.exit("game window not found")
    if user32.GetForegroundWindow() != game:
        user32.keybd_event(0x12, 0, 0, 0)            # a tap of Alt lets Windows hand focus to another window
        user32.keybd_event(0x12, 0, KEYEVENTF_KEYUP, 0)
        user32.ShowWindow(game, 9)
        user32.SetForegroundWindow(game)
        time.sleep(0.6)
    front = user32.GetForegroundWindow()
    if front != game:
        sys.exit(f"stopped: the window in front is '{title(front)}', not the game; nothing was pressed")
    key(SCAN[k])
    time.sleep(1.2)
    path = os.path.join(OUT, name + ".png")
    ImageGrab.grab(all_screens=True).crop((1920, 0, 3840, 1080)).save(path)
    if user32.GetForegroundWindow() == game:
        key(SCAN[k])                                  # close it again
    print(path)


if __name__ == "__main__":
    main()
