#!/usr/bin/env python3
"""Generate the Sniffy v2 carrier PCB (KiCad 10): placement, outline, GND pours, routing (Freerouting) and a DRC run.

    KiCad's own Python:  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 hardware/pcb/gen_pcb.py

Needs `gen_schematic.py` (parts, footprints, nets) and a Freerouting 2.x app (headless, no Java install needed):
    FREEROUTING=~/tools/freerouting/freerouting.app/Contents/MacOS/freerouting   (default)
Coordinates below are in the HOUSING's front view: x to the right, z up (mm, centre of the case at x = 0), the same numbers as
hardware/freecad/build_housing.py. The board is drawn in KiCad as seen from the FRONT of the device: the module sockets are on
F.Cu (facing the front wall); every part is through-hole and hand-soldered from the back, B.Cu carries only copper (no SMD, no assembly).
"""
import json
import math
import os
import re
import subprocess
import sys

import pcbnew
from pcbnew import VECTOR2I
from pcbnew import FromMM as mm

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen_schematic as gs  # noqa: E402

PROJ = gs.PROJ
OUT = gs.OUT
FPDIR = os.environ.get("KICAD_FOOTPRINT_DIR", "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints")
FREEROUTING = os.path.expanduser(os.environ.get("FREEROUTING", "~/tools/freerouting/freerouting.app/Contents/MacOS/freerouting"))
KICAD_CLI = os.environ.get("KICAD_CLI", "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli")


def V(x, z):                       # housing front view (x right, z up) -> KiCad board coordinates (y down)
    return VECTOR2I(mm(100 + x), mm(100 - z))


# ------------------------------------------------------------------------------------------------- the design (single source)
# Board outline (housing inner size 89.2 x 71.2, board 0.9 mm smaller on every side), corner radius 3 (inner housing corner R3.6)
XL, XR, ZB, ZT, RC = -43.7, 43.7, 3.0, 73.2, 3.0
# Thermally isolated tongues for the SCD40 and SHT40 sockets: 1.0 mm slots on both sides, open to the bottom edge, up to z = ZS
ZS = 22.0
TONGUES = {"scd40": (6.2, 14.2), "sht40": (-27.6, -19.6)}          # x range of the tongue itself
SLOT = 1.0
# ESP32-C3 SuperMini, long edge horizontal, USB-C towards +x (the right wall), component side towards the PCB (its USB-C stays inside the case and the cable goes through the side wall)
ESP_P1X, ESP_ZTOP, ESP_ZBOT = 41.2, 71.22, 55.98                    # pin 1 (USB end) x; z of the two header rows (15.24 apart)
ANTENNA = (21.0, 58.0, 28.0, 69.0)                                  # copper keep-out under the SuperMini's PCB antenna (x0, z0, x1, z1)
HOLES = [(-40.5, 8.0), (-6.0, 18.0), (42.5, 12.0), (42.0, 45.0), (-42.0, 47.0), (6.0, 55.5)]   # 6 posts: bottom left/middle/right, right middle, left of the display, above the display

# modules as housed (front view outlines, for the silkscreen): name -> (x0, z0, x1, z1)
MODULES = {
    # round 82: the whole forehead group (radar + BH1750) moved 1.1 mm right, so the radar sits 1.5 mm inside the board edge and there is still
    # 1.0 mm between radar and BH1750 even if the radar is 22.6 mm wide (the light hole, and with it the dog's eye, moves with the BH1750)
    "LD2410C": (-42.2, 55.6, -20.2, 71.6), "BH1750": (-18.6, 56.55, -0.2, 70.65),
    "WeAct 2.13 e-paper": (-33.2, 21.75, 38.8, 51.75), "SCD40": (9.0, 2.6, 31.1, 16.5), "SHT40": (-36.0, 3.6, -22.4, 14.3),
    "ESP32-C3 SuperMini": (21.04, 54.6, 43.56, 72.6),
}

# LD2410C header: the measurement is "pads 3.6 mm from the LEFT corner", so the first pin CENTRE is 3.6 + 1.27 mm in from the module's left edge
RADAR_X0 = MODULES["LD2410C"][0]
RADAR_P1X = RADAR_X0 + 3.6 + 1.27

# socket positions: ref -> (x, z of pin 1, direction the pins continue: 'down' (-z), 'left' (-x))
SOCKETS = {
    "J1": (ESP_P1X, ESP_ZTOP, "left"), "J2": (ESP_P1X, ESP_ZBOT, "left"),      # power row on TOP, GPIO row below; both read leftwards from the USB end (owner, round 77)
    "J3": (10.2, 13.4, "down"),           # SCD40: pin 1 at the top (ASSUMED direction, verify on paper)
    "J4": (-1.5, 68.7, "down"),           # BH1750: pin row 1.3 mm from the module's header edge (caliper), chip behind the Ø5 light hole at x = -12.2
    "J5": (RADAR_P1X, 69.8, "right"),     # LD2410C: header along the top edge; pad edge 3.6 mm from the LEFT corner -> the TX pin centre is 4.87 mm in
    "J10": (-8.0, 11.0, "right"),        # expansion header: 3V3, GND, IO2, IO8, IO9 (5 pins) - bottom middle, in the free area
    "J7": (-14.0, 14.7, "down"),          # I2C expansion (Qwiic order), free area next to the SHT40 tongue
    "J9": (-23.6, 12.8, "down"),          # SHT40
}
PIN_LABELS = {                            # the modules' own pin names (documentation layer only: for the 1:1 paper test)
    "J1": ["5V", "GND", "3V3", "4", "3", "2", "1", "0"], "J2": ["5", "6", "7", "8", "9", "10", "20", "21"],
    "J3": ["SDA", "SCL", "VCC", "GND"], "J4": ["VCC", "GND", "SCL", "SDA", "ADDR"], "J5": ["TX", "RX", "OUT", "GND", "VCC"],
    "J7": ["GND", "3V3", "SDA", "SCL"], "J9": ["VIN", "GND", "SCL", "SDA"], "J10": ["3V3", "GND", "IO2", "IO8", "IO9"],
}
EPD_LABELS = {1: "BUSY", 2: "RES", 3: "D/C", 4: "CS", 5: "SCL", 6: "SDA", 7: "GND", 8: "VCC"}   # by the module's pad number
EPD_ORIGIN = (-28.9, 40.55)               # custom e-paper footprint origin (right column, top row)
# THT parts, standing on the FRONT face in free spots, soldered from the back: ref -> (x, z of the pad midpoint, body diameter, height above the PCB)
THT = {
    "C1": (4.9, 64.0, 8.0, 11.5), "C2": (14.2, 66.0, 6.3, 11.2),   # in the forehead gap between BH1750 and ESP32 (body D8, 3.5 mm pitch, <=11.5 mm tall)                       # bulk electrolytics between the BH1750 and the ESP32 (body d assumed; see BOM)
    "C3": (10.2, 18.0, 5.0, 6.5), "C5": (-38.9, 26.0, 5.0, 6.5), "C6": (-38.9, 34.0, 5.0, 6.5),   # 100 nF radial ceramic (common D5 bodies at 2.5 mm pitch), C5/C6 in the left strip, clear of the pivot gusset (z 34.5..43.5)
    "R1": (-7.5, 5.5, 2.5, 7.0), "R2": (-1.5, 5.5, 2.5, 7.0),
                                                   # 10k pull-up for GPIO2, right under the ESP32 module (outside the antenna keep-out)                         # DNP I2C pull-ups
}


# ------------------------------------------------------------------------------------------------- footprints
def make_epd_footprint():
    """WeAct 2.13" 2x4 socket with the module's own pad numbers, mirrored for the front view (see README, 'Mirror rule')"""
    src = open(os.path.join(FPDIR, "Connector_PinSocket_2.54mm.pretty", "PinSocket_2x04_P2.54mm_Vertical.kicad_mod")).read()
    name = "PinSocket_2x04_P2.54mm_WeAct_EPD"
    out, pos = [], 0
    for m in re.finditer(r'\(pad "(\d+)" thru_hole (\w+)', src):
        blk_start = m.start()
        at = re.search(r"\(at ([-\d.]+) ([-\d.]+)", src[blk_start:blk_start + 400])
        x, y = float(at.group(1)), float(at.group(2))
        row = round(y / 2.54)
        num = (8 - 2 * row) if abs(x) < 0.01 else (7 - 2 * row)          # right column 8,6,4,2 / left column 7,5,3,1 (top to bottom)
        shape = "rect" if num == 1 else "circle"
        out.append((blk_start, m.end(), '(pad "%d" thru_hole %s' % (num, shape)))
    res, last = [], 0
    for a, b, t in out:
        res.append(src[last:a])
        res.append(t)
        last = b
    res.append(src[last:])
    text = "".join(res).replace("PinSocket_2x04_P2.54mm_Vertical", name)
    d = os.path.join(OUT, "sniffy.pretty")
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, name + ".kicad_mod"), "w").write(text)
    open(os.path.join(OUT, "fp-lib-table"), "w").write(
        '(fp_lib_table\n  (version 7)\n  (lib (name "sniffy")(type "KiCad")(uri "${KIPRJMOD}/sniffy.pretty")(options "")(descr "Sniffy carrier footprints"))\n)\n')
    return name


def load_fp(libnick, name):
    lib = os.path.join(OUT, "sniffy.pretty") if libnick == "sniffy" else os.path.join(FPDIR, libnick + ".pretty")
    fp = pcbnew.FootprintLoad(lib, name)
    assert fp is not None, (libnick, name)
    return fp


# ------------------------------------------------------------------------------------------------- outline
def outline_path():
    """list of ('L', (x, z)) / ('A', mid, end) from the start point; counter-clockwise in the front view"""
    P = [("S", (XL + RC, ZB))]
    xs = sorted((a - SLOT, a, b, b + SLOT) for a, b in TONGUES.values())
    for (s0, t0, t1, s1) in xs:
        P += [("L", (s0, ZB)), ("L", (s0, ZS)), ("A", ((s0 + t0) / 2, ZS + SLOT / 2), (t0, ZS)), ("L", (t0, ZB)), ("L", (t1, ZB)),
              ("L", (t1, ZS)), ("A", ((t1 + s1) / 2, ZS + SLOT / 2), (s1, ZS)), ("L", (s1, ZB))]
    r = RC * (1 - math.sqrt(0.5))
    P += [("L", (XR - RC, ZB)), ("A", (XR - r, ZB + r), (XR, ZB + RC)), ("L", (XR, ZT - RC)), ("A", (XR - r, ZT - r), (XR - RC, ZT)),
          ("L", (XL + RC, ZT)), ("A", (XL + r, ZT - r), (XL, ZT - RC)), ("L", (XL, ZB + RC)), ("A", (XL + r, ZB + r), (XL + RC, ZB))]
    return P


def outline_polygon():
    pts, cur = [], None
    for seg in outline_path():
        if seg[0] == "S":
            cur = seg[1]
            pts.append(cur)
        elif seg[0] == "L":
            cur = seg[1]
            pts.append(cur)
        else:
            mid, end = seg[1], seg[2]
            # circle through cur, mid, end
            (ax, ay), (bx, by), (cx, cy) = cur, mid, end
            d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
            ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
            uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
            a0, a1, am = math.atan2(ay - uy, ax - ux), math.atan2(cy - uy, cx - ux), math.atan2(by - uy, bx - ux)
            sw = (a1 - a0) % (2 * math.pi)
            da = sw if (am - a0) % (2 * math.pi) <= sw else sw - 2 * math.pi
            rad = math.hypot(ax - ux, ay - uy)
            for i in range(1, 9):
                t = a0 + da * i / 8
                pts.append((ux + rad * math.cos(t), uy + rad * math.sin(t)))
            cur = end
    return pts


def add_outline(board):
    cur = None
    for seg in outline_path():
        if seg[0] == "S":
            cur = seg[1]
            continue
        s = pcbnew.PCB_SHAPE(board)
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(mm(0.1))
        if seg[0] == "L":
            s.SetShape(pcbnew.SHAPE_T_SEGMENT)
            s.SetStart(V(*cur))
            s.SetEnd(V(*seg[1]))
            cur = seg[1]
        else:
            s.SetShape(pcbnew.SHAPE_T_ARC)
            s.SetArcGeometry(V(*cur), V(*seg[1]), V(*seg[2]))
            cur = seg[2]
        board.Add(s)


# ------------------------------------------------------------------------------------------------- board
def new_net(board, name):
    n = pcbnew.NETINFO_ITEM(board, name)
    board.Add(n)
    return n


def build():
    board = pcbnew.BOARD()
    ds = board.GetDesignSettings()
    ds.m_MinClearance = mm(0.2)
    ds.m_TrackMinWidth = mm(0.2)
    ds.m_ViasMinSize = mm(0.6)
    ds.m_MinThroughDrill = mm(0.3)
    ds.m_ViasMinAnnularWidth = mm(0.13)
    ds.m_CopperEdgeClearance = mm(0.3)
    ds.m_HoleToHoleMin = mm(0.25)
    epd = make_epd_footprint()
    pinmap = json.load(open(os.path.join(OUT, "pinmap.json")))
    nets = {}

    def net(name):
        if name not in nets:
            nets[name] = new_net(board, name)
        return nets[name]

    # netclasses: widths used by the router
    ns = ds.m_NetSettings
    dflt = ns.GetDefaultNetclass()
    dflt.SetClearance(mm(0.3)); dflt.SetTrackWidth(mm(0.25)); dflt.SetViaDiameter(mm(0.6)); dflt.SetViaDrill(mm(0.3))
    for cname, width, members in (("Power", 0.4, ["+5V", "VBUS"]), ("Rail", 0.4, ["+3V3", "GND"])):
        nc = pcbnew.NETCLASS(cname)
        nc.SetClearance(mm(0.3)); nc.SetTrackWidth(mm(width)); nc.SetViaDiameter(mm(0.6)); nc.SetViaDrill(mm(0.3))
        ns.SetNetclass(cname, nc)
        for mname in members:
            ns.SetNetclassPatternAssignment(mname, cname)

    add_outline(board)

    def place(ref, x, z, rot=0, back=False):
        lib_id, value, footprint = gs.PARTS[ref][0], gs.PARTS[ref][1], gs.PARTS[ref][2]
        libnick, name = footprint.split(":")
        if ref == "J6":
            libnick, name = "sniffy", epd
        fp = load_fp(libnick, name)
        fp.SetReference(ref)
        fp.SetValue(value)
        fp.SetPosition(V(x, z))
        board.Add(fp)
        if back:
            fp.Flip(V(x, z), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
            if rot:
                fp.Rotate(V(x, z), pcbnew.EDA_ANGLE(rot, pcbnew.DEGREES_T))
        else:
            fp.SetOrientationDegrees(rot)
        fp.SetDNP(bool(gs.PARTS[ref][4]))
        if ref[0] == "J" or ref in ("R1", "R2", "C1", "C2", "C3", "C5", "C6"):
            fp.Reference().SetVisible(False)
        for p in fp.Pads():
            n = pinmap[ref].get(p.GetNumber())
            if n is not None:
                p.SetNet(net(n))
        return fp

    # sockets: rotate until pad 2 lies in the wanted direction from pad 1
    for ref, (x, z, d) in SOCKETS.items():
        want = {"down": (0, 1), "left": (-1, 0), "right": (1, 0)}[d]
        for rot in (0, 90, 180, 270):
            fp = place(ref, x, z, rot)
            pads = {p.GetNumber(): p.GetPosition() for p in fp.Pads()}
            dx, dy = pads["2"].x - pads["1"].x, pads["2"].y - pads["1"].y
            if abs(dx / 1e6 - want[0] * 2.54) < 0.01 and abs(dy / 1e6 - want[1] * 2.54) < 0.01:
                break
            board.Remove(fp)
        else:
            raise SystemExit("no rotation for " + ref)
    place("J6", *EPD_ORIGIN, 0)
    for ref, (x, z, _d, _h) in THT.items():
        fp = place(ref, x, z, 0)
        mid = [(p_.GetPosition().x + q_.GetPosition().x) / 2 for p_, q_ in [tuple(fp.Pads())[:2]]][0]
        fp.SetPosition(VECTOR2I(fp.GetPosition().x + V(x, z).x - int(mid), fp.GetPosition().y))
    for (x, z) in HOLES:
        fp = load_fp("MountingHole", "MountingHole_2.2mm_M2")
        fp.SetPosition(V(x, z))
        fp.SetReference("H")
        fp.Reference().SetVisible(False)
        board.Add(fp)

    # silkscreen: where each module sits (front side) and which way it points
    def line(layer, a, b, w=0.15):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetLayer(layer)
        s.SetWidth(mm(w))
        s.SetStart(V(*a))
        s.SetEnd(V(*b))
        board.Add(s)

    def text(layer, s_, x, z, size=1.0, rot=0, mirror=False):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(s_)
        t.SetLayer(layer)
        t.SetPosition(V(x, z))
        t.SetTextSize(VECTOR2I(mm(size), mm(size)))
        t.SetTextThickness(mm(0.15))
        t.SetTextAngleDegrees(rot)
        t.SetMirrored(mirror)
        board.Add(t)

    for name, (x0, z0, x1, z1) in MODULES.items():
        x0c, x1c = max(x0, XL + 0.4), min(x1, XR - 0.4)
        z0c, z1c = max(z0, ZB + 0.4), min(z1, ZT - 0.4)
        for a, b in (((x0c, z0c), (x1c, z0c)), ((x1c, z0c), (x1c, z1c)), ((x1c, z1c), (x0c, z1c)), ((x0c, z1c), (x0c, z0c))):
            line(pcbnew.Dwgs_User, a, b)
        if name != "WeAct 2.13 e-paper":
            text(pcbnew.Dwgs_User, name, (x0c + x1c) / 2, (z0c + z1c) / 2 + (1.8 if name in ("SCD40", "SHT40") else 0), 1.0)
    def label(s_, x, z, rot=0, just="L", size=0.9):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(s_)
        t.SetLayer(pcbnew.Dwgs_User)
        t.SetPosition(V(x, z))
        t.SetTextSize(VECTOR2I(mm(size), mm(size)))
        t.SetTextThickness(mm(0.12))
        t.SetTextAngleDegrees(rot)
        t.SetHorizJustify({"L": pcbnew.GR_TEXT_H_ALIGN_LEFT, "R": pcbnew.GR_TEXT_H_ALIGN_RIGHT, "C": pcbnew.GR_TEXT_H_ALIGN_CENTER}[just])
        board.Add(t)
    # ---- silkscreen pin labels. Rule that keeps them readable: a label runs AWAY from its row (rotated 90 degrees for a horizontal
    # row, upright for a vertical row), so it only occupies 0.8 mm along a 2.54 mm pitch and can never hit its neighbour.
    # Pin 1 is the square pad; the paper test still prints "number + name" for every pin.
    SILK = {"J1": (0.0, -3.0, 90, "C"), "J2": (0.0, 2.6, 90, "C"), "J3": (1.5, 0.0, 0, "L"), "J4": (-1.9, 0.0, 0, "R"),
            "J5": (0.0, -3.0, 90, "C"), "J7": (-1.9, 0.0, 0, "R"), "J9": (1.5, 0.0, 0, "L"), "J10": (0.0, 3.6, 90, "C")}

    def slabel(s_, x, z, rot, just, size=0.8):
        for layer, mirror in ((pcbnew.F_SilkS, False), (pcbnew.B_SilkS, True)):     # the same label front and back (back mirrored)
            t = pcbnew.PCB_TEXT(board)
            t.SetText(s_)
            t.SetLayer(layer)
            t.SetPosition(V(x, z))
            t.SetTextSize(VECTOR2I(mm(size), mm(size)))
            t.SetTextThickness(mm(0.13))
            t.SetTextAngleDegrees(rot)
            t.SetMirrored(mirror)
            _j = {"L": "R", "R": "L", "C": "C"}[just] if mirror else just      # mirroring flips the text direction: swap the anchor side
            t.SetHorizJustify({"L": pcbnew.GR_TEXT_H_ALIGN_LEFT, "R": pcbnew.GR_TEXT_H_ALIGN_RIGHT, "C": pcbnew.GR_TEXT_H_ALIGN_CENTER}[_j])
            board.Add(t)

    for ref, names in PIN_LABELS.items():
        x, z, d = SOCKETS[ref]
        dx, dz, rot, just = SILK.get(ref, (1.9, 0.0, 0, "L"))
        for i, nm in enumerate(names):
            if d == "down":
                slabel(nm, x + dx, z - 2.54 * i + dz, rot, just)
            else:
                slabel(nm, x + (2.54 * i if d == "right" else -2.54 * i) + dx, z + dz, rot, just)
    # the e-paper 2x4 socket: pin numbers outside each column (its names are long; the paper test and the module itself label them)
    for _pad in range(1, 9):
        _col = 0 if _pad % 2 == 0 else -2.54
        _row = (8 - _pad) // 2 if _pad % 2 == 0 else (7 - _pad) // 2
        slabel(str(_pad), EPD_ORIGIN[0] + _col + (2.2 if _col == 0 else -2.2), EPD_ORIGIN[1] - 2.54 * _row,
               0, "L" if _col == 0 else "R", size=0.8)
    for pad, nm in EPD_LABELS.items():
        col, row = (0, (8 - pad) // 2) if pad % 2 == 0 else (-2.54, (7 - pad) // 2)
        label("%d %s" % (pad, nm), EPD_ORIGIN[0] + col + (1.8 if col == 0 else -1.8), EPD_ORIGIN[1] - 2.54 * row, 0, "L" if col == 0 else "R")
    text(pcbnew.Dwgs_User, "FRONT SIDE - every part is on this side (the back has only copper and solder joints)", 0, 76.0, 1.2)
    text(pcbnew.Dwgs_User, "Paper test: place a module over its drawing, pins pointing DOWN into the holes.", 0, 74.0, 1.0)
    text(pcbnew.Dwgs_User, "ESP32 (right): plain side towards you - USB-C faces the board, so USB end is DOWN/here: ", 0, 52.0, 1.0)
    # values next to the through-hole parts, on the board's own silkscreen (they also show up on the paper test)
    for _ref, _txt, _x, _z, _rot in (("C1", "C1 470uF", 5.5, 58.2, 0), ("C2", "C2 220uF", 19.2, 66.0, 90),
                                     ("C3", "C3 100nF", 10.2, 21.0, 0), ("C5", "C5 100nF", -38.9, 21.3, 0),
                                     ("C6", "C6 100nF", -38.9, 38.8, 0)):
        text(pcbnew.F_SilkS, _txt, _x, _z, 0.9, _rot)
        text(pcbnew.B_SilkS, _txt, _x, _z, 0.9, _rot, True)
    text(pcbnew.Dwgs_User, "WeAct 2.13 e-paper", 5, 28.0, 1.2)
    text(pcbnew.Dwgs_User, "EPD header end", -31.0, 45.0, 0.8)
    # USB end of the SuperMini is at +x: the ESP32's own USB-C and its plug leave to the right
    text(pcbnew.Dwgs_User, "USB end", 44.6, 63.6, 1.0, 90, False)
    text(pcbnew.Dwgs_User, "->", 46.2, 63.6, 1.0, 0, False)
    # true body outline of the ceramic caps (footprint silk is smaller than a real D5 body)
    for ref, (x, z, d, h) in THT.items():
        if ref in ("C3", "C5", "C6") and d >= 4.5:
            c = pcbnew.PCB_SHAPE(board)
            c.SetShape(pcbnew.SHAPE_T_CIRCLE)
            c.SetLayer(pcbnew.Dwgs_User)
            c.SetWidth(mm(0.15))
            c.SetStart(V(x - d / 2, z))
            c.SetEnd(V(x + d / 2, z))
            board.Add(c)
    text(pcbnew.Dwgs_User, "+ on square pad (C1, C2)", 0.0, 60.0, 0.9)
    text(pcbnew.B_SilkS, "Sniffy v1.0", 20.0, 38.5, 1.6, 0, True)
    text(pcbnew.B_SilkS, "Created by: xs4free", 20.0, 35.0, 1.0, 0, True)
    text(pcbnew.B_SilkS, "2026-12-11", 20.0, 31.5, 1.0, 0, True)
    text(pcbnew.B_SilkS, "Power: ESP32 USB-C", 28.0, 22.0, 0.9, 0, True)

    ls_cu = pcbnew.LSET()
    ls_cu.AddLayer(pcbnew.F_Cu)
    ls_cu.AddLayer(pcbnew.B_Cu)

    def keepout(x0, z0, x1, z1, tracks):
        z = pcbnew.ZONE(board)
        z.SetIsRuleArea(True)
        z.SetLayerSet(ls_cu)
        z.SetDoNotAllowZoneFills(True)
        z.SetDoNotAllowTracks(tracks)
        z.SetDoNotAllowVias(tracks)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowFootprints(False)
        o = z.Outline()
        o.NewOutline()
        for (x, zz) in ((x0, z0), (x1, z0), (x1, z1), (x0, z1)):
            o.Append(mm(100 + x), mm(100 - zz))
        board.Add(z)
    # IO2 has to escape from J1 pin 6, which is boxed in by the antenna keep-out: lay that one track by hand (the router keeps pre-routed copper)
    def preroute(netname, segs, layer=pcbnew.F_Cu, w=0.25, pair=False):
        n = board.FindNet(netname)
        for seg in segs:
            a, b = seg
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(a)
            t.SetEnd(b)
            t.SetWidth(mm(w))
            t.SetLayer(layer)
            t.SetNet(n)
            board.Add(t)
    _io2 = [(28.5, 71.22), (28.5, 72.45), (-4.2, 72.45), (-4.2, 11.0), (-2.92, 11.0)]   # down the left of J4 and into J10 pin 3
    preroute("IO2", [(V(a[0], a[1]), V(b[0], b[1])) for a, b in zip(_io2[:-1], _io2[1:])], pair=True)
    keepout(*ANTENNA, True)
    # no tracks within 0.3 mm of the board edge or the slots (Freerouting does not know the edge clearance)
    e = 0.3
    for (a_, b_) in TONGUES.values():
        keepout(a_ - SLOT - 0.2, ZB - 1.0, a_ + e, ZS + SLOT + e, True)
        keepout(b_ - e, ZB - 1.0, b_ + SLOT + 0.2, ZS + SLOT + e, True)
    keepout(XL - 1, ZB - 1, XL + e, ZT + 1, True)
    keepout(XR - e, ZB - 1, XR + 1, ZT + 1, True)
    keepout(XL - 1, ZT - e, XR + 1, ZT + 1, True)
    keepout(XL - 1, ZB - 1, XR + 1, ZB + e, True)
    return board


def widen(board, min_w=0.2):
    """Freerouting may squeeze a track below the board's minimum width to get through a gap: bring it back up (DRC verifies the clearance)."""
    n = 0
    for t in board.GetTracks():
        if t.GetClass() != "PCB_VIA" and t.GetWidth() < mm(min_w) - 1:
            t.SetWidth(mm(min_w))
            n += 1
    if n:
        print("  widened %d track(s) to %.2f mm" % (n, min_w))


def add_gnd(board):
    """GND pour on both layers (not on the two tongues: copper there only as traces, so heat cannot creep along it)"""
    ls_cu = pcbnew.LSET()
    ls_cu.AddLayer(pcbnew.F_Cu)
    ls_cu.AddLayer(pcbnew.B_Cu)
    gnd = board.FindNet("GND")
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        z = pcbnew.ZONE(board)
        z.SetLayer(layer)
        z.SetNet(gnd)
        z.SetMinThickness(mm(0.2))
        z.SetLocalClearance(mm(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(mm(0.25))
        z.SetThermalReliefSpokeWidth(mm(0.4))
        o = z.Outline()
        o.NewOutline()
        for (x, zz) in outline_polygon():
            o.Append(mm(100 + x), mm(100 - zz))
        board.Add(z)
    for (a_, b_) in TONGUES.values():
        z = pcbnew.ZONE(board)
        z.SetIsRuleArea(True)
        z.SetLayerSet(ls_cu)
        z.SetDoNotAllowZoneFills(True)
        z.SetDoNotAllowTracks(False)
        z.SetDoNotAllowVias(False)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowFootprints(False)
        o = z.Outline()
        o.NewOutline()
        for (x, zz) in ((a_ - 0.1, ZB - 1.0), (b_ + 0.1, ZB - 1.0), (b_ + 0.1, ZS), (a_ - 0.1, ZS)):
            o.Append(mm(100 + x), mm(100 - zz))
        board.Add(z)


# ------------------------------------------------------------------------------------------------- route, fill, check
def fill(board):
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())


def route(board, path):
    dsn, ses = path + ".dsn", path + ".ses"
    pcbnew.SaveBoard(path + "-unrouted.kicad_pcb", board)
    assert pcbnew.ExportSpecctraDSN(board, dsn), "DSN export failed"
    if not os.path.exists(FREEROUTING):
        raise SystemExit("Freerouting not found: " + FREEROUTING)
    if os.path.exists(ses):
        os.remove(ses)
    r = subprocess.run([FREEROUTING, "-de", dsn, "-do", ses, "-mp", "300", "-mt", "8"], capture_output=True, text=True, timeout=1800)
    tail = [l for l in (r.stdout + r.stderr).splitlines() if l.strip()][-12:]
    print("\n".join("   freerouting: " + l for l in tail))
    assert os.path.exists(ses), "Freerouting wrote no session file"
    assert pcbnew.ImportSpecctraSES(board, ses), "SES import failed"


def write_geometry():
    """hardware/pcb/sniffy-carrier/board_geometry.json: everything the FreeCAD housing needs (single source of truth)"""
    json.dump({
        "outline": [[round(x, 3), round(z, 3)] for (x, z) in outline_polygon()], "holes": HOLES, "hole_d": 2.2,
        "pcb_t": 1.6, "modules": MODULES, "sockets": {k: [v[0], v[1], v[2], len(PIN_LABELS[k])] for k, v in SOCKETS.items()},
        "epd_origin": EPD_ORIGIN, "esp_p1x": ESP_P1X, "antenna": ANTENNA, "tongues": TONGUES, "zs": ZS, "slot": SLOT,
        "esp_usb": {"z": (MODULES["ESP32-C3 SuperMini"][1] + MODULES["ESP32-C3 SuperMini"][3]) / 2, "x_mouth": MODULES["ESP32-C3 SuperMini"][2] + 0.6},
        "tht": [{"ref": k, "x": v[0], "z": v[1], "d": v[2], "h": v[3]} for k, v in THT.items()],
        "limits": {"xl": XL, "xr": XR, "zb": ZB, "zt": ZT},
    }, open(os.path.join(OUT, "board_geometry.json"), "w"), indent=1)


def verify(pcb):
    """read the saved board back and compare every pad's net with the schematic's pin map (pinmap.json)"""
    b = pcbnew.LoadBoard(pcb)
    want = json.load(open(os.path.join(OUT, "pinmap.json")))
    bad, n = [], 0
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        if ref not in want:
            continue
        for p in fp.Pads():
            w = want[ref].get(p.GetNumber(), "__missing__")
            if w == "__missing__":
                bad.append("%s pad %s not in the pin map" % (ref, p.GetNumber()))
                continue
            n += 1
            have = p.GetNetname() or None
            if have != w:
                bad.append("%s pad %s: PCB net %s, schematic net %s" % (ref, p.GetNumber(), have, w))
    missing = sorted(set(want) - {fp.GetReference() for fp in b.GetFootprints()})
    if missing:
        bad.append("not placed: " + ", ".join(missing))
    print("PCB vs pin map: %d pads checked, %s" % (n, "OK" if not bad else "%d MISMATCH" % len(bad)))
    for x in bad:
        print("   MISMATCH", x)
    if bad:
        sys.exit(1)


def main():
    board = build()
    pcb = os.path.join(OUT, PROJ + ".kicad_pcb")
    route(board, os.path.join(OUT, "route"))
    widen(board)
    add_gnd(board)
    fill(board)
    pcbnew.SaveBoard(pcb, board)
    print("wrote", pcb)
    write_geometry()
    verify(pcb)


if __name__ == "__main__":
    main()
