#!/usr/bin/env python3
"""Draw how deep every part sits in the v2 housing (docs/images/housing2-heights.png).

    python3 hardware/tools/render_heights_v2.py        # needs pillow; data from hardware/freecad/heights_v2.json

One row per part: the horizontal axis is the depth (0 = outside of the front wall, 30 = outside of the back cover).
Dark bar = the module's PCB + the parts on its wall side, grey bar = socket + header stack, blue = through-hole caps on the carrier.
The left end of every dark bar is the part that comes closest to the front wall, so the rows can be compared directly with the e-paper.
"""
import json
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = json.load(open(os.path.join(HERE, "..", "freecad", "heights_v2.json")))
OUT = os.path.join(HERE, "..", "..", "docs", "images", "housing2-heights.png")

S = 26                          # px per mm (depth)
ROW = 34                        # px per row
ML, MR, MT, MB = 132, 210, 74, 96
D = DATA["D"]
rows_n = len(DATA["modules"]) + 2
W = int(ML + D * S + MR)
Hp = int(MT + rows_n * ROW + MB)
img = Image.new("RGB", (W, Hp), (255, 255, 255))
d = ImageDraw.Draw(img)
FONT = "/System/Library/Fonts/Supplemental/Arial.ttf"
try:
    f = ImageFont.truetype(FONT, 12)
    fb = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 13)
    fs = ImageFont.truetype(FONT, 10)
except OSError:
    f = fb = fs = ImageFont.load_default()


def X(y):
    return ML + y * S


t_front, stack_d, carrier_t, Ds = DATA["t_front"], DATA["stack_d"], DATA["carrier_t"], DATA["Ds"]
pcb_f = t_front + stack_d
pcb_b = pcb_f + carrier_t

d.text((ML - 112, 8), "Where every part sits (depth, mm)", font=fb, fill=(20, 20, 20))
d.text((ML - 112, 26), "0 = outside of the front wall; the carrier PCB is the green band. Left end of a bar = closest to the wall.", font=fs, fill=(70, 70, 70))

# depth axis + bands
axis_y = MT - 12
d.rectangle([X(0), MT, X(t_front), MT + rows_n * ROW], fill=(232, 232, 236))
d.rectangle([X(pcb_f), MT, X(pcb_b), MT + rows_n * ROW], fill=(45, 130, 75))
d.rectangle([X(Ds), MT, X(D), MT + rows_n * ROW], fill=(240, 240, 242))
d.text((X(0.1), axis_y - 26), "wall", font=fs, fill=(90, 90, 90))
d.text((X(pcb_f) - 10, axis_y - 26), "PCB", font=fs, fill=(30, 90, 55))
d.text((X(Ds) + 2, axis_y - 26), "cover", font=fs, fill=(90, 90, 90))
for y in range(0, int(D) + 1, 5):
    d.line([X(y), MT - 4, X(y), MT + rows_n * ROW], fill=(228, 228, 228))
    d.text((X(y) - 4, MT + rows_n * ROW + 4), str(y), font=fs, fill=(90, 90, 90))
d.text((ML, MT + rows_n * ROW + 22), "depth from the outside of the front wall (mm)", font=fs, fill=(90, 90, 90))


def row(i):
    return MT + i * ROW + 4


def bar(i, y0, y1, fill, outline=(70, 70, 70)):
    d.rectangle([X(y0), row(i) + 8, X(y1), row(i) + ROW - 10], fill=fill, outline=outline)


items = []
for name, m in DATA["modules"].items():
    items.append((name.replace("WeAct 2.13 e-paper", "e-paper (WeAct 2.13\")").replace("ESP32-C3 SuperMini", "ESP32-C3 SuperMini"),
                  m["y_back"], m["y_front"], (90, 90, 115) if "paper" not in name else (225, 225, 215), m["z0"], m["z1"]))
items.append(("C1 / C2 (470/220 uF)", pcb_f, pcb_f - 11.5, (70, 110, 200), 62.0, 70.0))
items.append(("C3, C5, C6 (100 nF)", pcb_f, pcb_f - 6.5, (120, 160, 220), 17.0, 18.0))

for i, (name, yfar, ynear, col, z0, z1) in enumerate(items):
    d.text((6, row(i) + 8), name, font=f, fill=(30, 30, 30))
    if ynear < pcb_f:                                   # socket + header stack first (from the PCB to the module)
        bar(i, ynear, pcb_f, (72, 72, 78), (72, 72, 78))
    bar(i, ynear, yfar, col)
    gap = ynear - t_front
    d.text((X(pcb_b) + 8, row(i) + 9), "%.1f mm from the wall" % gap, font=fs,
           fill=(180, 40, 40) if gap < 0.5 else (60, 60, 60))
    d.text((X(pcb_f) + 6, row(i) + ROW - 4), "", font=fs, fill=(60, 60, 60))

# legend + key numbers
lx, ly = ML, MT + rows_n * ROW + 40
for i, (lab, col) in enumerate([("module (parts on the wall side)", (90, 90, 115)), ("socket + header stack %.1f mm" % (DATA["socket_h"] + DATA["hdr_body"]), (72, 72, 78)),
                                ("through-hole cap on the PCB", (70, 110, 200))]):
    d.rectangle([lx + i * 190, ly, lx + i * 190 + 12, ly + 12], fill=col, outline=(70, 70, 70))
    d.text((lx + i * 190 + 17, ly), lab, font=fs, fill=(60, 60, 60))
d.text((lx, ly + 20), "socket %.1f mm + header %.1f mm = the module PCB sits %.1f mm in front of the carrier; carrier %.1f mm behind the wall; cover inner face at %.1f mm."
       % (DATA["socket_h"], DATA["hdr_body"], DATA["socket_h"] + DATA["hdr_body"], stack_d, Ds), font=fs, fill=(60, 60, 60))
d.text((lx, ly + 36), "The e-paper's glass is the tallest thing: 1.0 mm from the wall. A 17 mm tall 470 uF cap does NOT fit: only %.1f mm is available in front of the PCB."
       % stack_d, font=fs, fill=(180, 40, 40))

img.save(OUT)
print("wrote", OUT)
