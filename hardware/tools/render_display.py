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


def icon(im, name, x, y, ink=0):
    src = Image.open(os.path.join(ROOT, "esphome", "icons", name + ".png")).convert("L")
    im.paste(ink, (x, y), src.point(lambda v: 255 if v > 127 else 0))     # white PNG pixels = "on" = ink (black, or paper when inverted)


def draw(co2=712, trend=0, room="Living room", temp=21.4, hum=48, present=True, link=0, clock="Mon 10-11",
         co2_alert=1000, temp_min=18, temp_max=26, hum_min=30, hum_max=70, temp_alert_on=False, hum_alert_on=True,
         temp_trend=0, hum_trend=0, dark=False):
    """Same layout as the display lambda in esphome/packages/display_lambda.yaml, including the inverted alert cells."""
    big = load("pixelfont_3d_condensed_21x11_bold_x3")
    val = load("pixelfont_3d_extended_latin_21x11_bold")     # font_val: temperature and humidity values
    med = load("pixelfont_3d_extended_latin_13x7_semibold")
    small = load("pixelfont_3d_extended_latin_9x5_thin")
    im = Image.new("1", (250, 122), 1)
    d = ImageDraw.Draw(im)

    def text(x, y, s, f, fill=0):          # (x, y) = top-left of the font's line box, like ESPHome
        d.text((x, y), s, font=f, fill=fill)

    co2_al = co2 > co2_alert
    t_al = temp_alert_on and (temp < temp_min or temp > temp_max)      # the temperature cell does not invert by default
    h_al = hum_alert_on and (hum < hum_min or hum > hum_max)
    text(6, 1, room, small)
    if dark:                                 # screen asleep because it is dark: moon in the top slot of the right column
        icon(im, "dark-sleep", 216, 14)
    elif link:                               # 1 = no Wi-Fi, 2 = Wi-Fi but no Home Assistant (right column, above the presence icon)
        icon(im, "link-nowifi" if link == 1 else "link-noha", 216, 14)
    if clock:                                # date + time, right-aligned, same height as the room name
        right = 249
        text(right - int(d.textlength(clock, font=small)), 1, clock, small)
    nd = len("%.0f" % co2)
    px = 6 + 42 * nd + 4
    fg = 1 if co2_al else 0                  # PIL 1-bit: 0 = black ink, 1 = paper
    if co2_al:
        d.rectangle((0, 14, px + 35, 88), fill=0)
    text(6, 15, "%.0f" % co2, big, fg)
    text(px, 75, "ppm", small, fg)
    icon(im, "trend-up" if trend > 0 else ("trend-down" if trend < 0 else "trend-steady"), px, 37, 1 if co2_al else 0)
    def trend_icon(kind):
        return "trend-up-small" if kind > 0 else ("trend-down-small" if kind < 0 else "trend-steady-small")
    if t_al:
        d.rectangle((8, 90, 131, 121), fill=0)         # temperature cell x 8..131, y 90..121
    icon(im, "temperature", 12, 94, 1 if t_al else 0)
    icon(im, trend_icon(temp_trend), 38, 94, 1 if t_al else 0)     # 24 px, clear of the text at x 64
    text(64, 94, "%.1f\u00b0" % temp, val, 1 if t_al else 0)
    if h_al:
        d.rectangle((132, 90, 241, 121), fill=0)       # humidity cell x 132..241, y 90..121
    icon(im, "humidity", 132, 94, 1 if h_al else 0)
    icon(im, trend_icon(hum_trend), 158, 94, 1 if h_al else 0)     # 24 px, clear of the text at x 184
    text(184, 94, "%.0f%%" % hum, val, 1 if h_al else 0)
    icon(im, "presence-yes" if present else "presence-no", 216, 50)
    return im


def legend():
    """Every symbol the display can show, with a caption (docs/images/display-icons.png)."""
    small = load("pixelfont_3d_extended_latin_9x5_thin")
    cells = [("Rising", "trend-up"), ("Steady", "trend-steady"), ("Falling", "trend-down"), ("Present", "presence-yes"),
             ("Empty", "presence-no"), ("Temp", "temperature"), ("Humidity", "humidity"), ("No Wi-Fi", "link-nowifi"),
             ("No HA", "link-noha"), ("Dark (paused)", "dark-sleep")]
    cw, ch, cols = 83, 56, 3
    rows = (len(cells) + cols - 1) // cols
    im = Image.new("1", (cw * cols, ch * rows + 4), 1)
    d = ImageDraw.Draw(im)
    for i, (cap, name) in enumerate(cells):
        x0, y0 = (i % cols) * cw, (i // cols) * ch + 2
        src = Image.open(os.path.join(ROOT, "esphome", "icons", name + ".png")).convert("L")
        ix, iy = x0 + (cw - src.width) // 2, y0 + (32 - src.height) // 2 + 2
        im.paste(0, (ix, iy), src.point(lambda v: 255 if v > 127 else 0))
        w = int(d.textlength(cap, font=small))
        d.text((x0 + (cw - w) // 2, y0 + 38), cap, font=small, fill=0)
    return im


if __name__ == "__main__":
    im = draw()
    for name, k in (("display-example.png", 4), ("display-layout-preview.png", 3)):
        im.convert("L").resize((250 * k, 122 * k), Image.NEAREST).save(os.path.join(OUT, name))
        print("wrote", name)
    draw(co2=1340, trend=1, temp=27.8, hum=24, present=False, temp_trend=-1, hum_trend=1).convert("L").resize((1000, 488), Image.NEAREST).save(os.path.join(OUT, "display-alert-example.png"))
    print("wrote display-alert-example.png")
    lg = legend()
    lg.convert("L").resize((lg.width * 4, lg.height * 4), Image.NEAREST).save(os.path.join(OUT, "display-icons.png"))
    print("wrote display-icons.png")
    draw(link=1).convert("L").resize((1000, 488), Image.NEAREST).save(os.path.join(OUT, "display-nowifi-example.png"))
    draw(link=2).convert("L").resize((1000, 488), Image.NEAREST).save(os.path.join(OUT, "display-noha-example.png"))
    print("wrote display-nowifi-example.png, display-noha-example.png")
    draw(dark=True).convert("L").resize((1000, 488), Image.NEAREST).save(os.path.join(OUT, "display-dark-example.png"))
    print("wrote display-dark-example.png")
