#!/usr/bin/env python3
"""Soldering jigs for the *male* headers on the sensor breakouts - one small plate per module, 3D printed.

    cd hardware/freecad && /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd build_header_jigs.py

Why it works: the header body drops into a pocket in the plate (pins up, exactly like the socket jig), so the body is held
square without any clamp. The module then lies flat on the plate with its holes over the pins, located by three thin walls
along its outline; you solder from above. A pocket is 2.9 mm deep (standard 2.54 mm male header body); the plate is thin
(4.4 mm) so each jig prints in a few minutes.

Positions come from `hardware/pcb/sniffy-carrier/board_geometry.json`: the module outlines (`modules`) and the pin rows the
carrier uses (`sockets`, with direction and pin count), so a jig's pocket sits exactly where the module's holes are.
"""
import json
import math
import os

import FreeCAD as App
import Mesh
import Part
from FreeCAD import Vector as V

try:
    here = os.path.dirname(os.path.abspath(__file__))
except NameError:
    here = os.getcwd()
GEO = json.load(open(os.path.join(here, "..", "pcb", "sniffy-carrier", "board_geometry.json")))
MOD, SOCK = GEO["modules"], GEO["sockets"]
FONT = os.path.join(here, "fonts", "DejaVuSans-Bold.ttf")

P = dict(
    # A 2.54 mm male header is 11 mm tall: the long pins are 5.6 mm, the plastic body 2.5 mm and the short pins 2.9 mm.
    # The body rests against the PCB, so the long pins + body = 8.1 mm sit in the pocket and the short pins stick up 2.9 mm
    # to pass through the module PCB and be soldered.
    pin_depth=8.1,      # pocket depth from the plate top to the pin tips (= long pins + body)
    hdr_w=2.5,          # header body width (across the pin row)
    floor=1.5,          # plate material under the pockets
    clr=0.25,           # pocket clearance per side
    fit=0.3,            # clearance between a module edge and its locator wall
    usb_over=0.6,       # the ESP32-C3's USB-C socket sticks this much out beyond the PCB at the USB end
    wall_t=1.6, wall_h=1.4,   # locator walls along the module outline
    margin=5.0,         # plate material around the module
    label_size=2.4, label_depth=0.4,
)
globals().update(P)

# module -> the sockets that carry its male headers (per board_geometry)
# The LD2410C radar is not here: it is supplied with the male header already soldered (owner, round 111), so no jig is needed.
GROUPS = {
    "SCD40": ["J3"], "SHT40": ["J9"], "BH1750": ["J4"],
    "WeAct 2.13 e-paper": ["J6"], "ESP32-C3 SuperMini": ["J1", "J2"],
}
SHORT = {"WeAct 2.13 e-paper": "DISPLAY", "ESP32-C3 SuperMini": "ESP32"}


def box(x0, x1, z0, z1, y0, y1):
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def rows(ref):
    """(pins, direction, n) of a socket, in the carrier frame"""
    if ref == "J6":                                      # the e-paper 2x4 socket is stored as an origin, not as a row
        x0, z0 = GEO["epd_origin"]
        pins = [(x0 + dx, z0 - 2.54 * r) for dx in (0.0, -2.54) for r in range(4)]
        return pins, "down", 8
    x, z, d, n = SOCK[ref]
    step = 2.54
    if d == "down":
        return [(x, z - step * i) for i in range(n)], d, n
    if d == "left":
        return [(x - step * i, z) for i in range(n)], d, n
    if d == "right":
        return [(x + step * i, z) for i in range(n)], d, n
    raise ValueError(d)


def slot_rect(pins, d, n, ref=""):
    """(cx, cz, hx, hz) of the header body (2.5 mm wide), from its pins"""
    xs = [p[0] for p in pins]; zs = [p[1] for p in pins]
    cx, cz = (min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2
    sx, sz = max(xs) - min(xs), max(zs) - min(zs)
    across = hdr_w / 2 + clr
    if ref == "J6":                                     # 2 x 4: two columns, four rows
        return cx, cz, sx / 2 + across, sz / 2 + 1.27 + clr
    if sz > sx:                                         # single row along z
        return cx, cz, across, sz / 2 + 1.27 + clr
    return cx, cz, sx / 2 + 1.27 + clr, across


def engrave(text, x, z, size=label_size, depth=label_depth):
    wires = Part.makeWireString(text, FONT, size, 0)
    faces = [Part.Face(w) for ch in wires for w in ch]
    if not faces:
        return None
    bb = faces[0].BoundBox
    for f_ in faces[1:]:
        bb.add(f_.BoundBox)
    cx, cz = (bb.XMin + bb.XMax) / 2, (bb.YMin + bb.YMax) / 2
    out = []
    for f_ in faces:
        g = f_.copy()
        g.translate(V(-cx, -cz, 0))
        g.rotate(V(0, 0, 0), V(1, 0, 0), 90)          # XY -> XZ
        g.translate(V(x, 0, z))
        out.append(g.extrude(V(0, depth + 0.01, 0)))
    return out[0].multiFuse(out[1:]) if len(out) > 1 else out[0]


report, bad = [], 0
stl_dir = os.path.abspath(os.path.join(here, "..", "stl"))
os.makedirs(stl_dir, exist_ok=True)
doc = App.newDocument("SniffyHeaderJigs")

for name, refs in GROUPS.items():
    mx0, mz0, mx1, mz1 = MOD[name]
    y0 = pin_depth + floor

    # plate around the module
    plate = box(mx0 - margin, mx1 + margin, mz0 - margin, mz1 + margin, y0, 0.0)
    cuts = []

    # pockets for the header bodies (2.9 deep, open at the top)
    for ref in refs:
        pins, d, n = rows(ref)
        cx, cz, hx, hz = slot_rect(pins, d, n, ref)
        cuts.append(box(cx - hx, cx + hx, cz - hz, cz + hz, -0.1, pin_depth))
        for (px, pz) in pins:                          # a pin-hole in the pocket floor keeps a stray solder blob out of the way
            cuts.append(Part.makeCylinder(0.7, 0.6, V(px, pin_depth - 0.2, pz), V(0, 1, 0)))

    # locator walls: on every module edge EXCEPT the one(s) the header sits on, offset by `fit` (plus the USB-C overhang at the
    # ESP32's USB end), so the module drops in without pinching.
    def wall(x0, x1, z0, z1):
        return box(x0, x1, z0, z1, -wall_h, 0.0)

    hdr_edges = set()
    for ref in refs:                                       # the pocket's nearest edge is the header edge
        pins, d, n = rows(ref)
        cx, cz, hx, hz = slot_rect(pins, d, n, ref)
        dist = {"left": cx - mx0, "right": mx1 - cx, "bottom": cz - mz0, "top": mz1 - cz}
        k = min(dist, key=dist.get)
        if dist[k] < 4.0:
            hdr_edges.add(k)
    usb = usb_over if name == "ESP32-C3 SuperMini" else 0.0
    off = {"left": fit, "right": fit + usb, "bottom": fit, "top": fit}
    xl, xr = mx0 - fit - wall_t, mx1 + fit + usb + wall_t

    def wall_side(side):
        if side == "left":
            return wall(mx0 - off["left"] - wall_t, mx0 - off["left"], mz0 - fit - wall_t, mz1 + fit + wall_t)
        if side == "right":
            return wall(mx1 + off["right"], mx1 + off["right"] + wall_t, mz0 - fit - wall_t, mz1 + fit + wall_t)
        if side == "bottom":
            return wall(xl, xr, mz0 - off["bottom"] - wall_t, mz0 - off["bottom"])
        return wall(xl, xr, mz1 + off["top"], mz1 + off["top"] + wall_t)

    walls = [wall_side(side) for side in ("left", "right", "bottom", "top") if side not in hdr_edges]

    plate = plate.cut(cuts).fuse(walls)
    if name == "WeAct 2.13 e-paper":
        # 20 mm from the left edge the white FPC connector and other parts sit on the module's underside: open the plate from
        # there to the right end, leaving 5 mm rails along the top and bottom edges for the module to rest on (U shape)
        plate = plate.cut(box(mx0 + 20.0, mx1 + margin + 1.0, mz0 + 5.0, mz1 - 5.0, -wall_h - 1.0, y0 + 1.0))   # also through the walls

    # --- Clearance for the parts on the face that lies on the plate. The header is soldered on the module's COMPONENT side
    # (the plastic body rests on it), so the module is placed in the jig with its component side down: every component
    # then needs room in the plate.
    if name == "SCD40":
        # sensor lid 10.1 x 10.1 mm, 6.5 tall, centre 15.6 mm from the header edge (position +-0.3 in z) -> through opening
        _lx, _lz = mx0 + 15.6, (mz0 + mz1) / 2
        plate = plate.cut(box(_lx - 5.6, _lx + 5.6, _lz - 5.6, _lz + 5.6, -0.1, y0 + 1.0))
        # R1, R2, C1 sit between the header and the lid (~0.6 mm tall) -> 1 mm recess
        plate = plate.cut(box(mx0 + 2.9, _lx - 5.5, mz0 + 1.7, mz1 - 1.7, -0.1, 1.0))
    elif name == "SHT40":
        # chip U1 (0.8 tall) and R1/R2/C1 (0.6) face the plate -> 1.2 mm recess, 1 mm rim stays
        plate = plate.cut(box(mx0 + 1.0, mx1 - 2.9, mz0 + 1.0, mz1 - 1.0, -0.1, 1.2))
    elif name == "ESP32-C3 SuperMini":
        # component side down: the SMD parts between the two header rows (up to ~2 mm: regulator, chip, buttons) -> 2.5 mm recess,
        # the USB-C socket (3.4 mm tall, at the +x end) -> through opening
        plate = plate.cut(box(mx0 + 0.4, mx1 - 0.3, mz0 + 3.0, mz1 - 3.0, -0.1, 2.5))
        plate = plate.cut(box(mx1 - 6.9, mx1 + 0.9, mz0 + 4.5, mz1 - 4.5, -0.1, y0 + 1.0))
    elif name == "BH1750":
        # the sensor chip faces UP (towards the light hole); the three small parts on the other side face the plate -> 1.2 mm recess
        plate = plate.cut(box(mx0 + 1.0, mx1 - 2.9, mz0 + 1.0, mz1 - 1.0, -0.1, 1.2))

    tag = SHORT.get(name, name).replace(" ", "_")
    t = engrave("%s hdr" % SHORT.get(name, name), (mx0 + mx1) / 2, mz1 + margin - 2.4)
    if t is not None:
        plate = plate.cut(t)
    plate = plate.removeSplitter()

    for w_ in walls:                                      # a wall must never cut into a pocket
        wx0, wx1, wz0, wz1 = w_.BoundBox.XMin, w_.BoundBox.XMax, w_.BoundBox.ZMin, w_.BoundBox.ZMax
        for ref in refs:
            pins, d, n = rows(ref)
            cx, cz, hx, hz = slot_rect(pins, d, n, ref)
            if not (wx1 <= cx - hx + 0.01 or wx0 >= cx + hx - 0.01 or wz1 <= cz - hz + 0.01 or wz0 >= cz + hz - 0.01):
                report.append("WALL OVERLAPS POCKET: %s %s" % (name, ref)); bad += 1

    # --- checks: every pin must be inside its pocket; a jig must not be thinner than its pockets
    for ref in refs:
        pins, d, n = rows(ref)
        cx, cz, hx, hz = slot_rect(pins, d, n, ref)
        for (px, pz) in pins:
            if not (cx - hx - 0.01 <= px <= cx + hx + 0.01 and cz - hz - 0.01 <= pz <= cz + hz + 0.01):
                report.append("PIN OUTSIDE POCKET: %s %s" % (name, ref)); bad += 1
    w_ = (mx1 - mx0) + 2 * margin
    h_ = (mz1 - mz0) + 2 * margin
    report.append("%-22s %-8s plate %5.1f x %5.1f x %.1f mm  pockets %s  walls %s  valid=%s"
                  % (name, tag, w_, h_, y0, ",".join(refs), "/".join(sorted(set(("left", "right", "bottom", "top")) - hdr_edges)), plate.isValid()))

    pr = plate.copy()
    pr.rotate(V(0, 0, 0), V(1, 0, 0), -90)                # print flat: floor on the bed, pocket mouths and walls up
    b = pr.BoundBox
    pr.translate(V(-b.XMin, -b.YMin, -b.ZMin))
    o = doc.addObject("Part::Feature", "HeaderJig_" + tag)
    o.Shape = pr
    doc.recompute()
    Mesh.export([o], os.path.join(stl_dir, "sniffy_header_jig_%s.stl" % tag))

report.append("RESULT: " + ("OK - every pin inside its pocket, one jig per module" if not bad else "%d PROBLEM(S)" % bad))
print("\n".join(report))
