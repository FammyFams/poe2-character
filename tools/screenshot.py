"""Saves a screenshot of every monitor into screenshots\ (only looks at the screen; never clicks or types).

    python screenshot.py [name]
"""
import datetime, os, sys
from PIL import ImageGrab

HERE = os.path.dirname(os.path.abspath(__file__))
out_dir = os.path.join(HERE, "..", "screenshots")
os.makedirs(out_dir, exist_ok=True)
name = sys.argv[1] if len(sys.argv) > 1 else datetime.datetime.now().strftime("screen-%Y%m%d-%H%M%S")
path = os.path.join(out_dir, name + ".png")
img = ImageGrab.grab(all_screens=True)
img.save(path)
print(path, img.size)
