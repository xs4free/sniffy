#!/usr/bin/env python3
"""Draws the e-paper layout of esphome/packages/display.yaml with the real pixel fonts (BDF) and writes
docs/images/display-example.png (4x) and display-layout-preview.png (3x). Keep it in sync with the display lambda.
Usage: python3 hardware/tools/render_display.py   (needs pillow)"""
import os, tempfile
from PIL import Image, ImageDraw, ImageFont, BdfFontFile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
FONTS = os.path.join(ROOT, "esphome", "fonts")
OUT = os.path.join(ROOT, "docs", "images")


def load(name):
    tmp = os.path.join(tempfile.mkdtemp(), name)
    with open(os.path.join(FONTS, name + ".bdf"), "rb") as fp:
        BdfFontFile.BdfFontFile(fp).save(tmp)
    return ImageFont.load(tmp + ".pil")


def draw(co2=712, trend=0, room="Living room", temp=21.4, hum=48, present=True, alert=False, connected=True):
    big = load("pixelfont_3d_condensed_21x11_bold_x3")
    med = load("pixelfont_3d_extended_latin_13x7_semibold")
    small = load("pixelfont_3d_extended_latin_9x5_thin")
    im = Image.new("1", (250, 122), 1)
    d = ImageDraw.Draw(im)

    def text(x, y, s, f):          # (x, y) = top-left of the font's line box, like ESPHome
        d.text((x, y), s, font=f, fill=0)

    text(6, 1, room, small)
    if not connected:
        d.ellipse((228, 5, 244, 21), outline=0)
        d.line((230, 19, 242, 7), fill=0)
    text(6, 14, "%.0f" % co2, big)
    nd = len("%.0f" % co2)
    px = 6 + 42 * nd + 4
    text(px, 74, "ppm", small)
    ax, ay = px + 12, 46
    if trend > 0:
        d.polygon([(ax, ay - 12), (ax - 9, ay), (ax + 9, ay)], fill=0); d.rectangle((ax - 3, ay, ax + 3, ay + 10), fill=0)
    elif trend < 0:
        d.polygon([(ax, ay + 12), (ax - 9, ay), (ax + 9, ay)], fill=0); d.rectangle((ax - 3, ay - 11, ax + 3, ay - 1), fill=0)
    else:
        d.polygon([(ax + 11, ay), (ax - 1, ay - 9), (ax - 1, ay + 9)], fill=0); d.rectangle((ax - 11, ay - 3, ax - 1, ay + 3), fill=0)
    if alert:
        text(px - 4, 1, "AIR ME!", med)
    text(6, 102, "%.1f\u00b0" % temp, med)
    text(78, 102, "%.0f%%" % hum, med)
    if present:
        d.ellipse((135, 103, 149, 117), fill=0)
    else:
        d.ellipse((135, 103, 149, 117), outline=0)
    text(154, 102, "Present" if present else "Empty", med)
    return im


if __name__ == "__main__":
    im = draw()
    for name, k in (("display-example.png", 4), ("display-layout-preview.png", 3)):
        im.convert("L").resize((250 * k, 122 * k), Image.NEAREST).save(os.path.join(OUT, name))
        print("wrote", name)
    draw(co2=1840, trend=1, alert=True, present=False).convert("L").resize((750, 366), Image.NEAREST).save("/tmp/q/disp_alert_1.png")
