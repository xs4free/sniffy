# Sniffy housing v0.1 – parametric FreeCAD model (run headless, see README.md in this folder)
#
#   cd hardware/freecad && /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd build_housing.py
#
# Coordinates (body frame): X = width (centred on 0), Y = depth (0 = FRONT face, +Y = towards the back),
# Z = height (0 = bottom). Units: mm.
#
# Layout (front view, top -> bottom):   "forehead" strip : LD2410 radar + BH1750 + ESP32-C3 (hot parts)
#                                       display pocket   : WeAct 2.9" e-paper
#                                       bottom chamber   : SCD40 (coolest spot, fresh air enters here)
# Airflow: intake slots rear-bottom + bottom face -> past SCD40 -> up behind display -> top slots.
#
# ALL COMPONENT DIMENSIONS ARE ASSUMPTIONS until measured with calipers (see docs/enclosure.md).
import os
import sys

import FreeCAD as App
import Part
import Mesh
from FreeCAD import Vector as V

# ----------------------------------------------------------------------------- parameters
P = dict(
    # housing
    W=96.0, H=88.0, D=29.0,          # outer size
    Ds=27.0,                         # depth of the front shell (back cover occupies Ds..D)
    wall=2.4, t_front=2.0, t_back=2.0,
    R=6.0, R_edge=1.5,               # corner radius (around Y), front/back edge radius
    # display (WeAct 2.9", ASSUMED = Waveshare 2.9" panel outline)
    panel_w=79.0, panel_h=36.7, panel_t=1.05, pocket_clear=0.25,
    act_w=66.9, act_h=29.06, act_off_x=0.0, act_off_y=0.0, win_margin=0.5,
    disp_top_gap=24.0,               # from outer top to the top of the display pocket
    # forehead strip
    strip_zc_from_top=12.0,          # centre of strip below outer top
    radar_x=-28.0, radar_w=22.0, radar_h=16.0, radar_skin=1.2,   # LD2410 PCB, thin plastic skin in front
    bh_x=-3.0, bh_w=18.5, bh_h=13.9, bh_win_d=5.0, bh_skin=0.5,   # BH1750 GY-302 board + light window
    esp_x=30.0, esp_w=18.0, esp_l=22.52, esp_t=1.0, esp_top=3.2,  # ESP32-C3 SuperMini, USB-C towards the back
    # SCD40 breakout (ASSUMED 26 x 18), horizontal on 4 posts in the bottom chamber
    scd_w=26.0, scd_l=18.0, scd_t=1.6, scd_post=4.0, scd_chip=6.5,
    # vents
    slot=1.6, slot_pitch=3.6,
    # snap fit
    tongue_len=10.0, tongue_h=24.0, tongue_t=1.6, bump=0.8,
    # tilt stand
    pivot_z=47.0, pivot_y=10.0, gap_bottom=5.0, arm_preload=1.0, pin_r=2.5, pin_len=4.5, hole_clear=0.3,
    arm_t=3.2, arm_w=16.0, base_d=96.0, base_t=6.0, stud_r=5.0,
)
globals().update(P)

# ----------------------------------------------------------------------------- helpers
def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))

def cyl_x(y, z, r, x0, x1):
    return Part.makeCylinder(r, x1 - x0, V(x0, y, z), V(1, 0, 0))

def cyl_y(x, z, r, y0, y1):
    return Part.makeCylinder(r, y1 - y0, V(x, y0, z), V(0, 1, 0))

def cyl_z(x, y, r, z0, z1):
    return Part.makeCylinder(r, z1 - z0, V(x, y, z0), V(0, 0, 1))

def fillet_y(shape, r):
    es = []
    for e in shape.Edges:
        a, b = e.Vertexes[0].Point, e.Vertexes[-1].Point
        if abs(a.y - b.y) > 1e-6 and abs(a.x - b.x) < 1e-6 and abs(a.z - b.z) < 1e-6:
            es.append(e)
    return shape.makeFillet(r, es)

def fillet_face_edges(shape, y, r):
    es = [e for e in shape.Edges if all(abs(v.Point.y - y) < 1e-6 for v in e.Vertexes)]
    return shape.makeFillet(r, es)

def fuse_all(base, parts):
    for p in parts:
        base = base.fuse(p)
    return base

def cut_all(base, parts):
    for p in parts:
        base = base.cut(p)
    return base

def corner_brackets(cx, cz, w, h, leg, th, y0, y1):
    out = []
    for sx in (-1, 1):
        for sz in (-1, 1):
            ex, ez = cx + sx * w / 2, cz + sz * h / 2
            xa, xb = sorted((ex + sx * th, ex - sx * leg))
            za, zb = sorted((ez, ez + sz * th))
            out.append(box(xa, xb, y0, y1, za, zb))
            xa, xb = sorted((ex, ex + sx * th))
            za, zb = sorted((ez + sz * th, ez - sz * leg))
            out.append(box(xa, xb, y0, y1, za, zb))
    return out

def prism_xy(pts, z0, z1):
    wire = Part.makePolygon([V(x, y, z0) for x, y in pts] + [V(pts[0][0], pts[0][1], z0)])
    return Part.Face(wire).extrude(V(0, 0, z1 - z0))

def outline(y0, y1, edge_y):
    s = fillet_y(box(-W / 2, W / 2, y0, y1, 0, H), R)
    return fillet_face_edges(s, edge_y, R_edge)

# ----------------------------------------------------------------------------- derived values
pocket_w, pocket_h = panel_w + 2 * pocket_clear, panel_h + 2 * pocket_clear
disp_zc = H - disp_top_gap - pocket_h / 2
strip_zc = H - strip_zc_from_top
esp_zb = H - wall - 4.4          # board centre plane: leaves ~0.9 mm above the USB connector
esp_y1 = Ds - 0.2
esp_y0 = esp_y1 - esp_l
usb_zc = esp_zb + esp_t / 2 + 1.6

# ----------------------------------------------------------------------------- FRONT SHELL
outer = outline(0, Ds, 0)
inner = fillet_y(box(-W / 2 + wall, W / 2 - wall, t_front, Ds + 1, wall, H - wall), R - wall)
shell = outer.cut(inner)

ribs = []
# display pocket: corner brackets (leave the flex-cable side open)
ribs += corner_brackets(0, disp_zc, pocket_w, pocket_h, 10, 1.2, t_front - 0.05, t_front + 2.2)
# radar and light-sensor boards
ribs += corner_brackets(radar_x, strip_zc, radar_w + 0.4, radar_h + 0.4, 5, 1.2, t_front - 0.05, t_front + 5.0)
ribs += corner_brackets(bh_x, strip_zc, bh_w + 0.4, bh_h + 0.4, 4, 1.2, t_front - 0.05, t_front + 4.0)
# ESP32-C3 card guides hanging from the top wall (board slides in from the back, USB towards the back)
for s in (-1, 1):
    xin = esp_x + s * (esp_w / 2 - 0.8)
    xa, xb = sorted((xin, xin + s * 3.0))
    ribs.append(box(xa, xb, t_front - 0.05, Ds, esp_zb - esp_t / 2 - 0.2 - 1.2, H - wall + 0.05))
# SCD40 posts (outside the board edges, board lies flat, chip up, air passes above and below).
# -X side: rigid hooks (board is tilted in under them); +X side: thin flexing snap posts.
scd_zb = wall + scd_post
scd_y0 = 3.5
scd_top = scd_zb + scd_t
for sx, thick, ytab in ((-1, 3.0, 4.0), (1, 1.2, 6.0)):
    xin = sx * (scd_w / 2 + 0.2)                      # post inner face (0.2 mm clearance to the board)
    for yy in (scd_y0 + 1.0, scd_y0 + scd_l - 1.0 - ytab):
        xa, xb = sorted((xin, xin + sx * thick))
        ribs.append(box(xa, xb, yy, yy + ytab, wall - 0.05, scd_top + 1.0))
        la, lb = sorted((xin, xin - sx * 0.7))        # lip overhangs the board edge by 0.7 mm
        ribs.append(box(la, lb, yy, yy + ytab, scd_top + 0.2, scd_top + 1.0))
# pivot bosses
for s in (-1, 1):
    xi = s * (W / 2 - wall)
    xa, xb = sorted((xi + s * 0.05, xi - s * 4.0))
    ribs.append(box(xa, xb, pivot_y - 5.0, pivot_y + 5.0, pivot_z - 5.0, pivot_z + 5.0))
shell = fuse_all(shell, ribs)

cuts = []
# display window (active area + margin)
cuts.append(box(act_off_x - (act_w + 2 * win_margin) / 2, act_off_x + (act_w + 2 * win_margin) / 2,
                -1, t_front + 0.6,
                disp_zc + act_off_y - (act_h + 2 * win_margin) / 2, disp_zc + act_off_y + (act_h + 2 * win_margin) / 2))
# radar thin skin: recess from the inside leaving radar_skin of plastic
cuts.append(box(radar_x - 10, radar_x + 10, radar_skin, t_front + 0.6, strip_zc - 7, strip_zc + 7))
# light window: blind pocket from inside, leaves bh_skin of (translucent white) plastic
cuts.append(cyl_y(bh_x, strip_zc, bh_win_d / 2, bh_skin, t_front + 0.6))
# top outlet slots (above radar/BH1750 side, away from the ESP guides)
for i in range(4):
    y0 = 8 + i * slot_pitch
    cuts.append(box(-40, 14, y0, y0 + slot, H - wall - 0.1, H + 0.1))
# bottom intake slots, two groups left/right of the SCD40 posts
for i in range(5):
    y0 = 5 + i * slot_pitch
    cuts.append(box(-38, -19, y0, y0 + slot, -0.1, wall + 0.1))
    cuts.append(box(19, 38, y0, y0 + slot, -0.1, wall + 0.1))
# ESP guide grooves: the board edge enters each block from its inner face (block = lip above/below)
for s in (-1, 1):
    xin = esp_x + s * (esp_w / 2 - 0.8)
    edge = esp_x + s * (esp_w / 2 + 0.4)
    xa, xb = sorted((xin, edge))
    cuts.append(box(xa, xb, t_front, Ds + 1, esp_zb - esp_t / 2 - 0.2, esp_zb + esp_t / 2 + 0.2))
# snap grooves for the cover tongues (blind, from the inside, keeps the outside smooth)
for s in (-1, 1):
    xi = s * (W / 2 - wall)
    xa, xb = sorted((xi, xi + s * 0.9))
    cuts.append(box(xa, xb, Ds - tongue_len - 0.3, Ds - tongue_len + 2.7,
                    H / 2 - tongue_h / 2 - 0.5, H / 2 + tongue_h / 2 + 0.5))
# pivot holes (blind, from the outside)
for s in (-1, 1):
    xo = s * (W / 2)
    xa, xb = sorted((xo + s * 0.1, xo - s * (wall + 3.0)))
    cuts.append(cyl_x(pivot_y, pivot_z, pin_r + hole_clear, xa, xb))
shell = cut_all(shell, cuts).removeSplitter()

# ----------------------------------------------------------------------------- BACK COVER
cover = outline(Ds, D, D)
lips = [box(-20, 10, Ds - 3, Ds + 0.05, H - wall - 0.2 - 1.2, H - wall - 0.2),
        box(-20, 20, Ds - 3, Ds + 0.05, wall + 0.2, wall + 0.2 + 1.2)]
tongue_parts = []
for s in (-1, 1):
    xo = s * (W / 2 - wall - 0.2)
    xa, xb = sorted((xo, xo - s * tongue_t))
    tongue_parts.append(box(xa, xb, Ds - tongue_len, Ds + 0.05, H / 2 - tongue_h / 2, H / 2 + tongue_h / 2))
    ytip = Ds - tongue_len
    pts = [(xo, ytip), (xo + s * bump, ytip + 1.4), (xo + s * bump, ytip + 2.2), (xo, ytip + 2.2)]
    tongue_parts.append(prism_xy(pts, H / 2 - tongue_h / 2, H / 2 + tongue_h / 2))
cover = fuse_all(cover, lips + tongue_parts)
ccuts = []
for i in range(5):      # intake slots
    z0 = 5 + i * slot_pitch
    ccuts.append(box(-36, 36, Ds - 0.1, D + 0.1, z0, z0 + slot))
# cable exit: lets the USB-C plug reach the ESP32 connector
ccuts.append(box(esp_x - 7, esp_x + 7, Ds - 0.1, D + 0.1, usb_zc - 4, usb_zc + 4))
cover = cut_all(cover, ccuts).removeSplitter()

# ----------------------------------------------------------------------------- STAND (yoke + swivel base)
def make_yoke(arm_in):
    yoke_parts = [box(-arm_in - arm_t, arm_in + arm_t, pivot_y - arm_w / 2, pivot_y + arm_w / 2, -5, 0)]
    for s in (-1, 1):
        xa, xb = sorted((s * arm_in, s * (arm_in + arm_t)))
        yoke_parts.append(box(xa, xb, pivot_y - arm_w / 2, pivot_y + arm_w / 2, -0.05, pz))
        yoke_parts.append(cyl_x(pivot_y, pz, arm_w / 2, xa, xb))
        pa, pb = sorted((s * arm_in, s * (arm_in - pin_len)))
        yoke_parts.append(cyl_x(pivot_y, pz, pin_r, pa, pb))
        # lead-in cone on the pin tip
        tip0 = s * (arm_in - pin_len)
        cone = Part.makeCone(pin_r, pin_r - 0.7, 0.8, V(tip0, pivot_y, pz), V(-s, 0, 0))
        yoke_parts.append(cone)
    stud = cyl_z(0, pivot_y, stud_r, stud_bot, -4.95)
    barb = Part.makeCone(stud_r, stud_r + 1.0, 1.4, V(0, pivot_y, stud_bot + 1.4), V(0, 0, -1))
    yoke = fuse_all(yoke_parts[0], yoke_parts[1:] + [stud, barb])
    yoke = yoke.cut(box(-0.8, 0.8, pivot_y - 7, pivot_y + 7, stud_bot - 0.1, -8.0))
    yoke = yoke.cut(box(-7, 7, pivot_y - 0.8, pivot_y + 0.8, stud_bot - 0.1, -8.0)).removeSplitter()
    return yoke


pz = gap_bottom + pivot_z                       # pivot height above the yoke plate top (z = 0)
stud_bot = -5 - base_t + 0.4                     # barb tip sits 0.4 above the base bottom
yoke = make_yoke(W / 2 - arm_preload)           # printed: arms press on the body with arm_preload per side (tilt friction)
yoke_nom = make_yoke(W / 2 + 0.3)               # nominal, used for fit/tilt checks

base = cyl_z(0, pivot_y, base_d / 2, -5 - base_t, -5)
base = base.makeFillet(1.5, [e for e in base.Edges if e.Curve.__class__.__name__ == "Circle"])
base = base.cut(cyl_z(0, pivot_y, stud_r + 0.3, -5 - base_t - 0.1, -4.9))
base = base.cut(cyl_z(0, pivot_y, 7.0, -5 - base_t - 0.1, -5 - base_t + 2.5)).removeSplitter()

# ----------------------------------------------------------------------------- MOCK-UPS (fit check only)
mock = {
    "panel": box(-panel_w / 2, panel_w / 2, t_front, t_front + panel_t, disp_zc - panel_h / 2, disp_zc + panel_h / 2),
    "radar": box(radar_x - radar_w / 2, radar_x + radar_w / 2, t_front, t_front + 5.0, strip_zc - radar_h / 2, strip_zc + radar_h / 2),
    "bh1750": box(bh_x - bh_w / 2, bh_x + bh_w / 2, t_front, t_front + 4.0, strip_zc - bh_h / 2, strip_zc + bh_h / 2),
    "esp32c3": fuse_all(box(esp_x - esp_w / 2, esp_x + esp_w / 2, esp_y0, esp_y1, esp_zb - esp_t / 2, esp_zb + esp_t / 2),
                        [box(esp_x - 8.0, esp_x + 8.0, esp_y0, esp_y1, esp_zb + esp_t / 2, esp_zb + esp_t / 2 + esp_top)]),  # parts on top ~16 mm wide
    "scd40": fuse_all(box(-scd_w / 2, scd_w / 2, scd_y0, scd_y0 + scd_l, scd_zb, scd_zb + scd_t),
                      [box(-5, 5, scd_y0 + scd_l / 2 - 5, scd_y0 + scd_l / 2 + 5, scd_zb + scd_t, scd_zb + scd_t + scd_chip)]),
}

# ----------------------------------------------------------------------------- checks
report = []
for n, s in (("shell", shell), ("cover", cover), ("yoke", yoke), ("base", base)):
    report.append("%-6s valid=%s solids=%d volume=%.1f mm3 (~%.1f g PLA)" % (n, s.isValid(), len(s.Solids), s.Volume, s.Volume * 1.24e-3))

def overlap(a, b):
    return a.common(b).Volume

# components vs. housing parts (all should be ~0)
for n, m in mock.items():
    for pn, part in (("shell", shell), ("cover", cover)):
        v = overlap(m, part)
        report.append("INTERFERENCE %-8s x %-5s = %.3f mm3 %s" % (n, pn, v, "OK" if v < 0.5 else "<-- CHECK"))
pairs = list(mock.items())
for i in range(len(pairs)):
    for j in range(i + 1, len(pairs)):
        v = overlap(pairs[i][1], pairs[j][1])
        if v > 0.5:
            report.append("INTERFERENCE %s x %s = %.3f mm3 <-- CHECK" % (pairs[i][0], pairs[j][0], v))
# cover vs shell (assembled), and stand vs body (body lifted by gap_bottom)
report.append("INTERFERENCE cover x shell = %.3f mm3" % overlap(cover, shell))
body_lift = V(0, 0, gap_bottom)
shell_up, cover_up = shell.copy(), cover.copy()
shell_up.translate(body_lift)
cover_up.translate(body_lift)
for n, s in (("yoke", yoke_nom), ("base", base)):
    for pn, part in (("shell", shell_up), ("cover", cover_up)):
        v = overlap(s, part)
        report.append("INTERFERENCE %-5s x %-5s = %.3f mm3 %s" % (n, pn, v, "OK" if v < 0.5 else "<-- CHECK"))

# tilt sweep: rotate the body about the pivot axis (parallel to X) and look for contact with plate/base
standing = yoke_nom.fuse(base)
body = shell_up.fuse(cover_up)
free = []
for ang in range(-40, 41, 5):
    b = body.copy()
    b.rotate(V(0, pivot_y, gap_bottom + pivot_z), V(1, 0, 0), ang)
    ok = b.common(standing).Volume < 0.5
    free.append((ang, ok))
good = [a for a, ok in free if ok]
report.append("TILT clear angles (deg, + = top tilts back): %s" % ", ".join(
    "%d%s" % (a, "" if ok else "x") for a, ok in free))
report.append("TILT usable range: %d .. %d deg" % (min(good), max(good)))

# ----------------------------------------------------------------------------- wiring check (dupont)
# ASSUMPTIONS (worst case = straight 2.54 mm headers + female dupont connectors, v1 wiring):
#   header plastic 2.5 mm, female dupont housing 14 mm long x 2.54 sq per pin, wires need ~6 mm more to bend.
HDR, DUP, BEND = 2.5, 14.0, 6.0
def conn(n, axis, sign, x, y, z, along):
    """connector stack standing on a PCB surface at (x,y,z); axis/sign = direction it points; 'along' = row axis"""
    L = HDR + DUP
    pw = n * 2.54
    dims = {"x": 2.54, "y": 2.54, "z": 2.54}
    dims[along] = pw
    dims[axis] = L
    c = {"x": x, "y": y, "z": z}
    lo = {k: c[k] - dims[k] / 2 for k in dims}
    lo[axis] = c[axis] if sign > 0 else c[axis] - L
    hard = box(lo["x"], lo["x"] + dims["x"], lo["y"], lo["y"] + dims["y"], lo["z"], lo["z"] + dims["z"])
    d2 = dict(dims); d2[axis] = L + BEND
    lo2 = dict(lo)
    if sign < 0:
        lo2[axis] = c[axis] - L - BEND
    soft = box(lo2["x"], lo2["x"] + d2["x"], lo2["y"], lo2["y"] + d2["y"], lo2["z"], lo2["z"] + d2["z"])
    return hard, soft

wires = {}
# radar: 5-pin header at the left short edge, pointing to the back (+Y) from the PCB back face (y=3)
wires["radar"] = conn(5, "y", +1, radar_x - radar_w / 2 + 2.0, 3.0, strip_zc, "z")
# BH1750: 5-pin header, same idea
wires["bh1750"] = conn(5, "y", +1, bh_x + bh_w / 2 - 2.0, 3.6, strip_zc, "z")
# ESP32-C3: 2 x 8 header on the underside of both long edges (pointing down)
# (the ESP32 does NOT get headers/dupont: straight dupont stacks hang 16.5 mm below the board and clash with the
#  card guides and the display area -> wires are soldered directly to the SuperMini pads)
# SCD40: 4-pin header at the +X end of the board, pointing up from the chip side (best case)
wires["scd40"] = conn(4, "z", +1, scd_w / 2 - 2.0, scd_y0 + scd_l / 2, scd_zb + scd_t, "y")

report.append("--- WIRING (worst case: straight headers + dupont) ---")
all_mocks = list(mock.items())
for n, (hard, soft) in wires.items():
    clash = []
    for pn, part in (("shell", shell), ("cover", cover)):
        h = overlap(hard, part); sft = overlap(soft, part)
        if h > 0.5: clash.append("%s HARD %.0f mm3" % (pn, h))
        elif sft > 0.5: clash.append("%s wire-bend zone %.0f mm3" % (pn, sft))
    for mn, m in all_mocks:
        if overlap(hard, m) > 0.5 and not (n.startswith(mn) or mn.startswith(n[:3])):
            clash.append("collides with %s" % mn)
    report.append("%-8s connector top at %.1f; %s" % (n, hard.BoundBox.ZMax if n.startswith(("esp", "scd")) else hard.BoundBox.YMax,
                                                       "; ".join(clash) if clash else "OK"))

def cm(sh):
    return sh.Solids[0].CenterOfMass

# ----------------------------------------------------------------------------- stability check
# masses (g) ASSUMED: parts = real volume * 1.24 g/cm3 (PLA, ~15% infill makes this pessimistic), electronics typical
rho = 1.24e-3
items = [(shell.Volume * rho, cm(shell)), (cover.Volume * rho, cm(cover))]
for n, g in (("panel", 14.0), ("radar", 4.0), ("bh1750", 2.0), ("esp32c3", 3.0), ("scd40", 3.0)):
    items.append((g, cm(mock[n])))
items.append((8.0, V(0, 14, H / 2)))                  # wiring, spread roughly mid-body
mb = sum(m for m, _ in items)
com = V(sum(m * c.x for m, c in items) / mb, sum(m * c.y for m, c in items) / mb, sum(m * c.z for m, c in items) / mb)
piv_z_body, dz, dy = pivot_z, com.z - pivot_z, com.y - pivot_y
import math
report.append("--- STABILITY ---")
report.append("body mass ~%.0f g, COM at y=%.1f z=%.1f (body frame); pivot at y=%.1f z=%.1f -> COM is %.1f mm ABOVE / %.1f mm behind the pivot"
              % (mb, com.y, com.z, pivot_y, pivot_z, dz, dy))
g = 9.81e-3  # N per gram
for ang in (10, 20, 30, 40):
    a = math.radians(ang)
    arm = abs(dz * math.sin(a) + dy * math.cos(a)) if True else 0
    torque = mb * g * (dz * math.sin(a) - dy * (1 - math.cos(a)))
    report.append("  tilt %2d deg: weight torque about pivot = %.1f N*mm" % (ang, torque))
# friction available now: pins have radial clearance (hole_clear) and the arms do not preload the body
E_petg = 2000.0                                   # MPa, rough
I_arm = arm_w * arm_t ** 3 / 12.0
F_pre = 3 * E_petg * I_arm * arm_preload / (pz ** 3)  # N per arm (cantilever, root at the plate)
fric = 2 * 0.35 * F_pre * (arm_w / 3.0)                # N*mm, two contact faces, mu~0.35
eps_inst = 3 * arm_t * (pin_len + arm_preload) / (2 * pz ** 2)
report.append("arm preload %.2f mm/side -> ~%.1f N per arm, friction torque ~%.1f N*mm; strain while snapping the body in ~%.1f %% (PETG ok < ~3 %%)"
              % (arm_preload, F_pre, fric, eps_inst * 100))
need = mb * g * (abs(dz) * math.sin(math.radians(40)) + abs(dy))
report.append("friction torque needed to hold 40 deg: ~%.1f N*mm  -> margin x%.1f" % (need, fric / max(need, 1e-6)))
# tipping of the whole stand: support circle = base disc around (0, pivot_y). stand COM (yoke+base) is low, add it.
stand = [(yoke.Volume * rho, cm(yoke)), (base.Volume * rho, cm(base))]
ms = sum(m for m, _ in stand)
tot_m = mb + ms
lift = gap_bottom + 0.0
for ang in (0, 20, 40, -40):
    a = math.radians(ang)
    # body COM relative to pivot rotates about X; positive angle = top tilts back (+Y)
    ry = dy * math.cos(a) - dz * math.sin(a) * -1
    ry = dy * math.cos(a) + dz * math.sin(a)
    comy = pivot_y + ry
    tot_y = (mb * comy + sum(m * c.y for m, c in stand)) / tot_m
    report.append("  tilt %+3d deg: combined COM is %.1f mm from the base centre (base radius %.0f) -> %s"
                  % (ang, abs(tot_y - pivot_y), base_d / 2, "stable" if abs(tot_y - pivot_y) < base_d / 2 - 5 else "TIPS"))

# ----------------------------------------------------------------------------- document + export
try:
    here = os.path.dirname(os.path.abspath(__file__))
except NameError:
    here = os.getcwd()
stl_dir = os.path.abspath(os.path.join(here, "..", "stl"))
os.makedirs(stl_dir, exist_ok=True)

doc = App.newDocument("SniffyHousing")

def add(name, shape, placement=None, visible=True):
    o = doc.addObject("Part::Feature", name)
    o.Shape = shape
    if placement is not None:
        o.Placement = placement
    return o

# assembled view
add("FrontShell", shell, App.Placement(body_lift, App.Rotation()))
add("BackCover", cover, App.Placement(body_lift, App.Rotation()))
add("Yoke", yoke)
add("Base", base)
for n, m in mock.items():
    add("MOCK_" + n, m, App.Placement(body_lift, App.Rotation()))
# parameters spreadsheet (documentation of the values the script used)
sheet = doc.addObject("Spreadsheet::Sheet", "Parameters")
for r, (k, v) in enumerate(P.items(), start=1):
    sheet.set("A%d" % r, k)
    sheet.set("B%d" % r, str(v))
doc.recompute()
doc.saveAs(os.path.join(here, "sniffy_housing.FCStd"))

def export(name, shape, rot, shift):
    s = shape.copy()
    s.rotate(V(0, 0, 0), V(1, 0, 0), rot)
    s.translate(V(*shift))
    tmp = App.newDocument("tmp_" + name)
    o = tmp.addObject("Part::Feature", name)
    o.Shape = s
    tmp.recompute()
    bb = s.BoundBox
    Mesh.export([o], os.path.join(stl_dir, name + ".stl"))
    App.closeDocument(tmp.Name)
    report.append("STL %-22s bbox %.1f x %.1f x %.1f mm" % (name, bb.XLength, bb.YLength, bb.ZLength))

# print orientations: shell front-face-down, cover outer-face-down, yoke and base flat
export("sniffy_front_shell", shell, 90, (0, 0, 0))
export("sniffy_back_cover", cover, -90, (0, 0, D))
export("sniffy_stand_yoke", yoke, 0, (0, 0, 5))
export("sniffy_stand_base", base, 0, (0, 0, 5 + base_t))

print("\n".join(report))
