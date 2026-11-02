#!/usr/bin/env python3
"""Makes the 1-bit display icons (PNG, white icon on black = "on" pixels for ESPHome's BINARY images) from Material Design Icons
(Pictogrammers, see LICENSE-MDI.txt). Run from esphome/icons/: python3 make_icons.py [size]. Needs pillow; downloads the MDI font once.
The PNGs are committed, so building the firmware needs neither this script nor network access."""
import os, sys, urllib.request
from PIL import Image, ImageDraw, ImageFont

SIZE = int(sys.argv[1]) if len(sys.argv) > 1 else 32
TTF_URL = "https://github.com/Templarian/MaterialDesign-Webfont/raw/master/fonts/materialdesignicons-webfont.ttf"
ICONS = {   # file name: (mdi name, code point)
    "trend-up": ("arrow-top-right-bold-box-outline", 0xF196B),
    "trend-steady": ("arrow-right-bold-box-outline", 0xF0736),
    "trend-down": ("arrow-bottom-right-bold-box-outline", 0xF1967),
    "presence-yes": ("motion-sensor", 0xF0D91),
    "presence-no": ("account-off-outline", 0xF0BE7),
}
here = os.path.dirname(os.path.abspath(__file__))
ttf = "/tmp/mdi-webfont.ttf"
if not os.path.exists(ttf):
    urllib.request.urlretrieve(TTF_URL, ttf)
font = ImageFont.truetype(ttf, SIZE)
for name, (mdi, cp) in ICONS.items():
    im = Image.new("L", (SIZE, SIZE), 0)
    d = ImageDraw.Draw(im)
    d.text((SIZE / 2, SIZE / 2), chr(cp), font=font, fill=255, anchor="mm")
    im = im.point(lambda v: 255 if v >= 128 else 0)          # hard 1-bit edges
    im.convert("RGB").save(os.path.join(here, name + ".png"))
    print("wrote", name + ".png", "(mdi:%s)" % mdi)
