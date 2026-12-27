#!/usr/bin/env python3
"""Sniffy soldering jig for the pin sockets - one 3D-printed part.

    cd hardware/freecad && /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd build_jig.py

How it works
------------
A flat plate with one rectangular pocket per socket, at that socket's exact position and orientation on the carrier PCB
(read from `hardware/pcb/sniffy-carrier/board_geometry.json`). Drop the sockets in with the pin face down and the pins
pointing up: the pockets are 8.5 mm deep, so every pin face ends up exactly on the plate's top surface. The PCB then rests
flat on that surface (aligned by two posts through its mounting holes) with all 42 socket pins already in their holes, and
the tails are soldered on the back in one go.

J7 and J10 are 2.54 mm *male* pin headers (body 2.5 mm, pins 2.9 mm); their pockets get a 6.0 mm pedestal so their pin face
also lands on the plate's top surface.

Coordinates: the PCB's front view (x right, z up, y = up in print); y = 0 is the plate's top surface, the plate hangs below.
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
FONT = os.path.join(here, "fonts", "DejaVuSans-Bold.ttf")

P = dict(
    socket_h=8.5,        # female socket body height (pin face to the far end) -> pocket depth
    hdr_h=2.5,           # male pin header body height (J7, J10)
    plate_floor=1.6,     # material under the pockets (the PCB is flat, so 1.6 mm is plenty)
    clr=0.25,            # pocket clearance per side
    body_w=2.5, hdr_w=2.5,          # header body thickness: 1 row 2.5 mm, 2 rows 5 mm (measured)
    end_f=1.7,                      # female socket: body extends 1.7 mm beyond the outermost pin centre (8-pin 21 mm, 5-pin 13.5, 4-pin 11)
    end_m=1.27,                     # male header: half a pitch beyond the end pin (body = n x 2.54)
    epd_w=5.0, epd_l=11.0,          # 2x4 female socket: 5.0 across the two rows, 11.0 along the four pins (measured)
    post_r=1.0, post_h=1.6, post_tip=0.7,   # alignment posts; total height = PCB thickness (1.6 mm), never above the board
    post_at=tuple(range(6)),    # an alignment post in every mounting hole of the PCB (indexes into GEO["holes"])
    eject_r=1.8,
    view="back",         # "back": the jig is laid out as seen from the side you solder on (the board's text side); "front": mirrored                # hole in each pocket floor, to push a socket out again
    margin=5.0,
    label_size=2.6, label_depth=0.3,
)
globals().update(P)
VIEW = os.environ.get("SNIFFY_JIG_VIEW", view)

FEMALE = {"J1": 8, "J2": 8, "J3": 4, "J4": 5, "J5": 5, "J9": 4}
MALE = {"J7": 4, "J10": 5}


def box(x0, x1, z0, z1, y0, y1):
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def cyl(x, z, r, y0, y1):
    return Part.makeCylinder(r, y1 - y0, V(x, y0, z), V(0, 1, 0))


def socket_slot(ref, n, male=False):
    """(cx, cz, hx, hz, pins) for a 1 x n socket in its own orientation"""
    x, z, d, _ = GEO["sockets"][ref]
    step, half_w = 2.54, (hdr_w if male else body_w) / 2 + clr
    half_l = (n - 1) * step / 2 + (end_m if male else end_f) + clr
    if d == "down":
        return x, z - step * (n - 1) / 2, half_w, half_l, [(x, z - step * i) for i in range(n)]
    if d == "left":
        return x - step * (n - 1) / 2, z, half_l, half_w, [(x - step * i, z) for i in range(n)]
    if d == "right":
        return x + step * (n - 1) / 2, z, half_l, half_w, [(x + step * i, z) for i in range(n)]
    raise ValueError(d)


def epd_slot():
    x0, z0 = GEO["epd_origin"]
    step = 2.54
    pins = [(x0 + dx, z0 - step * r) for dx in (0.0, -step) for r in range(4)]
    return x0 - step / 2, z0 - 1.5 * step, epd_w / 2 + clr, epd_l / 2 + clr, pins


slots = []      # (ref, cx, cz, hx, hz, depth, pins)
for ref, n in FEMALE.items():
    cx, cz, hx, hz, pins = socket_slot(ref, n)
    slots.append((ref, cx, cz, hx, hz, socket_h, pins))
cx, cz, hx, hz, pins = epd_slot()
slots.append(("J6", cx, cz, hx, hz, socket_h, pins))
for ref, n in MALE.items():
    cx, cz, hx, hz, pins = socket_slot(ref, n, male=True)
    slots.append((ref, cx, cz, hx, hz, socket_h - hdr_h, pins))

x_lo = min(s[1] - s[3] for s in slots) - margin
x_hi = max(s[1] + s[3] for s in slots) + margin
z_lo = min(s[2] - s[4] for s in slots) - margin
z_hi = max(s[2] + s[4] for s in slots) + margin
y_floor = socket_h + plate_floor
OPEN = [(-8.0, 12.0, 20.0, 38.0), (16.0, 40.0, 20.0, 48.0), (3.0, 18.0, 41.0, 51.0),
        (-44.0, -29.0, 17.0, 26.0), (-22.0, -13.0, 20.0, 27.0), (16.5, 41.2, 3.0, 16.0), (-38.5, -7.5, 46.2, 64.0)]   # the (16.5, 41.2, …) window stops 1.3 mm short of the post at (42.5, 12.0)   # below the radar, up to 1.4 mm before the BH1750 (J4) pocket   # windows in the plate (front view; mirrored with the rest)

plate = box(x_lo, x_hi, z_lo, z_hi, y_floor, 0.0)
report = []


def engrave(text, x, z, size=label_size, depth=label_depth, rot=0):
    """engraved text on the top surface (y = 0), rotated in the x-z plane"""
    wires = Part.makeWireString(text, FONT, size, 0)
    faces = [Part.Face(w) for ch in wires for w in ch]
    if not faces:
        return None
    bb = faces[0].BoundBox
    for f_ in faces[1:]:
        bb.add(f_.BoundBox)
    cx, cz = (bb.XMin + bb.XMax) / 2, (bb.YMin + bb.YMax) / 2
    solids = []
    for f_ in faces:
        g = f_.copy()
        g.translate(V(-cx, -cz, 0))
        g.rotate(V(0, 0, 0), V(0, 0, 1), rot)
        g.rotate(V(0, 0, 0), V(1, 0, 0), 90)          # XY -> XZ
        g.translate(V(x, 0, z))
        solids.append(g.extrude(V(0, depth + 0.01, 0)))
    return solids[0].multiFuse(solids[1:]) if len(solids) > 1 else solids[0]


cuts, labels = [], []
for ref, cx, cz, hx, hz, depth, pins in slots:
    cuts.append(box(cx - hx, cx + hx, cz - hz, cz + hz, -0.1, depth))                 # the pocket, cut down from the top face
    if depth >= socket_h - 0.01:                                                      # eject hole through the floor
        cuts.append(cyl(cx, cz, eject_r, y_floor - 0.1, y_floor + 0.1))
    else:                                                                             # pedestal: a blind hole from below, to push the header out
        cuts.append(cyl(cx, cz, eject_r, depth + 0.1, y_floor + 0.1))
    # pin-1 marker: a dot *beside* the pocket at the pin-1 end, offset perpendicular to the row (outside the pocket)
    px, pz = pins[0]
    if abs(px - cx) > 0.1:                                  # row runs along x -> dot above or below the pocket
        dz = (hz + 1.6) * (1 if pz >= cz else -1)
        cuts.append(cyl(px, cz + dz, 0.6, -0.1, 0.6))
    else:                                                   # row runs along z -> dot left or right of the pocket
        dx = (hx + 1.6) * (1 if px >= cx else -1)
        cuts.append(cyl(cx + dx, pz, 0.6, -0.1, 0.6))

for (x0, x1, z0, z1) in OPEN:
    cuts.append(box(x0, x1, z0, z1, -0.1, y_floor + 1.0))
plate = plate.cut(cuts)

# alignment posts through two mounting holes (tapered tip, so the PCB slides on)
for idx in post_at:
    px_, pz_ = GEO["holes"][idx]
    plate = plate.fuse(Part.makeCylinder(post_r, post_h - post_tip, V(px_, 0.0, pz_), V(0, -1, 0)))
    plate = plate.fuse(Part.makeCone(post_r - 0.45, post_r, post_tip, V(px_, -post_h, pz_), V(0, 1, 0)))

# two scallops on the long edges, to get a finger under the PCB
for sz in (z_lo, z_hi):
    plate = plate.cut(cyl((x_lo + x_hi) / 2, sz, 8.0, -0.1, 2.0))
plate = plate.removeSplitter()

if VIEW == "back":
    plate = plate.mirror(V(0, 0, 0), V(1, 0, 0))          # the board is laid on the jig with its back (text) side up

# one marking only: which PCB this jig is for (engraved after the mirror, so it reads from above)
VER_X, VER_Z, VER_TXT, VER_SIZE = 22.0, (z_hi - 1.9), "v1.0 Sniffy pcb", 2.4
_ver = engrave(VER_TXT, -VER_X, VER_Z, size=VER_SIZE)
if _ver is not None:
    plate = plate.cut(_ver)

# ----------------------------------------------------------------------------- checks
bad = 0
for ref, cx, cz, hx, hz, depth, pins in slots:
    for (px, pz) in pins:                                   # every pin must be inside its pocket
        if not (cx - hx - 0.01 <= px <= cx + hx + 0.01 and cz - hz - 0.01 <= pz <= cz + hz + 0.01):
            report.append("PIN OUTSIDE POCKET: %s at (%.2f, %.2f)" % (ref, px, pz)); bad += 1
for i in range(len(slots)):
    for j in range(i + 1, len(slots)):
        a, b = slots[i], slots[j]
        if (abs(a[1] - b[1]) < a[3] + b[3] + 1.0) and (abs(a[2] - b[2]) < a[4] + b[4] + 1.0):
            report.append("POCKETS TOO CLOSE: %s and %s" % (a[0], b[0])); bad += 1
for (x0, x1, z0, z1) in OPEN:
    for ref, cx, cz, hx, hz, depth, pins in slots:
        if not (x1 < cx - hx - 0.8 or x0 > cx + hx + 0.8 or z1 < cz - hz - 0.8 or z0 > cz + hz + 0.8):
            report.append("OPENING %s touches pocket %s" % ((x0, x1, z0, z1), ref)); bad += 1
    for idx in post_at:
        px_, pz_ = GEO["holes"][idx]
        if x0 - 1.0 < px_ < x1 + 1.0 and z0 - 1.0 < pz_ < z1 + 1.0:
            report.append("OPENING %s touches post %d" % ((x0, x1, z0, z1), idx)); bad += 1
for (x0, x1, z0, z1) in OPEN:                                   # a window may not touch the version text either
    if not (x1 < VER_X - 30 or x0 > VER_X + 30 or z1 < VER_Z - 4 or z0 > VER_Z + 4):
        report.append("OPENING %s touches the version text" % ((x0, x1, z0, z1),)); bad += 1
for idx in post_at:
    px_, pz_ = GEO["holes"][idx]
    for ref, cx, cz, hx, hz, depth, pins in slots:
        if abs(px_ - cx) < hx + post_r + 0.5 and abs(pz_ - cz) < hz + post_r + 0.5:
            report.append("POST %d touches pocket %s" % (idx, ref)); bad += 1
report.append("JIG %.1f x %.1f x %.1f mm, %d pockets (%.0f pins), plate %.1f thick, pockets %.1f deep"
              % (x_hi - x_lo, z_hi - z_lo, y_floor, len(slots), sum(len(s[6]) for s in slots), y_floor, socket_h))
report.append("Pockets: " + ", ".join("%s %dx%.1f" % (s[0], s[3] * 2, s[4] * 2) for s in slots))
report.append("Alignment posts: " + ", ".join("(%.1f, %.1f)" % tuple(GEO["holes"][i]) for i in post_at))
report.append("Marking: '%s' at (%.1f, %.1f), size %.1f" % (VER_TXT, -VER_X, VER_Z, VER_SIZE))
report.append("RESULT: " + ("OK - all pins inside their pockets, pockets and posts clear" if not bad else "%d PROBLEM(S)" % bad))

stl_dir = os.path.abspath(os.path.join(here, "..", "stl"))
os.makedirs(stl_dir, exist_ok=True)
doc = App.newDocument("SniffyJig")
pr = plate.copy()
pr.rotate(V(0, 0, 0), V(1, 0, 0), -90)                      # print orientation: plate flat on the bed, posts up
_b = pr.BoundBox
pr.translate(V(-(_b.XMin + _b.XMax) / 2, -(_b.YMin + _b.YMax) / 2, -_b.ZMin))
o = doc.addObject("Part::Feature", "SolderJig")
o.Shape = pr
doc.recompute()
Mesh.export([o], os.path.join(stl_dir, "sniffy_solder_jig.stl"))
bb = pr.BoundBox
report.append("STL sniffy_solder_jig   bbox %.1f x %.1f x %.1f mm   valid=%s"
              % (bb.XLength, bb.YLength, bb.ZLength, plate.isValid()))
print("\n".join(report))
