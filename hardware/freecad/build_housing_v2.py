# Sniffy housing v2 - parametric FreeCAD model around the carrier PCB (hardware/pcb/), run headless:
#
#   cd hardware/freecad && /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd build_housing_v2.py
#
# Coordinates (body frame, same as v0.2): X = width (centred on 0), Y = depth (0 = FRONT face, +Y = towards the back),
# Z = height (0 = bottom). Units: mm. The PCB's front view (x right, z up) is exactly this frame, so every position comes
# straight from hardware/pcb/sniffy-carrier/board_geometry.json (written by hardware/pcb/gen_pcb.py): the PCB is the master.
#
# Concept: ONE carrier PCB parallel to the front wall, on 6 printed posts (shoulder + pin). All modules are plugged into
# sockets on its front face and hang in the cavity between the PCB and the front wall (stack = socket 8.5 + header body 2.9 mm
# = 11.4 mm); the sockets fix them in x/z. Corner brackets are only printed around the e-paper, which must line up with the
# window (see BRACKETED). The back cavity holds only
# the USB-C port, the SMD parts and the pin tails. The back cover clamps the PCB with 3 posts (no screws), the cover snaps on like in v0.2.
# The stand (yoke, pivot pins, base, wall bracket) is the one from v0.2: the body keeps its outer size, the pivot position
# and the side-wall detents, so those STLs are reused unchanged.
# ALL MODULE HEIGHTS ARE ASSUMPTIONS unless marked (measure a real socket + module stack: docs/enclosure-v2.md).
import json
import math
import os

import FreeCAD as App
import Part
import Mesh
from FreeCAD import Vector as V

try:
    here = os.path.dirname(os.path.abspath(__file__))
except NameError:
    here = os.getcwd()
GEO = json.load(open(os.path.join(here, "..", "pcb", "sniffy-carrier", "board_geometry.json")))
MOD = GEO["modules"]
SOCK_OVERRIDE = {}      # e.g. {"LD2410C": 11.5} when you buy a taller (11 mm) female header for that module; see the GAP lines of the report

# ----------------------------------------------------------------------------- parameters
P = dict(
    # housing (outer size, walls, pivot and detents are identical to v0.2: the v0.2 stand fits)
    # Body depth: the back cavity only holds the solder joints (<= 1 mm behind the PCB); D 30 -> 25 (Ds 23 = cover inner face).
    # The snap tongues need room behind the PCB: front face at Ds - tongue_len = 19.6 (PCB back face 19.1, 0.5 clearance),
    # groove 19.3..21.6, 1.4 mm wall behind it. The v0.2 stand still fits (its arms only use y 2..18, pivot y 10) and the
    # wall bracket gets 5 mm more standoff.
    W=94.0, H=76.0, D=25.0, Ds=23.0, wall=2.4, t_front=2.0, t_back=2.0, R=6.0, edge_ch=1.0,
    # carrier PCB
    stack_d=15.5,          # inner face of the front wall -> front face of the PCB (smaller = display, light sensor and radar closer to the wall)
    socket_h=8.5, hdr_body=2.9,     # female socket body (spec sheet: 8.5 mm), male header plastic (ESP32 measured 2.9): module PCB back face sits socket_h + hdr_body in front of the PCB
    carrier_t=1.6,
    post_pin_r=1.0, post_pin_hole=1.1, post_pin_over=1.4, cover_post_gap=0.2,
    # carrier posts in the FRONT SHELL: square instead of round (owner: easier and sturdier to print). Side 6.5 mm =
    # 42 mm2 of cross-section (a Ø6 shoulder was 28 mm2). The post at (42.0, 45.0) is capped at 6.0 in x: the display
    # module's right edge is at x 38.8 (0.2 mm gap). A round Ø7 shoulder touched the display glass at (6, 55.5) (0.9 mm3);
    # the 6.5 square keeps 0.5 mm there and at (-6, 18). (The back cover only has 2 square posts at the mounting holes
    # (-6, 18) and (6, 55.5) plus 5 square pads on empty PCB spots: COVER_HOLE_POSTS / COVER_PAD_POSTS below.)
    post_w=6.5, post_rect={(42.0, 45.0): (6.0, 6.5)},
    # modules (thickness of the PCB; heights of the tallest parts on the wall side)
    radar_t=1.0, bh_t=1.6, bh_chip_h=0.9, bh_sensor_u=12.0,
    bh_win_d=8.0, bh_recess_d=9.2, bh_recess_skin=0.8,      # light hole O8 (was O5) + inner recess (wall thinned to 0.8) for more light
    disp_pcb_t=1.6, panel_t=1.5, panel_w=57.4, panel_h=27.6, panel_dx_hdr=1.1,
    frame_w=50.3, frame_h=25.0, win_inset=0.25, win_bevel=1.0,   # window = visible frame - win_inset; 45-degree bevel on the outside (the glass is ~2 mm behind the wall)
    radar_skin=0.8, radar_recess_w=20.0, radar_recess_h=14.0,
    esp_t=1.05, esp_top=3.4, esp_blob=2.2,     # SuperMini fitted COMPONENT SIDE DOWN (towards the PCB): its USB-C is inside the case, the flat side with the header tails faces the wall
    scd_t=1.6, scd_chip=10.1, scd_chip_h=6.5, scd_chip_u=15.6, sht_t=1.6,
    brk_clear=0.25, brk_leg=4.0, brk_t=1.0, brk_over=1.0,        # corner brackets (only for the modules in BRACKETED; they locate in x/z)
    # the e-paper's 2x4 header is soldered on the panel side and its solder joints stick out further than the glass; without a
    # recess they hit the front wall and push the display off the wall at the left end (owner's first assembly). A pocket in the
    # inner face of the front wall around the header pins leaves disp_header_skin of wall (outer face stays flat and white).
    disp_header_skin=0.8, disp_header_clear=1.0,
    # the cable plugs into the SuperMini's own USB-C (right end of the board) and leaves through the side wall
    # USB-C plug overmould: 11 mm wide and 7 mm thick (owner measured two cables: 11 x 6 and 11 x 7). The notch gets a generous margin so
    # any of them fits without touching the wall.
    plug_w=11.0, plug_t=7.0, plug_len=25.0,
    notch_margin=1.0, notch_r=1.0,             # USB port: hole 13 mm in z (plug 11 + 1 mm each side) x 7 mm in y (plug 7, no margin; was 9), R1 corners (R2.5 pinched the plug's corners at 7 mm depth), closed hole through the wall
    # engraved name + peeking dog (identical to v0.2)
    logo_text="Sniffy", logo_size=9.0, logo_depth=0.6, logo_text_x=0.0, logo_text_z=12.0, logo_steps=6,
    logo_dog=True, logo_dog_stroke=0.8, logo_eye_gap=18.0,     # 18 (was 15): the dog's head moves 1.5 mm right so the bigger O8 eye keeps 0.4 mm to its outline
    # vents (slots run front-to-back: vertical slits in print, no supports)
    slot=1.6, slot_pitch=3.6,
    # snap fit of the cover (as v0.2; arms start 0.5 mm behind the PCB)
    tongue_len=3.4, tongue_h=22.0, tongue_t=1.6, bump=0.6,      # tongue depth in y: 7.5 -> 3.4 for the shallower body (see D)
    # Side snap tongues (cover) + grooves (shell) sit LOWER than the top/bottom ones: centre z = H/2 + tongue_dz = 32.0 (z 21..39),
    # so the 14 mm side tongues (free end z 38, bump z 32..38) stay clear of the two carrier posts at (42.0, 45.0) and
    # (-42.0, 47.0) (square, z >= 41.75) in the back cover - the posts used to bury the lips (round O6 partly, square 6.5 fully).
    tongue_dz=-6.0,
    arm_len_side=14.0, arm_len_tb=12.0, arm_len_bot=11.0, arm_post=3.0, arm_slot=1.2, arm_slot_out=0.8,
    snap_top_x=(1.0, 7.0), snap_bot_x=(18.0, 26.0), snap_preload=0.2,
    pry_w=10.0, pry_h=1.5, pry_d=1.0,
    # stand interface (v0.2 values: do not change, the stand STLs are reused)
    pivot_z=39.0, pivot_y=10.0, arm_w=16.0, arm_preload=1.0, pin_r=2.5, hole_clear=0.3,
    det_r=7.0, det_step=10.0, det_range=40.0, det_w=1.2, det_depth=0.4, det_len=2.2,
    boss_r=4.5, boss_t=3.0,
)
globals().update(P)



# ----------------------------------------------------------------------------- helpers (from v0.2)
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
    es = [e for e in s.Edges if all(abs(v.Point.y - edge_y) < 1e-6 for v in e.Vertexes)]
    return s.makeChamfer(edge_ch, es)

def gusset_yz(x0, x1, y_face, z_root, z_far, y_min):
    """45-degree support under a feature whose print-bottom (-Y) face is at y_face, rooted on a wall at z_root and reaching
    to z_far: triangle (y_face, z_root) - (y_face, z_far) - (y_face - |z_far - z_root|, z_root), extruded over x0..x1, clipped
    at y_min (front wall)"""
    d = abs(z_far - z_root)
    pts = [V(x0, y_face, z_root), V(x0, y_face, z_far), V(x0, y_face - d, z_root), V(x0, y_face, z_root)]
    tri = Part.Face(Part.makePolygon(pts)).extrude(V(x1 - x0, 0, 0))
    zl, zh = sorted((z_root, z_far))
    return tri.common(box(x0 - 1, x1 + 1, y_min, y_face + 1, zl - 1, zh + 1))

def gusset_xy(x_root, x_far, y_face, z0, z1, y_min):
    """same, for a feature rooted on a SIDE wall at x_root reaching to x_far"""
    d = abs(x_far - x_root)
    pts = [V(x_root, y_face, z0), V(x_far, y_face, z0), V(x_root, y_face - d, z0), V(x_root, y_face, z0)]
    tri = Part.Face(Part.makePolygon(pts)).extrude(V(0, 0, z1 - z0))
    xl, xh = sorted((x_root, x_far))
    return tri.common(box(xl - 1, xh + 1, y_min, y_face + 1, z0 - 1, z1 + 1))

def cm(sh):
    return sh.Solids[0].CenterOfMass

def overlap(a, b):
    return a.common(b).Volume

def radial_v(cy, cz, theta, r, length, width, height, x_face, xdir):
    """V-shaped radial prism on a side face (x = x_face): base on the face, apex `height` towards xdir, centred at
    radius r and polar angle theta (deg, in the y-z plane around (cy, cz), measured from +y towards +z), `length` long
    radially. The base starts 0.05 behind the face so cuts/fuses are clean."""
    t_ = math.radians(theta)
    uy, uz = math.cos(t_), math.sin(t_)
    ty, tz = -uz, uy
    c0y, c0z = cy + uy * (r - length / 2), cz + uz * (r - length / 2)
    xb = x_face - xdir * 0.05
    wb = width / 2 + 0.05 * width / (2 * height)
    pts = [V(xb, c0y - ty * wb, c0z - tz * wb), V(xb, c0y + ty * wb, c0z + tz * wb), V(x_face + xdir * height, c0y, c0z)]
    tri = Part.Face(Part.makePolygon(pts + [pts[0]]))
    return tri.extrude(V(0, uy * length, uz * length))

DET_ANGLES = [a_ for a_ in range(-int(det_range), int(det_range) + 1, int(det_step))]


# ----------------------------------------------------------------------------- derived values
inner_x = W / 2 - wall
carrier_y0 = t_front + stack_d                    # front face of the PCB
carrier_y1 = carrier_y0 + carrier_t
SOCK_H = {n: socket_h for n in MOD}                # socket body height per module: a TALLER socket brings that module closer to the front wall
SOCK_H.update(SOCK_OVERRIDE)
def y_back(n):                                     # back face of a module's PCB, fully seated (male header body sits on the socket)
    return carrier_y0 - SOCK_H[n] - hdr_body
rd = MOD["LD2410C"]; bh = MOD["BH1750"]; dp = MOD["WeAct 2.13 e-paper"]; es = MOD["ESP32-C3 SuperMini"]; sc = MOD["SCD40"]; sh = MOD["SHT40"]
strip_zc = (bh[1] + bh[3]) / 2
radar_x = (rd[0] + rd[2]) / 2
bh_hole_x = bh[2] - bh_sensor_u                    # the light sensor chip sits bh_sensor_u mm from the header edge (v0.2 caliper photo)
frame_zc = (dp[1] + dp[3]) / 2
epd_x, epd_z = GEO["epd_origin"]                   # 2x4 display header: pin columns at x epd_x-2.54, epd_x; rows z epd_z-7.62..epd_z
win_hw, win_hh = frame_w / 2 - win_inset, frame_h / 2 - win_inset
jz, jx = GEO["esp_usb"]["z"], GEO["esp_usb"]["x_mouth"]   # the SuperMini's USB-C: centre height and mouth position
# The SuperMini's USB-C stands on its component face (which faces the PCB): the connector is esp_top tall on the module PCB's
# back face (y_back 6.1), so the plug is centred at y_back + esp_top/2 = 7.8. The old model added esp_t there (8.85), 1 mm
# too far back: the owner's print showed 2 mm spare at the back of the 9 mm hole and none at the front.
# USB-C port hole: 13 mm in z (plug 11 + 1 mm each side), 7 mm in y (was 9): the front edge stays at y 4.35 where it was
# and the rear 2 mm is filled (owner) - the plug (7 mm thick) fills the hole in y. plug_c is the centre used in the reports.
port_y0, port_y1 = 4.35, 11.35
plug_c = (port_y0 + port_y1) / 2                                # 7.85 (connector centre 7.8)
plug_y0, plug_y1 = port_y0 + 0.05, port_y1 - 0.05          # 0.05 mm clearance in the model: coincident faces break the overlap check
snap_top_x, snap_bot_x = tuple(snap_top_x), tuple(snap_bot_x)
DET_ANGLES = [a_ for a_ in range(-int(det_range), int(det_range) + 1, int(det_step))]


# ----------------------------------------------------------------------------- FRONT SHELL
outer = outline(0, Ds, 0)
inner = fillet_y(box(-inner_x, inner_x, t_front, Ds + 1, wall, H - wall), R - wall)
shell = outer.cut(inner)

ribs = []
# pivot bosses (stand interface, as v0.2)
for s in (-1, 1):
    xi = s * inner_x
    xa, xb = sorted((xi + s * 0.05, xi - s * boss_t))
    ribs.append(box(xa, xb, pivot_y - boss_r, pivot_y + boss_r, pivot_z - boss_r, pivot_z + boss_r))
    ribs.append(gusset_xy(s * (inner_x + 0.05), s * (inner_x - boss_t), pivot_y - boss_r + 0.01,
                          pivot_z - boss_r, pivot_z + boss_r, t_front - 0.05))                            # print support (45 deg)
# Six carrier posts: a square shoulder (the PCB rests on it) and, on THREE of them, a pin through the PCB hole that locates the
# board (non-collinear: bottom middle, left middle, top middle). On the first print the pins at (-40.5, 8), (42.5, 12) and
# (42, 45) broke off during assembly; they are not needed - the other three locate the board in x/z and the cover posts clamp
# it. The cover's clamping posts are separate (see COVER_HOLE_POSTS / COVER_PAD_POSTS below).
# Posts run to the front wall: columns when printed front-face-down.
PIN_HOLES = {(-6.0, 18.0), (-42.0, 47.0), (6.0, 55.5)}
y_tip = carrier_y1 + post_pin_over
for (px, pz) in GEO["holes"]:
    _wx, _wz = post_rect.get((px, pz), (post_w, post_w))      # square (or slightly rectangular) shoulder in x/z
    ribs.append(box(px - _wx / 2, px + _wx / 2, t_front - 0.05, carrier_y0, pz - _wz / 2, pz + _wz / 2))
    if (px, pz) in PIN_HOLES:
        ribs.append(cyl_y(px, pz, post_pin_r, carrier_y0 - 0.05, y_tip - 0.8))
        ribs.append(Part.makeCone(post_pin_r, 0.4, 0.8, V(px, y_tip - 0.8, pz), V(0, 1, 0)))
# Corner brackets (locating only: x/z, just behind the module's PCB back face) are only needed where the module has to line
# up with an opening in the front wall: the e-paper with the window, because the visible frame is only 0.25 mm wider than
# the window on each side. Every other module is held in x/z by its socket on the carrier PCB (the 3 locating pins of the
# carrier posts locate the PCB in the shell); the other openings leave much more margin: the O5 light hole over the BH1750 chip
# about +-1 mm, the radar skin (20 x 14) and the USB-C port (13 x 7) about 1 mm.
BRACKETED = {"WeAct 2.13 e-paper"}
brk_y1 = max(y_back(n_) for n_ in MOD) + brk_over
for name in BRACKETED:
    x0, z0, x1, z1 = MOD[name]
    ribs += corner_brackets((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0 + 2 * brk_clear, z1 - z0 + 2 * brk_clear, brk_leg, brk_t, t_front - 0.05, y_back(name) + brk_over)
shell = fuse_all(shell, ribs)

cuts = []
# display window = the visible frame (measured) minus win_inset, centred on the front, with a 45-degree bevel on the outside:
# the glass sits ~2 mm behind the wall, so a straight 2 mm tunnel would hide the edges when seen from the side
def rect_wire(y, hw, hh, zc):
    return Part.makePolygon([V(-hw, y, zc - hh), V(hw, y, zc - hh), V(hw, y, zc + hh), V(-hw, y, zc + hh), V(-hw, y, zc - hh)])
cuts.append(Part.makeLoft([rect_wire(-0.01, win_hw + win_bevel + 0.01, win_hh + win_bevel + 0.01, frame_zc), rect_wire(win_bevel, win_hw, win_hh, frame_zc)], True, True))
cuts.append(box(-win_hw, win_hw, win_bevel - 0.01, t_front + 0.6, frame_zc - win_hh, frame_zc + win_hh))
# radar thin skin (recess from the inside leaving radar_skin of plastic)
cuts.append(box(radar_x - radar_recess_w / 2, radar_x + radar_recess_w / 2, radar_skin, t_front + 0.6, strip_zc - radar_recess_h / 2, strip_zc + radar_recess_h / 2))
# light window: a real through hole over the BH1750 chip (O8 since round 130, was O5), plus a recess in the inner face that thins
# the wall around the hole to bh_recess_skin (0.8 mm, like the radar skin) so oblique light is not clipped by a 2 mm tube.
cuts.append(cyl_y(bh_hole_x, strip_zc, bh_win_d / 2, -1, t_front + 0.6))
cuts.append(cyl_y(bh_hole_x, strip_zc, bh_recess_d / 2, bh_recess_skin, t_front + 0.6))
# recess for the e-paper 2x4 header's solder joints (panel side; they stick out further than the glass): the inner face of
# the front wall is pocketed to disp_header_skin around the header pins, left of the window; the outer face stays flat.
_dhx0, _dhx1 = epd_x - 2.54 - 1.27 - disp_header_clear, epd_x + 1.27 + disp_header_clear
_dhz0, _dhz1 = epd_z - 3 * 2.54 - 1.27 - disp_header_clear, epd_z + 1.27 + disp_header_clear
cuts.append(box(_dhx0, _dhx1, disp_header_skin, t_front + 0.6, _dhz0, _dhz1))

# USB-C plug opening in the right side wall, open to the back edge (no roof to bridge). The plug sits ABOVE the stand's pivot, so it never meets the stand arm; it passes behind the front wall (y > 4)
# USB-C port: a closed, rounded hole through the side wall - the plug's overmould goes through it and the cable stays outside,
# so no slot or cable channel is needed. In print orientation this hole's roof is a 9 mm bridge (the checker allows 15 mm), and
# the outside gets a 45-degree lead-in so it reads as a connector.
def _port_profile(x, d=0.0, r=notch_r):
    """closed (y, z) profile at plane x: rounded rectangle, grown by d on every side"""
    y0, y1 = port_y0 - d, port_y1 + d
    z0, z1 = jz - plug_w / 2 - notch_margin - d, jz + plug_w / 2 + notch_margin + d
    rr = r + d
    pts = []
    for i in range(7):                                                       # bottom-left corner: 180 -> 270 degrees
        ang = math.pi * (1.0 + 0.5 * i / 6)
        pts.append(V(x, y0 + rr + rr * math.cos(ang), z0 + rr + rr * math.sin(ang)))
    pts.append(V(x, y1 - rr, z0))
    for i in range(7):                                                       # bottom-right: 270 -> 360
        ang = math.pi * (1.5 + 0.5 * i / 6)
        pts.append(V(x, y1 - rr + rr * math.cos(ang), z0 + rr + rr * math.sin(ang)))
    pts.append(V(x, y1, z1 - rr))
    for i in range(7):                                                       # top-right: 0 -> 90
        ang = math.pi * (0.5 * i / 6)
        pts.append(V(x, y1 - rr + rr * math.cos(ang), z1 - rr + rr * math.sin(ang)))
    pts.append(V(x, y0 + rr, z1))
    for i in range(7):                                                       # top-left: 90 -> 180
        ang = math.pi * (0.5 + 0.5 * i / 6)
        pts.append(V(x, y0 + rr + rr * math.cos(ang), z1 - rr + rr * math.sin(ang)))
    return Part.Face(Part.makePolygon(pts + [pts[0]]))

_x_in, _x_out = inner_x - 1.0, W / 2 - 0.6
cuts.append(_port_profile(_x_in).extrude(V(_x_out - _x_in, 0, 0)))                        # through the wall
try:                                                                                     # 45-degree lead-in on the outside surface
    _lead = Part.makeLoft([_port_profile(_x_out).OuterWire, _port_profile(W / 2 + 0.1, d=0.9).OuterWire], True)
    if _lead.isNull() or not _lead.Solids:
        raise ValueError("loft produced no solid")
    cuts.append(_lead)
except Exception as _e:                                                                  # older kernels: straight cut, still a rounded hole
    print("NOTE: no lead-in on the USB port (%s)" % _e)
    cuts.append(_port_profile(_x_out).extrude(V(W / 2 + 0.1 - _x_out, 0, 0)))
# vents (front-to-back slits). Front cavity (between the front wall and the PCB): intake at the bottom, outlet at the top.
def slot_columns(x0, x1):
    n = int((x1 - x0 + (slot_pitch - slot)) / slot_pitch)
    return [x0 + i * slot_pitch for i in range(n)]
vent_front = (brk_y1 + 0.5, carrier_y0 - 1.5)       # above the corner brackets, in front of the PCB
vent_back = (carrier_y1 + 1.0, Ds - 0.9)            # behind the PCB (shallower: 2.0 mm long instead of 7.6)
top_front = slot_columns(-42, -3) + slot_columns(4, 42)
top_back = slot_columns(-42, -2) + slot_columns(18, 42)           # not above the top snap arm (x -1..17)
bot_front = slot_columns(-42, -3) + slot_columns(3, 36)
bot_back = slot_columns(-42, 8) + slot_columns(30, 36)            # not at the bottom snap arm (x 10..28)
for (y0_, y1_), cols in ((vent_front, top_front), (vent_back, top_back)):
    for xc in cols:
        cuts.append(box(xc, xc + slot, y0_, y1_, H - wall - 0.1, H + 0.1))
for (y0_, y1_), cols in ((vent_front, bot_front), (vent_back, bot_back)):
    for xc in cols:
        cuts.append(box(xc, xc + slot, y0_, y1_, -0.1, wall + 0.1))
vent_area_in = slot * (vent_front[1] - vent_front[0]) * len(bot_front)
vent_area_out = slot * (vent_front[1] - vent_front[0]) * len(top_front)
# snap grooves for the 4 cover arms (blind pockets from the inside, the outside stays smooth)
g_y0 = Ds - tongue_len - 0.3
g_y1 = Ds - tongue_len + 1.8 + bump - 0.2 - snap_preload
for s_ in (-1, 1):
    xi = s_ * inner_x
    xa, xb = sorted((xi - s_ * 0.05, xi + s_ * 0.9))
    cuts.append(box(xa, xb, g_y0, g_y1, H / 2 + tongue_dz - tongue_h / 2 - 0.5, H / 2 + tongue_dz + tongue_h / 2 + 0.5))
cuts.append(box(snap_top_x[0] - 0.5, snap_top_x[1] + 0.5, g_y0, g_y1, H - wall - 0.05, H - wall + 0.9))
cuts.append(box(snap_bot_x[0] - 0.5, snap_bot_x[1] + 0.5, g_y0, g_y1, wall - 0.9, wall + 0.05))
# tilt detents + pivot holes (stand interface, as v0.2)
for s in (-1, 1):
    for a_ in DET_ANGLES:
        for base_ in (270, 90):
            cuts.append(radial_v(pivot_y, pivot_z, base_ - a_, det_r, det_len, det_w, det_depth, s * W / 2, -s))
for s in (-1, 1):
    xo = s * (W / 2)
    xa, xb = sorted((xo + s * 0.1, xo - s * (wall + boss_t)))
    cuts.append(cyl_x(pivot_y, pivot_z, pin_r + hole_clear, xa, xb))
shell = cut_all(shell, cuts).removeSplitter()
shell_core = shell            # for the collision checks (without the engraving: much faster)


# engraved name (+ dog head outline before it) on the front face, below the display: blind recess logo_depth deep,
# leaves t_front - logo_depth of wall behind the lines/letters
try:
    _HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    _HERE = os.getcwd()
import math as _m
import sys as _sys
_sys.path.insert(0, _HERE)
import logo_peek as _peek
_font = os.path.join(_HERE, "fonts", "DejaVuSans-Bold.ttf")          # DejaVu Sans Bold (free licence, see fonts/LICENSE-DejaVu.txt)
_chars = Part.makeWireString(logo_text, _font, logo_size, 0)         # [[wires of char 1], ...] in the XY plane
_text_faces = [Part.Face(w) for ch in _chars for w in ch]            # "Sniffy" has no letters with counters (no inner holes)

def _bbox(faces):
    bb = faces[0].BoundBox
    for f_ in faces[1:]:
        bb.add(f_.BoundBox)
    return bb

def _dog_faces(open_pieces, dots, k=1.0):
    """line-art dog (logo_dog.py): every piece is a spline of constant stroke width (built as a polygon outline, which is
    always valid), plus the filled eye and nose dots. Returned as faces in the XY plane, scaled to logo_dog_h tall."""
    w = logo_dog_stroke / 2.0

    def sample(pts, closed):
        bs = Part.BSplineCurve()
        bs.interpolate([V(x * k, y * k, 0) for x, y in pts], PeriodicFlag=closed)
        edge = bs.toShape()
        n = max(int(edge.Length / 0.15), 12)
        ps = [edge.valueAt(edge.FirstParameter + (edge.LastParameter - edge.FirstParameter) * i / n) for i in range(n + (0 if closed else 1))]
        return ps

    def normals(ps, closed):
        out = []
        n = len(ps)
        for i in range(n):
            a_ = ps[(i - 1) % n] if (closed or i > 0) else ps[0]
            b_ = ps[(i + 1) % n] if (closed or i < n - 1) else ps[-1]
            t_ = b_ - a_
            t_.normalize()
            out.append((t_, V(-t_.y, t_.x, 0)))
        return out

    out = []
    for pts in open_pieces:                                        # open stroke with (almost) round ends
        ps = sample(pts, False)
        nm = normals(ps, False)
        left = [p + n_ * w for p, (t_, n_) in zip(ps, nm)]
        right = [p - n_ * w for p, (t_, n_) in zip(ps, nm)]
        t0, t1 = nm[0][0], nm[-1][0]
        poly = left + [ps[-1] + t1 * w] + right[::-1] + [ps[0] - t0 * w]
        out.append(Part.Face(Part.makePolygon(poly + [poly[0]])))
    for (x_, y_, r_) in dots:
        out.append(Part.Face(Part.Wire(Part.makeCircle(r_ * k, V(x_ * k, y_ * k, 0)))))
    return out

_text_bb = _bbox(_text_faces)
_groups = []                                                           # [(faces, bbox, centre x, centre z)]
if logo_dog:
    _eye_z = strip_zc
    _head_cx = bh_hole_x + logo_eye_gap / 2                            # head centre: the light hole is the left eye
    _ledge_z = frame_zc + win_hh + win_bevel + 0.9                                 # strokes end 0.9 mm above the window's top edge
    _op, _dots = _peek.build(_head_cx, _ledge_z, _eye_z)
    _df = _dog_faces(_op, _dots)
    _bb = _bbox(_df)
    _groups.append((_df, _bb, (_bb.XMin + _bb.XMax) / 2, (_bb.YMin + _bb.YMax) / 2))   # absolute placement: stays where it was drawn
_groups.append((_text_faces, _text_bb, logo_text_x, logo_text_z))
_cut_logo = []
_stroke_layers = {}
import itertools as _it
_stroke_counter = _it.count()
# V-carved engraving: the walls step inwards at 45 deg (each step offset = step depth). The shell prints FRONT-FACE-DOWN, so the
# engraving faces the bed: straight walls would leave every letter floor as a bridge (rough visible letter bottoms); 45-deg walls
# make each layer self-supporting and leave only tiny floors.
_step = logo_depth / logo_steps
def _offset_faces(f_, d):
    if d <= 1e-9:
        return [f_]
    if len(f_.Edges) == 1 and isinstance(f_.Edges[0].Curve, Part.Circle):     # eye/nose dots: shrink the circle exactly
        c_ = f_.Edges[0].Curve                                                 # (makeOffset2D on a circle face segfaults
        r_ = c_.Radius - d                                                     #  with the conda-forge FreeCAD 1.1.3 kernel)
        return [Part.Face(Part.Wire(Part.makeCircle(r_, c_.Center, c_.Axis)))] if r_ > 0.05 else []
    try:
        o_ = f_.makeOffset2D(-d)
    except Exception:
        return []
    return [fc for fc in o_.Faces if fc.Area > 0.01]
for faces_, bb_, cx_, cz_ in _groups:
    dx_ = cx_ - (bb_.XMin + bb_.XMax) / 2
    dy_ = cz_ - (bb_.YMin + bb_.YMax) / 2
    for f_ in faces_:
        for fbase in (f_.Faces if hasattr(f_, "Faces") else [f_]):
            _stroke_id = next(_stroke_counter)
            _ks = []                                                        # offset layers of this stroke; stop when the stroke is too thin
            for k in range(logo_steps):
                _fl = _offset_faces(fbase, k * _step)
                if not _fl:
                    break
                _ks.append((k, _fl))
            for _idx, (k, _fl) in enumerate(_ks):
                y_hi = logo_depth if _idx == len(_ks) - 1 else (k + 1) * _step   # the last layer runs on to the full depth (no gap in the V)
                for fc in _fl:
                    fc = fc.copy()
                    fc.translate(V(dx_, dy_, 0))
                    fc.rotate(V(0, 0, 0), V(1, 0, 0), 90)                   # XY -> XZ plane: runs along +X, up = +Z
                    y_lo = -0.1 if k == 0 else k * _step
                    fc.translate(V(0, y_lo, 0))
                    _ex = fc.extrude(V(0, y_hi - y_lo + 0.001, 0))
                    if _ex.isNull() or not _ex.isValid() or _ex.Volume < 1e-6:
                        print("LOGO: skipped a degenerate engraving layer (step %d, area %.3f)" % (k, fc.Area))
                        continue
                    _stroke_layers.setdefault(_stroke_id, []).append(_ex)
# one solid per stroke (its nested 45-degree layers are fused; strokes themselves are cut one after the other, because fusing
# the touching strokes of the dog fails in OCC)
for _lst in _stroke_layers.values():
    try:
        _sol = _lst[0].multiFuse(_lst[1:]) if len(_lst) > 1 else _lst[0]
        if _sol.isNull() or not _sol.isValid():
            raise ValueError("bad fuse")
    except Exception:
        _sol = Part.makeCompound(_lst)
    _cut_logo.append(_sol)
logo_solid = Part.makeCompound(_cut_logo)
for _sid, _lst in _stroke_layers.items():
    _sol = _cut_logo[_sid] if _sid < len(_cut_logo) else None
    try:
        _t = shell.cut(_sol)
        if _t.isNull() or not _t.isValid():
            raise ValueError("bad cut")
        shell = _t
    except Exception:
        print("LOGO: stroke %d (bbox %s) failed as one solid, cutting its %d layers one by one" % (_sid, _sol.BoundBox, len(_lst)))
        for _l in _lst:
            try:
                _t = shell.cut(_l)
                if not _t.isNull() and _t.isValid():
                    shell = _t
            except Exception:
                print("LOGO: a layer could not be cut")
_logo_in_cavity = sum(inner.common(c_).Volume for c_ in _cut_logo)

def snap_arm(axis, sign, root_u, free_u, bump_u0, bump_u1):
    """Snap arm in the plane of the cover plate. axis 'x' = side wall (the arm runs along Z), 'z' = top/bottom wall (runs along X);
    sign = direction of the wall; the arm hangs on a root post at root_u and its free end is at free_u (+ a bump for the groove in
    the shell wall between bump_u0..bump_u1). Returns (arm incl. bump, root post, slots to cut through the plate)."""
    zc_ = 0.0 if axis == "x" else H / 2
    o = zc_ + sign * ((inner_x if axis == "x" else (H / 2 - wall)) - 0.2)          # outer face of the arm (absolute)
    i = o - sign * tongue_t                                                            # inner face
    d = 1 if free_u > root_u else -1
    ytip = Ds - tongue_len
    def B(a0, a1, u0, u1, y0, y1):
        a0, a1 = sorted((a0, a1)); u0, u1 = sorted((u0, u1))
        return box(a0, a1, y0, y1, u0, u1) if axis == "x" else box(u0, u1, y0, y1, a0, a1)
    arm = B(o, i, root_u, free_u, ytip, D)
    post = B(o, o - sign * arm_post, root_u + 0.05 * d, root_u - d * arm_post, ytip, D)
    prof = [(o, ytip), (o + sign * bump, ytip + 1.4), (o + sign * bump, ytip + 1.8), (o, ytip + 1.8 + bump)]
    if axis == "x":
        bmp = prism_xy(prof, bump_u0, bump_u1)
    else:
        bmp = Part.Face(Part.makePolygon([V(bump_u0, y_, a_) for a_, y_ in prof] + [V(bump_u0, prof[0][1], prof[0][0])])).extrude(V(bump_u1 - bump_u0, 0, 0))
    arm = arm.fuse(bmp)
    end_u = free_u + d * 1.0
    a_in, a_out = i - sign * arm_slot, o + sign * arm_slot_out
    slots = [B(a_in, i, root_u, end_u, Ds - 0.1, D + 0.1), B(o, a_out, root_u, end_u, Ds - 0.1, D + 0.1),
             B(a_in, a_out, free_u, end_u, Ds - 0.1, D + 0.1)]
    return arm, post, slots


# ----------------------------------------------------------------------------- BACK COVER
cover = outline(Ds, D, D)
_zc0 = H / 2 + tongue_dz - tongue_h / 2
_zfree = _zc0 + arm_post + arm_len_side
snap_arms, snap_posts, snap_slots = [], [], []
for _args in [("x", -1, _zc0 + arm_post, _zfree, _zfree - 6.0, _zfree),
              ("x", +1, _zc0 + arm_post, _zfree, _zfree - 6.0, _zfree),
              ("z", +1, snap_top_x[0] + arm_len_tb, snap_top_x[0], snap_top_x[0], snap_top_x[1]),
              ("z", -1, snap_bot_x[1] - arm_len_bot, snap_bot_x[1], snap_bot_x[0], snap_bot_x[1])]:
    _a, _p, _sl = snap_arm(*_args)
    snap_arms.append(_a); snap_posts.append(_p); snap_slots += _sl
ccuts = list(snap_slots)
# rear vents of the back cavity (low intake, high outlet); not across the posts and arms
for z0 in (6.0, 9.6, 13.2):
    ccuts.append(box(-36.0, 8.0, Ds - 0.1, D + 0.1, z0, z0 + slot))
    ccuts.append(box(30.0, 36.0, Ds - 0.1, D + 0.1, z0, z0 + slot))
for z0 in (58.0, 61.6, 65.2):
    ccuts.append(box(-36.0, 4.0, Ds - 0.1, D + 0.1, z0, z0 + slot))
    ccuts.append(box(16.0, 36.0, Ds - 0.1, D + 0.1, z0, z0 + slot))
ccuts.append(box(-pry_w / 2, pry_w / 2, Ds - 0.1, Ds + pry_d, -0.1, pry_h))   # coin notch: twist a coin here to lift the cover
cover = cut_all(fuse_all(cover, snap_arms + snap_posts), ccuts).removeSplitter()
# Clamping posts: they press (0.2 mm gap) on the PCB's back face. The four posts at mounting holes near the edges are GONE:
# being that close to the side/bottom walls they hit the front shell's rim (the square posts at (42.5, 12), (42.0, 45.0) and
# (-42.0, 47.0) even dipped 0.4-1.15 mm into the side walls) so the cover could not be pushed on far enough for the snap
# arms to engage (owner's first print). Only the two interior holes keep a post with a blind hole for the pin tip; the
# other clamping comes from plain pads on empty spots of the PCB (no pin or solder joint behind them). The pin tips at the
# four removed holes stay uncovered in the back cavity.
COVER_HOLE_POSTS = [(-6.0, 18.0), (6.0, 55.5)]
COVER_PAD_POSTS = [(-20.0, 27.0), (28.0, 30.0), (28.0, 50.0), (-18.0, 54.5), (-34.0, 54.0)]
cover_posts = []
for (px, pz) in COVER_HOLE_POSTS:
    _wx, _wz = post_rect.get((px, pz), (post_w, post_w))      # same square footprint as the front-shell posts
    p_ = box(px - _wx / 2, px + _wx / 2, carrier_y1 + cover_post_gap, Ds + 0.05, pz - _wz / 2, pz + _wz / 2)
    cover_posts.append(p_.cut(cyl_y(px, pz, post_pin_r + 0.3, carrier_y1 + cover_post_gap - 0.1, y_tip + 1.0)))
for (px, pz) in COVER_PAD_POSTS:                              # square pads, flat on the PCB back (no hole)
    cover_posts.append(box(px - post_w / 2, px + post_w / 2, carrier_y1 + cover_post_gap, Ds + 0.05, pz - post_w / 2, pz + post_w / 2))
cover = fuse_all(cover, cover_posts)



# ----------------------------------------------------------------------------- DISPLAY SUPPORT (separate printed part)
# The e-paper hangs on its 2x4 socket at one end only; pressing the other end would flex it. A U-shaped printed wall stands on the
# carrier PCB behind the display: the base bar at the module's right end pegs into its two O3 holes (pins O3 x 2 mm long, through
# the 1.6 mm module PCB + 0.4 mm proud) and two legs run under the module's top and bottom edges up to the module's centre
# (x 2.8: half the e-paper). Printed on its carrier side the U is a wide, stable footprint (the old 2.5 x 27 mm single wall fell
# over, owner's first print).
_sup_x = 35.8                     # x of the module's right-end holes (from board_geometry: module x 0 + 69 mm)
_sup_z = [24.75, 48.75]           # z of those holes (v = 3 and v = 27 mm from the module's top edge)
_ymod = y_back("WeAct 2.13 e-paper")            # module PCB back face (the support presses on it)
_sup_t = 3.0                      # wall thickness: 3.0 = the O3 pins are flush with the bar; legs 3.0 in z
_sup_peg_r, _sup_peg_l = 1.5, 2.0 # O3 pins, 2 mm long (owner)
_sup_x0 = 2.8                     # legs reach to the module centre (module x -33.2..38.8): half the e-paper
_sup_z0, _sup_z1 = 22.7, 50.8     # z extent of the U: 0.2 mm clear of the display's corner brackets (20.5..21.5, 52..53)
disp_support = box(_sup_x - _sup_t / 2, _sup_x + _sup_t / 2, _ymod, carrier_y0, _sup_z0, _sup_z1)        # base bar
disp_support = disp_support.fuse(box(_sup_x0, _sup_x + _sup_t / 2, _ymod, carrier_y0, _sup_z0, _sup_z0 + _sup_t))   # bottom leg
disp_support = disp_support.fuse(box(_sup_x0, _sup_x + _sup_t / 2, _ymod, carrier_y0, _sup_z1 - _sup_t, _sup_z1))   # top leg
for _z in _sup_z:                 # pins into the module's two right-end holes (O3, 2 mm long; 0.4 mm tip chamfer)
    _pin = cyl_y(_sup_x, _z, _sup_peg_r, _ymod - _sup_peg_l, _ymod + 0.1)
    _pin = _pin.cut(Part.makeCone(_sup_peg_r, 1.1, 0.4, V(_sup_x, _ymod - _sup_peg_l, _z), V(0, 1, 0)))
    disp_support = disp_support.fuse(_pin)

# ----------------------------------------------------------------------------- MOCK-UPS (fit checks; simplified stand-ins)
def dedupe(pts):
    out = []
    for p in pts:
        if not out or abs(p[0] - out[-1][0]) > 1e-4 or abs(p[1] - out[-1][1]) > 1e-4:
            out.append(p)
    if abs(out[0][0] - out[-1][0]) < 1e-4 and abs(out[0][1] - out[-1][1]) < 1e-4:
        out.pop()
    return out
_pts = dedupe([tuple(p) for p in GEO["outline"]])
carrier = Part.Face(Part.makePolygon([V(x, carrier_y0, z) for x, z in _pts] + [V(_pts[0][0], carrier_y0, _pts[0][1])])).extrude(V(0, carrier_t, 0))
for (px, pz) in GEO["holes"]:
    carrier = carrier.cut(cyl_y(px, pz, post_pin_hole, carrier_y0 - 1, carrier_y1 + 1))
mock = {"carrier": carrier}
yb = {n_: y_back(n_) for n_ in MOD}
x0, z0, x1, z1 = rd
mock["radar"] = box(x0, x1, yb["LD2410C"] - radar_t, yb["LD2410C"], z0, z1)
x0, z0, x1, z1 = bh
mock["bh1750"] = box(x0, x1, yb["BH1750"] - bh_t, yb["BH1750"], z0, z1).fuse(
    box(bh_hole_x - 1.5, bh_hole_x + 1.5, yb["BH1750"] - bh_t - bh_chip_h, yb["BH1750"] - bh_t, strip_zc - 0.8, strip_zc + 0.8))
x0, z0, x1, z1 = dp
_pcx = (x0 + x1) / 2 - panel_dx_hdr
mock["display"] = box(x0, x1, yb["WeAct 2.13 e-paper"] - disp_pcb_t, yb["WeAct 2.13 e-paper"], z0, z1).fuse(
    box(_pcx - panel_w / 2, _pcx + panel_w / 2, yb["WeAct 2.13 e-paper"] - disp_pcb_t - panel_t, yb["WeAct 2.13 e-paper"] - disp_pcb_t, frame_zc - panel_h / 2, frame_zc + panel_h / 2))
x0, z0, x1, z1 = es
_ec = (z0 + z1) / 2
mock["esp32"] = box(x0, x1, yb["ESP32-C3 SuperMini"] - esp_t, yb["ESP32-C3 SuperMini"], z0, z1).fuse(
    box(x1 - 6.5, x1 + 0.6, yb["ESP32-C3 SuperMini"], yb["ESP32-C3 SuperMini"] + esp_top, _ec - 4.5, _ec + 4.5))      # USB-C on the component side, towards the PCB
x0, z0, x1, z1 = sc
mock["scd40"] = box(x0, x1, yb["SCD40"] - scd_t, yb["SCD40"], z0, z1).fuse(
    box(x0 + scd_chip_u - scd_chip / 2, x0 + scd_chip_u + scd_chip / 2, yb["SCD40"], yb["SCD40"] + scd_chip_h, (z0 + z1) / 2 - scd_chip / 2, (z0 + z1) / 2 + scd_chip / 2))
x0, z0, x1, z1 = sh
mock["sht40"] = box(x0, x1, yb["SHT40"] - sht_t, yb["SHT40"], z0, z1)
# socket + header stacks (body of the female socket + the module's male header), per module
SOCKMOD = {"J1": "ESP32-C3 SuperMini", "J2": "ESP32-C3 SuperMini", "J3": "SCD40", "J4": "BH1750", "J5": "LD2410C", "J9": "SHT40"}
stacks = []
for ref, (sx, sz, sd, sn) in GEO["sockets"].items():
    if ref in SOCKMOD:
        ya = yb[SOCKMOD[ref]]
    else:                                   # J7: male header on the front face (pins up), 8.5 mm tall in total
        ya = carrier_y0 - 8.5
    if sd == "down":
        stacks.append(box(sx - 1.27, sx + 1.27, ya, carrier_y0, sz - (sn - 1) * 2.54 - 1.27, sz + 1.27))
    elif sd == "right":
        stacks.append(box(sx - 1.27, sx + (sn - 1) * 2.54 + 1.27, ya, carrier_y0, sz - 1.27, sz + 1.27))
    else:
        stacks.append(box(sx - (sn - 1) * 2.54 - 1.27, sx + 1.27, ya, carrier_y0, sz - 1.27, sz + 1.27))
ex, ez = GEO["epd_origin"]
stacks.append(box(ex - 2.54 - 1.27, ex + 1.27, yb["WeAct 2.13 e-paper"], carrier_y0, ez - 3 * 2.54 - 1.27, ez + 1.27))
mock["sockets"] = Part.makeCompound(stacks)
# through-hole parts standing on the PCB's front face (positions from the PCB script)
_tht = []
for t_ in GEO["tht"]:
    _tht.append(cyl_y(t_["x"], t_["z"], t_["d"] / 2, carrier_y0 - t_["h"], carrier_y0))
mock["tht_parts"] = Part.makeCompound(_tht)
mock["disp_support"] = disp_support
plug = box(jx, jx + plug_len, plug_y0, plug_y1, jz - plug_w / 2, jz + plug_w / 2)
assembly = Part.makeCompound([v_ for k_, v_ in mock.items()])

# ----------------------------------------------------------------------------- checks
report = []
def overlap(a, b):
    return a.common(b).Volume
report.append("--- CARRIER STACK: front wall inner face y=%.1f, PCB front face y=%.1f (stack_d %.1f), PCB back face y=%.1f ---" % (t_front, carrier_y0, stack_d, carrier_y1))
bad = 0
for n_, m_ in mock.items():
    vs, vc = overlap(shell_core, m_), overlap(cover, m_)
    ok = vs < 0.5 and vc < 0.5
    bad += 0 if ok else 1
    report.append("INTERFERENCE %-8s x shell %.3f mm3, x cover %.3f mm3 %s" % (n_, vs, vc, "OK" if ok else "<-- CHECK"))
vp = overlap(shell_core, plug) + overlap(cover, plug)
report.append("INTERFERENCE USB-C plug (%.1f x %.1f, %.0f mm out of the PCB edge) x shell/cover %.3f mm3 %s" % (plug_w, plug_t, plug_len, vp, "OK (passes through the side-wall opening)" if vp < 0.5 else "<-- CHECK"))
_rmin = math.hypot(plug_y0 - pivot_y, (jz - plug_w / 2) - pivot_z)
report.append("PLUG nearest point is %.1f mm from the pivot axis (the stand arm's round end has r=%.0f, its strap lies below the pivot, the plug above it): %s" % (_rmin, arm_w / 2,
              "OK" if _rmin > arm_w / 2 + 1.0 and (jz - plug_w / 2) > pivot_z else "<-- CHECK"))
report.append("LIGHT APERTURE: hole O%.1f at (x %.2f, z %.2f), inner recess O%.1f to %.1f mm skin (outer face unchanged), chip 3.6 mm behind the outside -> +-%.0f deg (was O5: +-35 deg); dog head centre x %.2f (eye gap %.1f)"
              % (bh_win_d, bh_hole_x, strip_zc, bh_recess_d, bh_recess_skin, math.degrees(math.atan((bh_win_d / 2) / 3.6)), bh_hole_x + logo_eye_gap / 2, logo_eye_gap))
report.append("DISPLAY HEADER RECESS: front wall thinned to %.1f mm (was %.1f) over x %.2f..%.2f, z %.2f..%.2f (%.1f x %.1f mm) for the 2x4 header solder joints (outer face unchanged)"
              % (disp_header_skin, t_front, _dhx0, _dhx1, _dhz0, _dhz1, _dhx1 - _dhx0, _dhz1 - _dhz0))
report.append("LOCATING PINS: %d of 6 carrier posts carry an O%.0f pin (x, z): %s; the other posts are plain shoulders" % (len(PIN_HOLES), 2 * post_pin_r, sorted(PIN_HOLES)))
report.append("DISPLAY SUPPORT: U %.1f mm walls at x %.1f, bar z %.1f..%.1f, legs z %.1f..%.1f and %.1f..%.1f from x %.1f (module centre), height %.1f (y %.1f..%.1f), O%.0f x %.1f mm pins at z %s (module holes)"
              % (_sup_t, _sup_x, _sup_z0, _sup_z1, _sup_z0, _sup_z0 + _sup_t, _sup_z1 - _sup_t, _sup_z1, _sup_x0,
                 carrier_y0 - _ymod, _ymod, carrier_y0, 2 * _sup_peg_r, _sup_peg_l, _sup_z))
report.append("PLUG y %.2f .. %.2f at z %.1f (centred on the SuperMini's USB-C, behind the front wall)" % (plug_y0, plug_y1, jz))
report.append("USB-C PORT in the right wall: closed hole %.1f x %.1f mm (plug %.0f x %.0f: %.0f mm margin in z, none in y; front edge y %.2f as before) with R%.0f corners and a 45-degree lead-in outside, centred at y %.2f, z %.1f"
              % (plug_w + 2 * notch_margin, port_y1 - port_y0, plug_w, plug_t, notch_margin, port_y0, notch_r, plug_c, jz))
# tilt: the plug turns with the body about the pivot and must not hit the (v0.2) stand arm. Body frame -> stand frame: z + 5 (gap_bottom); arm: y 2..18 at x 46..49.2
_gap_b, _arm_in, _arm_t = 5.0, W / 2 - arm_preload, 3.2
_pz = _gap_b + pivot_z
_arm = box(_arm_in, _arm_in + _arm_t, pivot_y - arm_w / 2, pivot_y + arm_w / 2, -5, _pz).fuse(cyl_x(pivot_y, _pz, arm_w / 2, _arm_in, _arm_in + _arm_t))
_free = []
for _a in range(-40, 41, 5):
    _pl = plug.copy()
    _pl.translate(V(0, 0, _gap_b))
    _pl.rotate(V(0, pivot_y, _pz), V(1, 0, 0), _a)
    _free.append((_a, overlap(_arm, _pl) < 0.5))
_bad = [a_ for a_, ok_ in _free if not ok_]
report.append("TILT USB plug vs stand arm, angles -40..40: %s" % ("clear at every angle" if not _bad else "HITS the arm at %s deg <-- CHECK (the plug would limit the tilt)" % _bad))
report.append("CLAMP carrier: shoulders at y=%.1f, cover posts end at y=%.2f (gap %.1f mm), pins reach y=%.1f (cover hole to %.1f)" % (carrier_y0, carrier_y1 + cover_post_gap, cover_post_gap, y_tip, y_tip + 1.0))
# gaps between the module's wall-side surface and the front wall (inner face t_front)
_BOARD_XL = GEO["limits"]["xl"]
report.append("RADAR left clearance: module x=%.2f -> %.2f mm to the inner side wall (module is 22.0-22.6 wide); %s the board (edge x=%.1f)"
              % (rd[0], rd[0] + inner_x, "on" if rd[0] > _BOARD_XL else "OVERHANGING", _BOARD_XL))
_front = {"LD2410C": yb["LD2410C"] - radar_t, "BH1750": yb["BH1750"] - bh_t - bh_chip_h, "WeAct 2.13 e-paper": yb["WeAct 2.13 e-paper"] - disp_pcb_t - panel_t,
          "ESP32-C3 SuperMini": yb["ESP32-C3 SuperMini"] - esp_t - esp_blob, "SCD40": yb["SCD40"] - scd_t, "SHT40": yb["SHT40"] - sht_t}
for n_, y_ in _front.items():
    extra = ""
    if n_ == "LD2410C":
        extra = "; air gap antenna -> radar skin (%.1f mm thick) %.1f mm" % (radar_skin, y_ - radar_skin)
    if n_ == "BH1750":
        extra = "; chip -> outside of the wall (light tunnel) %.1f mm, open to about +-%.0f deg" % (y_ + 0.0, math.degrees(math.atan((bh_win_d / 2 + 1.5) / y_)))
    if n_ == "WeAct 2.13 e-paper":
        extra = "; glass -> window plane (tunnel %.1f mm, bevel %.1f mm)" % (y_ , win_bevel)
    if n_ == "ESP32-C3 SuperMini":
        extra = "; header tails and solder blobs (%.1f mm)" % esp_blob
    report.append("GAP %-20s wall-side surface at y=%.2f: %.2f mm from the wall's inner face%s %s" % (n_, y_, y_ - t_front, extra, "OK" if y_ - t_front > 0.3 else "<-- CHECK touches the wall"))
# assembly: PCB with all modules slides in from the back along -Y (cover off); the pins find their holes at the end
blocked = []
for off in (30, 20, 14, 10, 8, 6, 4, 2, 1, 0.5, 0.0):
    m_ = assembly.copy()
    m_.translate(V(0, off, 0))
    if overlap(shell_core, m_) > 0.5:
        blocked.append(off)
report.append("SLIDE-IN of the PCB with all modules (offsets 30..0 mm from the seat): %s" % ("clear" if not blocked else "BLOCKED at %s <-- CHECK" % blocked))
report.append("VENTS front cavity: intake (bottom) %.0f mm2 -> outlet (top) %.0f mm2; plus %d + %d slits behind the PCB and 3 + 3 rows in the cover" % (vent_area_in, vent_area_out, len(bot_back), len(top_back)))
_lb = logo_solid.BoundBox
report.append("LOGO '%s': %.1f x %.1f mm at x %.1f..%.1f, engraved %.2f mm deep, volume into the cavity %.3f mm3"
              % (logo_text, _lb.XLength, _lb.ZLength, _lb.XMin, _lb.XMax, logo_depth, _logo_in_cavity))
# the radar skin is only 0.8 mm thick: no engraving stroke may come near it (the wall is 2.0 mm there, the engraving 0.6 mm deep)
_rr = (radar_x - radar_recess_w / 2, strip_zc - radar_recess_h / 2, radar_x + radar_recess_w / 2, strip_zc + radar_recess_h / 2)
_skin_vol = logo_solid.common(box(_rr[0], _rr[2], -0.1, t_front + 0.1, _rr[1], _rr[3])).Volume
_gap = _lb.XMin - _rr[2] if _lb.XMin > _rr[2] else (_rr[0] - _lb.XMax if _rr[0] > _lb.XMax else -1.0)
report.append("LOGO vs radar skin: skin x %.1f..%.1f (z %.1f..%.1f), engraving x %.1f..%.1f -> bbox %s, engraved volume inside the thin skin %.4f mm3 %s"
              % (_rr[0], _rr[2], _rr[1], _rr[3], _lb.XMin, _lb.XMax, "clear by %.1f mm" % _gap if _gap > 0 else "overlaps",
                 _skin_vol, "OK (no stroke over the 0.8 mm skin)" if _skin_vol < 1e-4 else "<-- CHECK a stroke lies over the thin skin"))

# ----------------------------------------------------------------------------- USB-C PORT TEST PIECE
# A cut-out around the USB-C port that keeps the front wall (front face at y = 0) as the datum, so the hole position
# relative to the front (front edge y 4.35, rear y 11.35, hole 13 x 7 mm) can be test-printed without printing the whole
# front shell. Cut from the finished shell: x 42..50 (right side wall), y 0..14 (front wall + port + 2.6 mm behind it),
# z 54..76 (port + top wall for stiffness). Printed like the shell: front face down.
usb_test = shell.common(box(42.0, 50.0, 0.0, 14.0, 54.0, H))

# ----------------------------------------------------------------------------- document + export
stl_dir = os.path.abspath(os.path.join(here, "..", "stl"))
os.makedirs(stl_dir, exist_ok=True)
doc = App.newDocument("SniffyHousingV2")
def add(name, shape):
    o = doc.addObject("Part::Feature", name)
    o.Shape = shape
    return o
add("FrontShell", shell)
add("BackCover", cover)
for n_, m_ in mock.items():
    add("MOCK_" + n_, m_)
add("MOCK_usb_plug", plug)
sheet = doc.addObject("Spreadsheet::Sheet", "Parameters")
for r, (k, v) in enumerate(P.items(), start=1):
    sheet.set("A%d" % r, k)
    sheet.set("B%d" % r, str(v))
doc.recompute()
doc.saveAs(os.path.join(here, "sniffy_housing_v2.FCStd"))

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

export("sniffy2_front_shell", shell, 90, (0, 0, 0))          # front face down (as v0.2)
export("sniffy2_back_cover", cover, -90, (0, 0, D))          # outer face down
_sp = disp_support.copy()
_sp.rotate(V(0, 0, 0), V(1, 0, 0), -90)                      # y up, carrier side on the bed: the pegs at the module end point up
_b = _sp.BoundBox
export("sniffy2_disp_support", _sp, 0, (-(_b.XMin + _b.XMax) / 2, -_b.YMin, -_b.ZMin))
export("sniffy2_usb_port_test", usb_test, 90, (0, 0, 0))      # same orientation as the shell: front face down
# CI counts these lines ("valid=True") to make sure every part was built - keep them
for _n_, _s_ in (("shell", shell), ("cover", cover), ("disp_support", disp_support), ("usb_test", usb_test)):
    report.append("PART %s valid=%s volume %.0f mm3 (%.0f g PLA)" % (_n_, _s_.isValid(), _s_.Volume, _s_.Volume * 1.24e-3))
print("\n".join(report))
