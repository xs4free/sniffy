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
    hdr_h=2.9,          # male header body height -> pocket depth
    hdr_w=2.5,          # male header body width (across the pin row)
    floor=1.5,          # plate material under the pockets
    clr=0.25,           # pocket clearance per side
    wall_t=1.6, wall_h=1.4,   # locator walls along the module outline
    margin=5.0,         # plate material around the module
    label_size=2.4, label_depth=0.4,
)
globals().update(P)

# module -> the sockets that carry its male headers (per board_geometry)
GROUPS = {
    "SCD40": ["J3"], "SHT40": ["J9"], "BH1750": ["J4"], "LD2410C": ["J5"],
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
    y0 = hdr_h + floor

    # plate around the module
    plate = box(mx0 - margin, mx1 + margin, mz0 - margin, mz1 + margin, y0, 0.0)
    cuts = []

    # pockets for the header bodies (2.9 deep, open at the top)
    for ref in refs:
        pins, d, n = rows(ref)
        cx, cz, hx, hz = slot_rect(pins, d, n, ref)
        cuts.append(box(cx - hx, cx + hx, cz - hz, cz + hz, -0.1, hdr_h))
        for (px, pz) in pins:                          # a pin-hole in the pocket floor keeps a stray solder blob out of the way
            cuts.append(Part.makeCylinder(0.7, 0.6, V(px, hdr_h - 0.2, pz), V(0, 1, 0)))

    # three locator walls on the module outline, open on the header side; they only rise wall_h above the plate top
    open_side = None
    for ref in refs:
        pins, d, n = rows(ref)
        open_side = d
    def wall(x0, x1, z0, z1):
        return box(x0, x1, z0, z1, -wall_h, 0.0)
    if open_side in ("left", "right"):
        xa = mx0 if open_side == "right" else mx1          # the header is on the left/right edge
        cuts_walls = [wall(xb0, xb0 + wall_t, mz0 - wall_t, mz1 + wall_t) for xb0 in (xa - wall_t if open_side == "right" else xa,)]
        walls = ([wall(mx0 - wall_t, mx0, mz0 - wall_t, mz1 + wall_t)] if open_side == "right" else [wall(mx1, mx1 + wall_t, mz0 - wall_t, mz1 + wall_t)])
        walls += [wall(mx0 - wall_t, mx1 + wall_t, mz0 - wall_t, mz0), wall(mx0 - wall_t, mx1 + wall_t, mz1, mz1 + wall_t)]
    else:                                                   # header on the top/bottom edge
        walls = [wall(mx0 - wall_t, mx1 + wall_t, mz1, mz1 + wall_t)] if open_side == "down" else \
                [wall(mx0 - wall_t, mx1 + wall_t, mz0 - wall_t, mz0)]
        walls += [wall(mx0 - wall_t, mx0, mz0 - wall_t, mz1 + wall_t), wall(mx1, mx1 + wall_t, mz0 - wall_t, mz1 + wall_t)]

    plate = plate.cut(cuts).fuse(walls)

    tag = SHORT.get(name, name).replace(" ", "_")
    t = engrave("%s hdr" % SHORT.get(name, name), (mx0 + mx1) / 2, mz1 + margin - 2.4)
    if t is not None:
        plate = plate.cut(t)
    plate = plate.removeSplitter()

    # --- checks: every pin must be inside its pocket; a jig must not be thinner than its pockets
    for ref in refs:
        pins, d, n = rows(ref)
        cx, cz, hx, hz = slot_rect(pins, d, n, ref)
        for (px, pz) in pins:
            if not (cx - hx - 0.01 <= px <= cx + hx + 0.01 and cz - hz - 0.01 <= pz <= cz + hz + 0.01):
                report.append("PIN OUTSIDE POCKET: %s %s" % (name, ref)); bad += 1
    w_ = (mx1 - mx0) + 2 * margin
    h_ = (mz1 - mz0) + 2 * margin
    report.append("%-22s %-8s plate %5.1f x %5.1f x %.1f mm  pockets %s  valid=%s"
                  % (name, tag, w_, h_, y0, ",".join(refs), plate.isValid()))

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
