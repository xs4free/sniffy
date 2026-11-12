#!/usr/bin/env python3
"""Generates docs/images/wiring.svg (the v1 dupont wiring diagram) and verifies it.

Rules the drawing follows (so a human can follow every line):
  * every wire starts and ends exactly at the END of a pin stub (the small circle at the tip of a pin),
  * wires are orthogonal (horizontal / vertical) and every wire has its own lane, no two wires share a stretch,
  * a vertical wire "jumps" over a horizontal one with a small gap (no dots: wires only meet at pins),
  * the splitters (home-made male-header blocks) are drawn as boxes with one input pin and N output pins,
  * every wire of the table in docs/wiring.md is drawn, the script checks the net list.

Usage: python3 hardware/tools/make_wiring_svg.py            (writes docs/images/wiring.svg, ~15 s; needs only the standard library)
       python3 hardware/tools/make_wiring_svg.py --search   (also tries all splitter orders, a few minutes)
"""
import itertools
import os
import random
import sys
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "docs", "images", "wiring.svg")
OUT_PINOUT = os.path.join(HERE, "..", "..", "docs", "images", "pinout.svg")

PITCH = 28                      # pin pitch of all modules and of the ESP32 box
W = 1640

# ------------------------------------------------------------------------------------------------ colours (one per net)
NET = {
    "3V3": ("#d50000", "3V3"),
    "5V": ("#ff6d00", "5V (USB)"),
    "GND": ("#111111", "GND"),
    "SDA": ("#0057d9", "I²C SDA (GPIO4)"),
    "SCL": ("#00a040", "I²C SCL (GPIO5)"),
    "TX": ("#00897b", "UART (GPIO20 / GPIO21)"),
    "RX": ("#00897b", None),
    "SPI": ("#8e24aa", "SPI to the display"),
}

# ------------------------------------------------------------------------------------------------ components
class Pin:
    def __init__(self, comp, label, y, net=None, side="L", note=None):
        self.comp, self.label, self.y, self.net, self.side, self.note = comp, label, y, net, side, note
        self.x = None                           # x of the END of the pin stub (set by the component)

    @property
    def name(self):
        return "%s.%s" % (self.comp.name, self.label)


class Comp:
    def __init__(self, name, title, sub, x0, x1, y0, y1, pin_side):
        self.name, self.title, self.sub = name, title, sub
        self.x0, self.x1, self.y0, self.y1, self.pin_side = x0, x1, y0, y1, pin_side
        self.pins = []

    def add(self, label, y, net=None, note=None):
        p = Pin(self, label, y, net, self.pin_side, note)
        p.x = self.x0 - 22 if self.pin_side == "L" else self.x1 + 22
        self.pins.append(p)
        return p

    def pin(self, label):
        return [p for p in self.pins if p.label == label][0]


def module(name, title, sub, top, labels, x0=1130, width=250):
    """module box with the pins on its left edge; labels = [(label, net, note)] in silkscreen order, top to bottom"""
    h = 58 + PITCH * len(labels)
    c = Comp(name, title, sub, x0, x0 + width, top, top + h, "L")
    for i, (lab, net, note) in enumerate(labels):
        c.add(lab, top + 58 + PITCH * i, net, note)
    return c


MOD_GAP = 34
display = module("Display", "WeAct 2.13″ e-paper", "SPI, 3.3 V", 104,
                 [("BUSY", "SPI", None), ("RES", "SPI", None), ("D/C", "SPI", None), ("CS", "SPI", None),
                  ("SCL", "SPI", "CLK"), ("SDA", "SPI", "MOSI"), ("GND", "GND", None), ("VCC", "3V3", None)])
scd40 = module("SCD40", "SCD40 (CO₂)", "I²C 0x62, 3.3 V", display.y1 + MOD_GAP,
               [("SDA", "SDA", None), ("SCL", "SCL", None), ("VCC", "3V3", None), ("GND", "GND", None)])
sht40 = module("SHT40", "SHT40 (T + RH)", "I²C 0x44, 3.3 V", scd40.y1 + MOD_GAP,
               [("SDA", "SDA", None), ("SCL", "SCL", None), ("GND", "GND", None), ("VIN", "3V3", None)])
bh1750 = module("BH1750", "BH1750 (light)", "I²C 0x23, 3.3 V", sht40.y1 + MOD_GAP,
                [("ADDR", None, "not connected"), ("SDA", "SDA", None), ("SCL", "SCL", None), ("GND", "GND", None),
                 ("VCC", "3V3", None)])
radar = module("Radar", "HLK-LD2410C (radar)", "UART 256000 baud, 5 V", bh1750.y1 + MOD_GAP + 30,
               [("TX", "TX", None), ("RX", "RX", None), ("OUT", None, "not connected"), ("GND", "GND", None),
                ("VCC", "5V", None)])
MODULES = [display, scd40, sht40, bh1750, radar]

# ESP32 box: the pins that go straight to a module sit at the same height as that module's pin
esp = Comp("ESP", "ESP32-C3 SuperMini", "USB-C 5 V in (charger)", 60, 300, 98, radar.y1 + 4, "R")
for lab, mp in (("GPIO0", "BUSY"), ("GPIO1", "RES"), ("GPIO3", "D/C"), ("GPIO10", "CS"), ("GPIO6", "SCL"), ("GPIO7", "SDA")):
    esp.add(lab, display.pin(mp).y, "SPI", {"GPIO0": "BUSY", "GPIO1": "RST", "GPIO3": "DC", "GPIO10": "CS",
                                           "GPIO6": "CLK", "GPIO7": "MOSI"}[lab])
yy = display.pin("VCC").y + PITCH               # the splitter-bound pins start below the SPI group
esp.add("3V3", yy, "3V3")
esp.add("GND", yy + PITCH, "GND")
esp.add("GPIO4", yy + 2 * PITCH, "SDA", "SDA")
esp.add("GPIO5", yy + 3 * PITCH, "SCL", "SCL")
esp.add("GPIO20", radar.pin("TX").y, "TX", "RX  ← radar TX")
esp.add("GPIO21", radar.pin("RX").y, "RX", "TX  → radar RX")
esp.add("5V", radar.pin("VCC").y, "5V", "VBUS")

SPLIT_X0, SPLIT_X1 = 600, 740                   # splitter box
SPLIT_PITCH = 20


class Splitter(Comp):
    def __init__(self, net, title, targets, y0):
        n = len(targets)
        h = 46 + SPLIT_PITCH * n + 8
        super().__init__("S_" + net, title, "1 in → %d out" % n, SPLIT_X0, SPLIT_X1, y0, y0 + h, "L")
        self.net, self.targets = net, targets
        mid = y0 + 46 + (SPLIT_PITCH * n) / 2
        self.inp = Pin(self, "in", round(mid), net, "L")
        self.inp.x = SPLIT_X0 - 22
        self.pins.append(self.inp)
        self.outs = []
        for i, t in enumerate(targets):
            p = Pin(self, "out%d" % (i + 1), y0 + 46 + SPLIT_PITCH * i + SPLIT_PITCH // 2, net, "R", t.comp.name)
            p.x = SPLIT_X1 + 22
            p.target = t
            self.outs.append(p)
            self.pins.append(p)


def build_splitters(order, y_start=None, gap=16):
    spec = {
        "3V3": ("3V3 splitter", [display.pin("VCC"), scd40.pin("VCC"), sht40.pin("VIN"), bh1750.pin("VCC")]),
        "GND": ("GND splitter", [display.pin("GND"), scd40.pin("GND"), sht40.pin("GND"), bh1750.pin("GND"), radar.pin("GND")]),
        "SDA": ("SDA splitter", [scd40.pin("SDA"), sht40.pin("SDA"), bh1750.pin("SDA")]),
        "SCL": ("SCL splitter", [scd40.pin("SCL"), sht40.pin("SCL"), bh1750.pin("SCL")]),
    }
    y, out = (y_start if y_start else esp.pin('GPIO5').y + 30), []
    for net in order:
        title, targets = spec[net]
        targets = sorted(targets, key=lambda p: p.y)          # outputs in the order of their targets (fewest crossings)
        s = Splitter(net, title, targets, y)
        out.append(s)
        y = s.y1 + gap
    return out


# ------------------------------------------------------------------------------------------------ wires and routing
class Wire:
    def __init__(self, net, a, b, label=None):
        self.net, self.a, self.b, self.label = net, a, b, label
        self.pts = None


def make_wires(splitters):
    sp = {s.net: s for s in splitters}
    wires = []
    for net, epin in (("3V3", "3V3"), ("GND", "GND"), ("SDA", "GPIO4"), ("SCL", "GPIO5")):
        wires.append(Wire(net, esp.pin(epin), sp[net].inp))
        for o in sp[net].outs:
            wires.append(Wire(net, o, o.target))
    for epin, mpin, net in (("GPIO0", "BUSY", "SPI"), ("GPIO1", "RES", "SPI"), ("GPIO3", "D/C", "SPI"), ("GPIO10", "CS", "SPI"),
                            ("GPIO6", "SCL", "SPI"), ("GPIO7", "SDA", "SPI")):
        wires.append(Wire(net, esp.pin(epin), display.pin(mpin)))
    wires.append(Wire("TX", esp.pin("GPIO20"), radar.pin("TX")))
    wires.append(Wire("RX", esp.pin("GPIO21"), radar.pin("RX")))
    wires.append(Wire("5V", esp.pin("5V"), radar.pin("VCC")))
    return wires


LEFT_LANES = [esp.pins[0].x + 28 + 14 * i for i in range(4)]            # ESP -> splitter inputs
RIGHT_LANES = [SPLIT_X1 + 22 + 30 + 14 * i for i in range(26)]          # splitter outputs -> modules
RIGHT_LANES = [x for x in RIGHT_LANES if x < display.pins[0].x - 20]


def segments(pts):
    return list(zip(pts[:-1], pts[1:]))


def crossing_cost(wires):
    """(overlaps, crossings): overlaps = stretches shared by two wires (forbidden), crossings = H x V crossings of different wires"""
    overlaps = crossings = 0
    segs = []
    for w in wires:
        for (p, q) in segments(w.pts):
            segs.append((w, p, q))
    for (w1, p1, q1), (w2, p2, q2) in itertools.combinations(segs, 2):
        if w1 is w2:
            continue
        h1, h2 = p1[1] == q1[1], p2[1] == q2[1]
        if h1 and h2:
            if p1[1] == p2[1] and min(max(p1[0], q1[0]), max(p2[0], q2[0])) > max(min(p1[0], q1[0]), min(p2[0], q2[0])) - 6:
                overlaps += 1
        elif not h1 and not h2:
            if p1[0] == p2[0] and min(max(p1[1], q1[1]), max(p2[1], q2[1])) > max(min(p1[1], q1[1]), min(p2[1], q2[1])) - 6:
                overlaps += 1
        else:
            (hp, hq), (vp, vq) = ((p1, q1), (p2, q2)) if h1 else ((p2, q2), (p1, q1))
            if min(hp[0], hq[0]) < vp[0] < max(hp[0], hq[0]) and min(vp[1], vq[1]) < hp[1] < max(vp[1], vq[1]):
                crossings += 1
            # a vertical running within 8 px of a pin stub end of another wire, or touching a horizontal's end, is also bad
            elif (min(hp[0], hq[0]) - 8 <= vp[0] <= max(hp[0], hq[0]) + 8 and min(vp[1], vq[1]) - 8 <= hp[1] <= max(vp[1], vq[1]) + 8):
                overlaps += 1
    return overlaps, crossings


def route(wires, rng, iters=4000):
    """give every H-V-H wire a lane; straight wires need none. Hill climbing on the lane order."""
    left = [w for w in wires if w.a.comp is esp and isinstance(w.b.comp, Splitter)]
    right = [w for w in wires if isinstance(w.a.comp, Splitter)]
    straight = [w for w in wires if w not in left and w not in right]
    for w in straight:
        assert w.a.y == w.b.y, "straight wire %s -> %s is not level" % (w.a.name, w.b.name)
        w.pts = [(w.a.x, w.a.y), (w.b.x, w.b.y)]

    def apply(ws, lanes, order):
        for w, i in zip(ws, order):
            x = lanes[i]
            w.pts = [(w.a.x, w.a.y), (x, w.a.y), (x, w.b.y), (w.b.x, w.b.y)]

    pools = [(left, LEFT_LANES), (right, RIGHT_LANES)]
    orders = []
    for ws, lanes in pools:
        order = list(range(len(ws)))
        rng.shuffle(order)
        orders.append(order)
        apply(ws, lanes, order)

    def cost():
        o, c = crossing_cost(wires)
        return o * 10000 + c

    best = cost()
    for _ in range(iters):
        k = rng.randrange(2)
        ws, lanes = pools[k]
        order = orders[k]
        i, j = rng.randrange(len(lanes)), rng.randrange(len(lanes))
        old = list(order)
        # lanes may stay empty: move a wire to a free lane or swap two wires
        if i in order and j in order:
            a, b = order.index(i), order.index(j)
            order[a], order[b] = order[b], order[a]
        elif i in order:
            order[order.index(i)] = j
        else:
            continue
        apply(ws, lanes, order)
        c = cost()
        if c <= best:
            best = c
        else:
            orders[k] = old
            apply(ws, lanes, old)
    return best


# ------------------------------------------------------------------------------------------------ drawing
def text(x, y, s, size=12, anchor="start", cls="t", weight=None, fill=None):
    extra = (' font-weight="%s"' % weight if weight else "") + (' fill="%s"' % fill if fill else "")
    return '<text x="%g" y="%g" font-size="%g" text-anchor="%s" class="%s"%s>%s</text>' % (x, y, size, anchor, cls, extra, escape(s))


def draw(wires, splitters, crossings):
    o = []
    height = esp.y1 + 120
    o.append('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d">' % (W, height, W, height))
    o.append('<title>Sniffy v1 wiring (dupont): every wire runs from the end of one pin to the end of another pin</title>')
    o.append('''<style>
  .t { font-family: Menlo, Consolas, "DejaVu Sans Mono", monospace; fill: #222; }
  .h { font-family: Helvetica, Arial, "DejaVu Sans", sans-serif; fill: #222; }
  .box { fill: #fafafa; stroke: #444; stroke-width: 2; }
  .espbox { fill: #eef3f8; stroke: #444; stroke-width: 2; }
  .spl { fill: #fff6dc; stroke: #c28f00; stroke-width: 2; }
  .stub { stroke: #444; stroke-width: 3; stroke-linecap: round; }
  .note { font-family: Helvetica, Arial, "DejaVu Sans", sans-serif; fill: #555; font-style: italic; }
</style>''')
    o.append('<rect width="%d" height="%d" fill="#ffffff"/>' % (W, height))
    o.append(text(W / 2, 34, "Sniffy v1 — wiring (dupont wires and home-made splitters)", 22, "middle", "h", "bold"))
    o.append(text(W / 2, 58, "Follow a colour: every wire runs from the end of one pin (small circle) to the end of another pin. "
                  "Wires only meet at pins; where one wire crosses another it jumps over it with a gap.", 12, "middle", "h"))
    # legend
    lx = 60
    for net in ("3V3", "5V", "GND", "SDA", "SCL", "TX", "SPI"):
        col, lab = NET[net]
        o.append('<line x1="%d" y1="80" x2="%d" y2="80" stroke="%s" stroke-width="4" stroke-linecap="round"/>' % (lx, lx + 36, col))
        o.append(text(lx + 44, 84, lab, 12))
        lx += 44 + 8 * len(lab) + 26
    # boxes
    for c in [esp] + MODULES + splitters:
        cls = "espbox" if c is esp else ("spl" if isinstance(c, Splitter) else "box")
        o.append('<rect x="%g" y="%g" width="%g" height="%g" rx="10" class="%s"/>' % (c.x0, c.y0, c.x1 - c.x0, c.y1 - c.y0, cls))
        o.append(text((c.x0 + c.x1) / 2, c.y0 + 22, c.title, 14, "middle", "t", "bold"))
        o.append(text((c.x0 + c.x1) / 2, c.y0 + 40, c.sub, 11, "middle", "t", fill="#555"))
    # pin stubs, labels
    for c in [esp] + MODULES + splitters:
        for p in c.pins:
            edge = c.x0 if p.side == "L" else c.x1
            col = NET[p.net][0] if p.net else "#9e9e9e"
            o.append('<line x1="%g" y1="%g" x2="%g" y2="%g" class="stub"/>' % (edge, p.y, p.x, p.y))
            o.append('<circle cx="%g" cy="%g" r="5" fill="%s" stroke="#222" stroke-width="1.5"/>' % (p.x, p.y, col if p.net else "#ffffff"))
            lab = p.label
            if c is esp:
                lab = p.label + ("  " + p.note if p.note else "")
                o.append(text(c.x1 - 12, p.y + 4, lab, 12, "end"))
            elif isinstance(c, Splitter):
                if p.side == "L":
                    o.append(text(c.x0 + 12, p.y + 4, "in", 12, "start", "t", "bold"))
                else:
                    o.append(text(c.x1 - 12, p.y + 4, "→ " + p.note, 12, "end"))
            else:
                lab = p.label + (" (%s)" % p.note if p.note else "")
                o.append(text(c.x0 + 12, p.y + 4, lab, 12, "start", "t", "bold" if p.net else None, None if p.net else "#777"))
    # wires: horizontal stretches first, then the vertical ones with a white gap where they cross something
    segs = [(w, p, q) for w in wires for (p, q) in segments(w.pts)]
    for w, p, q in segs:
        if p[1] == q[1]:
            o.append('<line x1="%g" y1="%g" x2="%g" y2="%g" stroke="%s" stroke-width="3" stroke-linecap="round"/>' % (p[0], p[1], q[0], q[1], NET[w.net][0]))
    for w, p, q in segs:
        if p[0] == q[0]:
            y0, y1 = sorted((p[1], q[1]))
            o.append('<line x1="%g" y1="%g" x2="%g" y2="%g" stroke="#ffffff" stroke-width="9" />' % (p[0], y0 + 7, p[0], y1 - 7))
            o.append('<line x1="%g" y1="%g" x2="%g" y2="%g" stroke="%s" stroke-width="3" stroke-linecap="round"/>' % (p[0], y0, p[0], y1, NET[w.net][0]))
    # wires: bend the corners with round joins (draw dots of the wire colour at the corners)
    for w in wires:
        for p in w.pts[1:-1]:
            o.append('<circle cx="%g" cy="%g" r="1.5" fill="%s"/>' % (p[0], p[1], NET[w.net][0]))
    # pin end markers again on top of the wires
    for c in [esp] + MODULES + splitters:
        for p in c.pins:
            col = NET[p.net][0] if p.net else "#ffffff"
            o.append('<circle cx="%g" cy="%g" r="5" fill="%s" stroke="#222" stroke-width="1.5"/>' % (p.x, p.y, col))
    # notes
    ny0 = esp.pin("GPIO5").y + 120
    for i, line in enumerate(("The USB-C charger (5 V)", "plugs into the ESP32.", "Its 5V pin (VBUS) feeds", "the radar directly; the", "3V3 pin feeds the sensors", "and the display through", "the 3V3 splitter.")):
        o.append(text(esp.x0 + 14, ny0 + 18 * i, line, 12, "start", "note"))
    o.append(text(scd40.x1 + 14, scd40.y0 + 60, "470 µF across 3V3 / GND", 12, "start", "note"))
    o.append(text(scd40.x1 + 14, scd40.y0 + 76, "at the SCD40 pins", 12, "start", "note"))
    o.append(text(radar.x1 + 14, radar.y0 + 60, "220 µF across 5V / GND", 12, "start", "note"))
    o.append(text(radar.x1 + 14, radar.y0 + 76, "at the radar pins", 12, "start", "note"))
    o.append(text(bh1750.x1 + 14, bh1750.y0 + 60, "ADDR left open (address 0x23)", 12, "start", "note"))
    o.append(text(radar.x1 + 14, radar.y0 + 110, "OUT left open (UART only)", 12, "start", "note"))
    ny = height - 70
    for i, line in enumerate((
            "Splitters = home-made: a male header strip (1 × N+1 pins) with all pins soldered together; the input pin takes the wire from the ESP32, the other pins go to the modules (one dupont wire per pin).",
            "ESP32 pin positions here are grouped by function, not in board order. Radar: board TX = GPIO21, board RX = GPIO20. I²C pull-ups: leave them on ONE board only. Keep wires ~15 cm.",
            "Generated by hardware/tools/make_wiring_svg.py (it also checks that every wire of docs/wiring.md is drawn: %d wires, %d crossings)." % (len(wires), crossings))):
        o.append(text(60, ny + 18 * i, line, 12, "start", "note"))
    o.append("</svg>")
    return "\n".join(o)


# ------------------------------------------------------------------------------------------------ verification
EXPECTED = {   # (from pin, to pin) of every wire in docs/wiring.md, through the splitters
    ("ESP.3V3", "S_3V3.in"), ("ESP.GND", "S_GND.in"), ("ESP.GPIO4", "S_SDA.in"), ("ESP.GPIO5", "S_SCL.in"),
    ("ESP.GPIO0", "Display.BUSY"), ("ESP.GPIO1", "Display.RES"), ("ESP.GPIO3", "Display.D/C"), ("ESP.GPIO10", "Display.CS"),
    ("ESP.GPIO6", "Display.SCL"), ("ESP.GPIO7", "Display.SDA"),
    ("ESP.GPIO20", "Radar.TX"), ("ESP.GPIO21", "Radar.RX"), ("ESP.5V", "Radar.VCC"),
}
EXPECTED_SPLITTER_OUTS = {
    "3V3": {"Display.VCC", "SCD40.VCC", "SHT40.VIN", "BH1750.VCC"},
    "GND": {"Display.GND", "SCD40.GND", "SHT40.GND", "BH1750.GND", "Radar.GND"},
    "SDA": {"SCD40.SDA", "SHT40.SDA", "BH1750.SDA"},
    "SCL": {"SCD40.SCL", "SHT40.SCL", "BH1750.SCL"},
}


def verify(wires, splitters):
    errors = []
    pins = {p.name: p for c in [esp] + MODULES + splitters for p in c.pins}
    drawn = {(w.a.name, w.b.name) for w in wires}
    for e in EXPECTED:
        if e not in drawn:
            errors.append("missing wire %s -> %s" % e)
    for s in splitters:
        outs = {w.b.name for w in wires if w.a.comp is s}
        if outs != EXPECTED_SPLITTER_OUTS[s.net]:
            errors.append("splitter %s outputs %s != %s" % (s.net, sorted(outs), sorted(EXPECTED_SPLITTER_OUTS[s.net])))
    for w in wires:
        first, last = w.pts[0], w.pts[-1]
        if first != (w.a.x, w.a.y) or last != (w.b.x, w.b.y):
            errors.append("wire %s -> %s does not start/end at pin ends" % (w.a.name, w.b.name))
        for p, q in segments(w.pts):
            if p[0] != q[0] and p[1] != q[1]:
                errors.append("diagonal segment in wire %s -> %s" % (w.a.name, w.b.name))
    used = {w.a.name for w in wires} | {w.b.name for w in wires}
    for name, p in pins.items():
        if p.net and name not in used:
            errors.append("pin %s has a net but no wire" % name)
        if p.net is None and name in used:
            errors.append("pin %s has no net but a wire" % name)
    for w in wires:
        if w.a.net != w.b.net and not (w.a.net in ("TX", "RX") and w.b.net in ("TX", "RX")):
            errors.append("wire %s -> %s joins different nets (%s, %s)" % (w.a.name, w.b.name, w.a.net, w.b.net))
    o, c = crossing_cost(wires)
    if o:
        errors.append("%d overlapping or touching wire stretches" % o)
    # everything inside the canvas and wires do not run through boxes
    boxes = [(cc, cc.x0, cc.y0, cc.x1, cc.y1) for cc in [esp] + MODULES + splitters]
    for w in wires:
        for p, q in segments(w.pts):
            for cc, bx0, by0, bx1, by1 in boxes:
                if cc is w.a.comp or cc is w.b.comp:
                    continue
                lo_x, hi_x, lo_y, hi_y = min(p[0], q[0]), max(p[0], q[0]), min(p[1], q[1]), max(p[1], q[1])
                if lo_x < bx1 and hi_x > bx0 and lo_y < by1 and hi_y > by0:
                    errors.append("wire %s -> %s runs through the box of %s" % (w.a.name, w.b.name, cc.name))
            if not (0 <= min(p[0], q[0]) and max(p[0], q[0]) <= W):
                errors.append("wire outside the canvas")
    return errors, c


def draw_pinout():
    """docs/images/pinout.svg: the ESP32-C3 SuperMini in board order (USB-C at the top) with what each pin is used for.
    Board order = the usual SuperMini layout; verify it against the silkscreen of your board."""
    left = [("5V", "5V", "5V (VBUS) → radar VCC"), ("GND", "GND", "GND → GND splitter"), ("3V3", "3V3", "3V3 → 3V3 splitter"),
            ("GPIO4", "SDA", "I²C SDA → SDA splitter"), ("GPIO3", "SPI", "e-paper D/C"), ("GPIO2", None, "unused (strapping pin)"),
            ("GPIO1", "SPI", "e-paper RST"), ("GPIO0", "SPI", "e-paper BUSY")]
    right = [("GPIO5", "SCL", "I²C SCL → SCL splitter"), ("GPIO6", "SPI", "e-paper CLK (SCL)"), ("GPIO7", "SPI", "e-paper MOSI (SDA)"),
             ("GPIO8", None, "unused (on-board LED, strapping)"), ("GPIO9", None, "unused (BOOT button, strapping)"),
             ("GPIO10", "SPI", "e-paper CS"), ("GPIO20", "TX", "UART RX ← radar TX"), ("GPIO21", "RX", "UART TX → radar RX")]
    width, top, pitch = 920, 150, 44
    height = top + pitch * 8 + 110
    bx0, bx1 = 360, 560
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d">' % (width, height, width, height),
         '<title>ESP32-C3 SuperMini pinout as used by Sniffy v1</title>',
         '<style>.t { font-family: Menlo, Consolas, "DejaVu Sans Mono", monospace; fill: #222; } .h { font-family: Helvetica, Arial, "DejaVu Sans", sans-serif; fill: #222; } '
         '.note { font-family: Helvetica, Arial, "DejaVu Sans", sans-serif; fill: #555; font-style: italic; }</style>',
         '<rect width="%d" height="%d" fill="#ffffff"/>' % (width, height),
         text(width / 2, 34, "ESP32-C3 SuperMini — pins used by Sniffy v1", 22, "middle", "h", "bold"),
         text(width / 2, 58, "Board order, USB-C at the top. Colours as in the wiring diagram; grey = not used.", 12, "middle", "h")]
    lx = 150
    for net, lab in (("3V3", "3V3"), ("5V", "5V"), ("GND", "GND"), ("SDA", "I²C SDA"), ("SCL", "I²C SCL"), ("TX", "UART"), ("SPI", "SPI")):
        col = NET[net][0]
        o.append('<line x1="%d" y1="84" x2="%d" y2="84" stroke="%s" stroke-width="4" stroke-linecap="round"/>' % (lx, lx + 30, col))
        o.append(text(lx + 36, 88, lab, 11))
        lx += 36 + 7 * len(lab) + 22
    o.append('<rect x="%d" y="%d" width="%d" height="%d" rx="12" fill="#eef3f8" stroke="#444" stroke-width="2"/>' % (bx0, top - 30, bx1 - bx0, pitch * 8 + 60))
    o.append('<rect x="%d" y="%d" width="64" height="20" rx="5" fill="#cfd8dc" stroke="#444" stroke-width="2"/>' % ((bx0 + bx1) / 2 - 32, top - 36))
    o.append(text((bx0 + bx1) / 2, top - 22, "USB-C", 12, "middle", "t", "bold"))
    o.append(text((bx0 + bx1) / 2, top + pitch * 4, "ESP32-C3", 15, "middle", "t", "bold"))
    o.append(text((bx0 + bx1) / 2, top + pitch * 4 + 20, "SuperMini", 13, "middle", "t"))
    for side, pins in (("L", left), ("R", right)):
        for i, (pin, net, desc) in enumerate(pins):
            y = top + pitch * i
            col = NET[net][0] if net else "#bdbdbd"
            edge = bx0 if side == "L" else bx1
            tip = edge - 24 if side == "L" else edge + 24
            o.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#444" stroke-width="3" stroke-linecap="round"/>' % (edge, y, tip, y))
            o.append('<circle cx="%d" cy="%d" r="6" fill="%s" stroke="#222" stroke-width="1.5"/>' % (tip, y, col))
            o.append(text(edge + (12 if side == "L" else -12), y + 4, pin, 12, "start" if side == "L" else "end", "t", "bold"))
            o.append(text(tip + (-14 if side == "L" else 14), y + 4, desc, 12, "end" if side == "L" else "start", "t", fill="#222" if net else "#888"))
    o.append(text(width / 2, height - 36, "Pin positions: verify against the silkscreen of your board before soldering (clones differ). RST pin: not used.", 12, "middle", "note"))
    o.append(text(width / 2, height - 18, "Generated by hardware/tools/make_wiring_svg.py; pin functions come from esphome/packages/board_esp32c3_supermini.yaml.", 12, "middle", "note"))
    o.append("</svg>")
    return "\n".join(o)


BEST_ORDER = ("3V3", "SDA", "SCL", "GND")       # splitter order (top to bottom) found by `--search`: fewest wire crossings


def main():
    rng = random.Random(7)
    search = "--search" in sys.argv
    orders = list(itertools.permutations(["3V3", "GND", "SDA", "SCL"])) if search else [BEST_ORDER]
    best = None
    for order in orders:
        splitters = build_splitters(order)
        if splitters[-1].y1 > radar.pin("TX").y - 24:
            continue                                         # the splitter stack must stay above the radar wires
        wires = make_wires(splitters)
        for _ in range(6 if search else 14):
            cost = route(wires, rng, 5000)
            if best is None or cost < best[0]:
                best = (cost, order, [list(w.pts) for w in wires])
    cost, order, pts = best
    splitters = build_splitters(order)
    wires = make_wires(splitters)
    for w, p in zip(wires, pts):
        w.pts = p
    errors, crossings = verify(wires, splitters)
    svg = draw(wires, splitters, crossings)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(svg)
    with open(OUT_PINOUT, "w", encoding="utf-8") as f:
        f.write(draw_pinout())
    print("splitter order top to bottom:", order)
    print("%d wires, %d crossings, %d problems" % (len(wires), crossings, len(errors)))
    for e in errors:
        print("  PROBLEM:", e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
