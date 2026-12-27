#!/usr/bin/env python3
"""Makes the 1-bit display icons (PNG, white icon on black = "on" pixels for ESPHome's BINARY images) from Material Design Icons
(Pictogrammers, see LICENSE-MDI.txt). Run from esphome/icons/: python3 make_icons.py [size]. Needs pillow; downloads the MDI font once.
The PNGs are committed, so building the firmware needs neither this script nor network access."""
import os, sys, urllib.request
from PIL import Image, ImageDraw, ImageFont

SIZE = int(sys.argv[1]) if len(sys.argv) > 1 else 32          # size of the big icons (trend, presence); the small ones are SMALL
SMALL = 24
LINK = 32                                                       # connection status icons, right middle of the display
TTF_URL = "https://github.com/Templarian/MaterialDesign-Webfont/raw/master/fonts/materialdesignicons-webfont.ttf"
ICONS = {   # file name: (mdi name, code point, size)
    "trend-up": ("arrow-top-right-bold-box-outline", 0xF196B, SIZE),
    "trend-steady": ("arrow-right-bold-box-outline", 0xF0736, SIZE),
    "trend-down": ("arrow-bottom-right-bold-box-outline", 0xF1967, SIZE),
    "presence-yes": ("motion-sensor", 0xF0D91, SIZE),
    "presence-no": ("account-off-outline", 0xF0BE7, SIZE),
    "temperature": ("thermometer", 0xF050F, SMALL),     # in front of the temperature value
    "humidity": ("water", 0xF058C, SMALL),              # in front of the humidity value
    "trend-up-small": ("arrow-top-right-bold-box-outline", 0xF196B, SMALL),      # temp/humidity trend, same 24 px height as the icons
    "trend-steady-small": ("arrow-right-bold-box-outline", 0xF0736, SMALL),
    "trend-down-small": ("arrow-bottom-right-bold-box-outline", 0xF1967, SMALL),
    "link-nowifi": ("wifi-off", 0xF05AA, LINK),         # top right: no Wi-Fi
    "link-noha": ("home-assistant + slash", 0xF07D0, LINK),   # top right: Wi-Fi ok, Home Assistant not reachable (slash added below)
    "dark-sleep": ("weather-night", 0xF0594, LINK),     # top right: display paused because it is too dark (moon)
}
here = os.path.dirname(os.path.abspath(__file__))
ttf = "/tmp/mdi-webfont.ttf"
if not os.path.exists(ttf):
    urllib.request.urlretrieve(TTF_URL, ttf)
for name, (mdi, cp, size) in ICONS.items():
    font = ImageFont.truetype(ttf, size)
    im = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(im)
    d.text((size / 2, size / 2), chr(cp), font=font, fill=255, anchor="mm")
    if name == "link-noha":                                  # cross out the Home Assistant logo: 4 px black gap + 2 px white slash
        gap, w = max(4, size // 5), max(2, size // 10)
        d.line((1, size - 2, size - 2, 1), fill=0, width=gap)
        d.line((1, size - 2, size - 2, 1), fill=255, width=w)
    im = im.point(lambda v: 255 if v >= 128 else 0)          # hard 1-bit edges
    im.convert("RGB").save(os.path.join(here, name + ".png"))
    print("wrote", name + ".png", "(mdi:%s, %d px)" % (mdi, size))
