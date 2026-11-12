# Sniffy housing v0.2 – parametric FreeCAD model (run headless, see README.md in this folder)
#
#   cd hardware/freecad && /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd build_housing.py
#
# Coordinates (body frame): X = width (centred on 0), Y = depth (0 = FRONT face, +Y = towards the back),
# Z = height (0 = bottom). Units: mm.
#
# Layout (front view, top -> bottom):
#   "forehead" strip : LD2410C radar + BH1750 (flat behind the front wall) + ESP32-C3 standing on its long edge
#                      against the right side wall (USB-C towards the back, dupont connectors pointing at the centre)
#   display pocket   : WeAct 2.13" e-paper module (PCB 72 x 30; cable via the small white connector, 2x4 header unused)
#   bottom chamber   : SCD40 (coolest spot, fresh air enters here)
# Airflow: bottom slots + rear-bottom slots -> past SCD40 -> up behind the display -> top slots.
#
# Wiring is DUPONT everywhere (v1): the script checks connector stacks + wire-bend zones against the housing.
# ALL COMPONENT DIMENSIONS ARE ASSUMPTIONS unless marked (USER); measure with calipers (docs/enclosure.md).
import math
import os

import FreeCAD as App
import Part
import Mesh
from FreeCAD import Vector as V

# ----------------------------------------------------------------------------- parameters
P = dict(
    # housing
    W=94.0, H=76.0, D=30.0,          # outer size
    Ds=28.0,                         # depth of the front shell (back cover occupies Ds..D)
    wall=2.4, t_front=2.0, t_back=2.0,
    R=6.0, edge_ch=1.0,              # corner radius (around Y); 45-deg chamfer on the front/back edge (bed side when printed: a fillet there droops)
    # display module: WeAct 2.13" PCB 72 x 30 x 1.6, PCB + e-paper 3.1 mm thick (USER).
    # MEASURED from the owner's caliper/ruler photos (round 32): glass incl. white tail 57.4 x 27.6, its centre 1.1 mm towards the
    # header end; the thin black frame drawn on the e-paper (= the visible bounding box, where the window must stop) is 50.3 x 25.0,
    # its centre 2.8 mm towards the header end (both +-0.5 mm).
    pcb_w=72.0, pcb_h=30.0, pcb_t=1.6,
    panel_w=57.4, panel_h=27.6, panel_t=1.5, panel_dx_hdr=1.1,
    frame_w=50.3, frame_h=25.0, frame_dx_hdr=2.8, frame_dz=0.0, win_inset=0.25,   # window = frame - win_inset on every side
    hdr_dir=-1,       # module orientation AS BUILT: header end towards -X, flex/FPC towards +X (content upside down -> display_rotation)
    pocket_clear=0.25, disp_top_gap=24.0,
    # display cable (USER): the 2x4 pin header is NOT used. A small white 8-pin connector sits on the BACK of the PCB:
    # its right side (seen from the back) is 26 mm from the PCB's left edge (seen from the back) = 26 mm from the
    # right edge as seen from the front; it is 3 mm tall; the cable leaves to the right (seen from the back) = towards
    # the display side (-X in the housing). The cable ends in 8 dupont connectors at the ESP32 side.
    disp_conn_edge=26.0, disp_conn_h=3.0, disp_conn_depth=5.2, disp_conn_l=16.0, disp_plug_len=6.0,   # depth/length from the photo (8 pins, 2.0 mm pitch), plug length ASSUMED
    # display pressure blades on the back cover, on the bare top strip of the module back (u = mm from the photo's left edge, v = mm from the top edge)
    # (u = mm from the HEADER end, v = mm from the photo's top edge; v = 26.5 is the bare strip along the other long edge)
    dblade_u=(12.0, 45.0), dblade_v=26.5, dblade_w=6.0, dblade_t=1.2,
    # forehead strip
    strip_zc_from_top=12.4,
    # order along X (left -> right): BH1750 (against the left wall), LD2410C, free space, ESP32. Both boards are pushed in from
    # the back into a locating pocket and held by a pressure blade on the back cover.
    bh_x=-10.5, bh_sensor_u=12.0, bh_w=18.4, bh_h=14.1, bh_t=1.6, bh_win_d=5.0,                       # BH1750 GY-302; light window = through hole
    bh_blade_w=4.0, bh_blade_t=1.2, bh_blade_dz=4.6,                                 # blade on a bare spot (parts sit on the centre line)
    radar_x=-33.25, radar_w=22.0, radar_h=16.0, radar_t=1.0, radar_skin=0.8,       # LD2410C: radar window skin thickness (0.8 mm default, 1.2 mm was thicker)
    radar_hdr_from_left=3.6, radar_hdr_edge=0.5,                                  # header x-offset / distance to the top edge (photo, board seen from the component side)
    radar_bar_w=5.5, radar_bar_t=1.2, radar_bar_dz=0.4,                           # pressure blade on the back cover (bare strip under the silkscreen text)
    brail_leg=1.2, brail_clear=0.2,                                                   # board pocket legs (thickness, clearance)
    esp_fit=0.2,                                                                       # FDM sliding clearance around the ESP32 board
    esp_w=18.0, esp_l=22.52, esp_t=1.05, esp_top=3.4, esp_side_gap=0.6,   # ESP32-C3 SuperMini (long edge = 18 -> Z); MEASURED (owner, round 39): PCB ~1.1, USB-C + PCB 4.5 -> 3.4 above the PCB, antenna + PCB 2.2
    esp_hdr_rows=8,                  # 2 x 8 pin header, pins pointing at the housing centre
    # SCD40 breakout: 22.1 x 13.9 mm (measured with calipers, docs/measurements.md), 4 pads on one short edge.
    # It lies against the front wall like the other sensors, chip facing the BACK, header end at the low-x side (wires go up
    # through the divider notch at x ~ 11); a pressure blade from the back cover holds it.
    scd_w=22.1, scd_h=13.9, scd_t=1.6, scd_chip=10.1, scd_chip_h=6.5,
    scd_x0=9.0, scd_hdr_u=1.2, scd_chip_u=15.6,                  # board x start, header row / chip centre distance from the header end
    scd_blade_u=7.3, scd_blade_w=2.5, scd_blade_l=5.0,           # blade on the bare strip between the pads and the chip
    # SHT40 breakout (main temperature / humidity sensor) in its OWN compartment at the other end of the lower chamber, away from the
    # SCD40 and from the electronics above the divider. Board 13.0 x 10.0 mm ESTIMATED from the owner's photos of both faces (pad
    # pitch 2.54 mm as scale, +-0.3 mm). 4-pin header (SDA SCL GND VIN) along the 10 mm edge (row along Z); chip U1 (~2 x 1.6 mm,
    # 0.5 mm tall) 11.2 mm from the header edge and 3.1 mm from the SDA-side edge, i.e. 1.8 mm from the far end and 1.9 mm off-centre
    # towards SDA; R1/R2/C1 (0.6 mm) sit 5-8 mm from the header edge; a 3.3 mm cut-out in the far corner on the VIN side.
    # Mounted chip facing the back, header towards +X, SDA at low Z.
    sht_w=13.6, sht_h=10.7, sht_t=1.6, sht_clear=0.5,   # board 13.6 x 10.7 (caliper photos, round 62: jaw gap 13.3-13.8 x 10.5-10.8), pocket clearance 0.5
    sht_chip=2.0, sht_chip_h=0.8, sht_chip_dz=-1.9,
    sht_x0=-36.0, sht_hdr_u=1.2, sht_chip_u=2.4,                 # board x start, header row distance from the right end, chip centre from the left end
    sht_blade_u=7.1, sht_blade_dz=3.2, sht_blade_w=2.5, sht_blade_l=4.0,   # pressure blade on the bare area beside C1 (6.5 mm from the header edge)
    part_x=-12.0, part_t=1.6, part_floor_gap=0.4,                # partition wall (part of the divider) between SHT40 and SCD40 compartments
    # Soldered header pins stick out of the sensor boards on the side that faces the front wall (tail + solder blob): the board is lifted
    # by pin_lift on the edge opposite the header (ledge) so that it lies parallel to the wall. ESTIMATED by the owner at 1.5 mm (tail + blob beyond the PCB).
    pin_lift=1.5, ledge_w=1.6, bh_bump=0.3,
    # ESP32 stick: spring arm on the pin side that keeps the board against its wall rails while it is slid in
    # Triangular (tapered) arm: thick root at the front wall, thin tip. stick_gap leaves room for thick solder blobs on the header
    # (they push the board away from its wall rails, towards the arm); the ridge is taller by the same amount, so the preload stays 0.4 mm.
    stick_t=2.0, stick_t_root=3.4, stick_h=6.0, stick_h_root=10.0, stick_bump=1.3, stick_gap=0.9,
    esp_blob=2.2,                    # MEASURED (side photo with ruler, round 41): tallest tail + solder blob stick out 2.2 mm beyond the ESP32 component face
    # dupont model (worst case: straight header + female housing)
    HDR=2.9, DUP=14.0, BEND=6.0,
    # engraved name on the front plate (blind recess, never through the wall)
    logo_text="Sniffy", logo_size=9.0, logo_depth=0.6, logo_text_x=0.0, logo_text_z=12.0, logo_steps=6,   # V-carved: 45-deg walls in logo_steps steps
    logo_dog=True, logo_dog_stroke=0.8, logo_eye_gap=12.0,   # peeking dog above the display window (logo_peek.py); its left eye = the light hole
    # vents
    slot=1.6, slot_pitch=3.6,
    # SCD40 chamber: divider plate above the sensor, wire slot for its 4 dupont wires
    div_z=26.0, div_t=1.6, div_y0=5.7, div_fit=0.15,   # removable divider plate, slides in from the back
    rail_d=2.0, rail_t=1.2,                           # guide rails on the inner wall (above + below the divider); the wall itself stays solid
    div_slot_x0=9.2, div_slot_x1=12.8, div_slot_y0=8.0,            # wire notch (open to the back edge)
    side_rows=5, side_z0=7.5, side_y0=19.5, side_y1=26.5,         # SCD40 chamber slots in the side walls (behind the stand arms)
    scd_side_extra=0,                                                   # extra side slot rows for SCD40 chamber (0..3, each row adds 2 slots = 2*slot*(side_y1-side_y0) mm2)
    # snap fit
    # Snap arms (round 45): the old tongues were cantilevers along Y = the print's vertical axis, so they bent ACROSS the layers
    # (strain 1.9 %, they snapped off). The new arms are thin walls that run ALONG the cover plate (in the layer plane) and bend in
    # the plane of the layers: the filaments take the bending (strain ~0.7 %). Each arm hangs on a thick root post, the plate around
    # it is slotted. tongue_len = height of the arm above the plate (y), tongue_t = arm thickness, tongue_h = height of the shell grooves.
    tongue_len=8.0, tongue_h=22.0, tongue_t=1.6, bump=0.6, tongue_dz=3.5,
    arm_len_side=14.0, arm_len_tb=12.0, arm_len_bot=11.0, arm_post=3.0, arm_slot=1.2, arm_slot_out=0.8,
    snap_top_x=(1.0, 7.0), snap_bot_x=(-4.0, 4.0),                           # bump span of the top/bottom arms (top: gap in the vents, clear of all dupont stacks)
    disp_rim_up=3.5,                                                         # height of the display pocket's corner brackets above the PCB's back face (was 0.4); stays below the cable lanes at y = 9
    snap_preload=0.2,                                                        # the groove's back edge sits this much into the bump's release ramp: the cover is pulled in and clamped
    # Sensor clips (round 65): the pressure blades on the back cover are gone. Every sensor board is held by a small printed fork clip that
    # is pushed into its pocket AFTER the board is placed (and before/after the wires, it does not touch them): a bar with pads on bare spots
    # of the board and two thin prongs whose hooks snap into notches in the pocket walls. Printed on its side (prongs bend IN the layer plane).
    clip_w=2.8, clip_foot=1.6, clip_tb=1.8, clip_b=1.0, clip_Lp=7.0, clip_c=0.2, clip_bump=0.6, clip_pre=0.4,
    clip_notch=0.7, clip_boss=0.9, clip_post=3.4, clip_rim=11.0,
    rim_up=5.0,                                                              # height of the BH1750 / LD2410C pocket walls above the board's back face (was 2.5 / 3.0)
    blade_gap=0.5,                                                           # clearance between a pressure blade and the board (covers +-0.5 mm of header-tail tolerance)
    pry_w=10.0, pry_h=1.5, pry_d=1.0,                                        # coin notch at the bottom edge of the cover
    # accessories: wall bracket, cable clip, BH1750 stop clip
    wall_gap=21.0, wplate_t=4.0, wscrew_d=4.5, wscrew_head=8.5, wscrew_x=25.0,
    clip_h=5.0, clip_t=1.6, clip_cable_d=4.2, clip_open=3.0, clip_z=14.0,
    # tilt stand (pivot_z should equal the centre-of-mass height printed in the STABILITY report)
    pivot_z=39.0, pivot_y=10.0, gap_bottom=5.0, arm_preload=1.0, pin_r=2.5, hole_clear=0.3,
    pin_head_r=4.5, pin_head_t=1.2, pin_press=0.05,   # separate pivot pins (printed upright): press fit in the arm, turn in the body
    det_r=7.0, det_step=10.0, det_range=40.0,          # tilt detents: ring of radial V-grooves in the body side walls ...
    det_w=1.2, det_depth=0.4, det_len=2.2,
    nub_w=1.0, nub_h=0.35,                             # ... and 2 radial V-ridges on each arm (above + below the pin)
    boss_r=4.5, boss_t=3.0,
    arm_t=3.2, arm_w=16.0, base_d=96.0, base_t=6.0,
    stud_r=4.0, stud_wall=1.5, stud_slot=1.8, head_over=0.6, head_h=1.6,   # swivel: hollow slotted snap stud on the base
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
inner_x = W / 2 - wall                         # inner face of the side walls
pocket_w, pocket_h = pcb_w + 2 * pocket_clear, pcb_h + 2 * pocket_clear
panel_dx = hdr_dir * panel_dx_hdr               # glass centre relative to the PCB centre (towards the header end)
frame_dx = hdr_dir * frame_dx_hdr               # visible frame centre relative to the PCB centre
module_x = -frame_dx                            # shift the module so the visible frame (= the window) is centred on the front
disp_zc = H - disp_top_gap - pocket_h / 2
strip_zc = H - strip_zc_from_top
bh_y0 = t_front + pin_lift                       # board planes of the sensors (lifted off the front wall by the header tails)
bh_y1 = bh_y0 + bh_t
radar_y0 = t_front + pin_lift
radar_y1 = radar_y0 + radar_t
panel_y0, panel_y1 = t_front, t_front + panel_t
pcb_y0, pcb_y1 = panel_y1, panel_y1 + pcb_t
def xu(u):                                      # housing x of the point u mm from the HEADER end along the PCB length
    return module_x + hdr_dir * (pcb_w / 2 - u)
def zv(v):                                      # housing z of the point v mm from the top edge of the owner's back-of-PCB photo
    return disp_zc + hdr_dir * (pcb_h / 2 - v)
frame_zc = disp_zc + frame_dz

# ESP32-C3 standing on its long edge against the right wall: components face the wall, pins face the centre
esp_xp = inner_x - esp_side_gap - esp_top - esp_t      # pin-side plane of the board (the blobs fit between the board and the rails, which are 1.8 mm thick)
esp_z1 = H - wall - 1.2                                # top long edge
esp_z0 = esp_z1 - esp_w
esp_zc = (esp_z0 + esp_z1) / 2
esp_y1 = Ds - 0.2
esp_y0 = esp_y1 - esp_l
usb_xc = esp_xp + esp_t + esp_top / 2

# ----------------------------------------------------------------------------- FRONT SHELL
outer = outline(0, Ds, 0)
inner = fillet_y(box(-inner_x, inner_x, t_front, Ds + 1, wall, H - wall), R - wall)
shell = outer.cut(inner)

ribs = []
# display module pocket: corner brackets (long legs, keep clear of the pivot bosses)
_cb = corner_brackets(module_x, disp_zc, pocket_w, pocket_h, 8, 1.2, t_front - 0.05, pcb_y1 + disp_rim_up)
# the divider plate (z = div_z, y >= div_y0) slides past the lower corner brackets: where they reach its height they stay low (0.25 below the plate's front edge)
_div_clear = box(-W, W, div_y0 - 0.25, Ds, div_z - 1.0, div_z + div_t + 1.0)
ribs += [_b.cut(_div_clear) for _b in _cb]
# BH1750 (header on the back, so no rails can slide over it): locating pocket, board pushed in from the back, held down by a
# pressure blade on the back cover. Legs along the long edges + the left housing wall + a right stop wall (shared with the radar pocket).
bl, br_ = bh_x - bh_w / 2 - 0.3, bh_x + bh_w / 2 + 0.3
y_bh = bh_y1 + clip_rim
for sz in (-1, 1):
    z_in = strip_zc + sz * (bh_h / 2 + brail_clear)
    za, zb = sorted((z_in, z_in + sz * brail_leg))
    ribs.append(box(bl, br_, t_front - 0.05, y_bh, za, zb))
ribs.append(box(br_ - 0.05, br_ + 1.2, t_front - 0.05, y_bh,
                strip_zc - bh_h / 2 - brail_clear - brail_leg, strip_zc + bh_h / 2 + brail_clear + brail_leg))
# left stop wall (the board could slide to the -X side, where the radar pocket is not adjacent) + a small locating bump on it
ribs.append(box(bl - 1.2, bl + 0.05, t_front - 0.05, y_bh,
                strip_zc - bh_h / 2 - brail_clear - brail_leg, strip_zc + bh_h / 2 + brail_clear + brail_leg))
# ledge under the far (non-header) end of the board: the header tails lift the header end by pin_lift, so this end is lifted too
ribs.append(box(bh_x - bh_w / 2, bh_x - bh_w / 2 + ledge_w, t_front - 0.05, bh_y0, strip_zc - bh_h / 2 + 1.0, strip_zc + bh_h / 2 - 1.0))
# LD2410C: NO lips (the photo shows a header body, a crystal and other parts within ~1 mm of the edges). Locating tray: legs along
# the top/bottom edges + stop blocks at both ends; pushed in from the back and held by a pressure blade on the back cover.
rl, rr = radar_x - radar_w / 2 - 0.3, radar_x + radar_w / 2 + 0.3
y_tray = radar_y1 + clip_rim
for sz in (-1, 1):
    z_in = strip_zc + sz * (radar_h / 2 + brail_clear)
    za, zb = sorted((z_in, z_in + sz * brail_leg))
    ribs.append(box(rl, rr, t_front - 0.05, y_tray, za, zb))                                   # leg along the long edge
    ha, hb = sorted((z_in, strip_zc + sz * (bh_h / 2 + 0.1)))
    ribs.append(box(rl - 1.2, rl + 0.05, t_front - 0.05, y_tray, ha, hb))                       # left stop block
    ribs.append(box(rr - 0.05, rr + 1.2, t_front - 0.05, y_tray, ha, hb))                       # right stop block
# ledge under the long edge opposite the header (the header tails lift the header edge by pin_lift); 1 mm wide: stays clear of the skin recess
ribs.append(box(radar_x - radar_w / 2 + 1.5, radar_x + radar_w / 2 - 1.5, t_front - 0.05, radar_y0, strip_zc - radar_h / 2, strip_zc - radar_h / 2 + 1.0))
# ESP32-C3 (pins + dupont on both long edges, so no edge rails): the board slides in from the back along -Y and is held by
#  - 2 stand-off rails on the component side (esp_fit gap), a ledge below and a cap above (z); all run to the front wall,
#    so they print as columns (shell is printed front-face-down),
#  - 2 rigid lips at the front end (pin side) + 2 matching lips on the back cover (x, pull-off of dupont connectors),
#  - the front arms (y stop) and the back cover (rear stop).
for zz in (esp_z1 - 1.0, esp_z0):
    ribs.append(box(esp_xp + esp_t + esp_blob + esp_fit, inner_x + 0.05, t_front - 0.05, esp_y1, zz, zz + 1.0))
for zz in (esp_z1 - 1.5, esp_z0):
    ribs.append(box(esp_xp - 1.0, inner_x + 0.05, t_front - 0.05, esp_y0 - 0.2, zz, zz + 1.5))        # front arm (runs to the front wall)
    ribs.append(box(esp_xp - 1.0, esp_xp - esp_fit, esp_y0 - 0.2 - 1.4, esp_y0 + 0.8, zz, zz + 1.5))  # lip over the board end
ribs.append(box(esp_xp - 0.8, inner_x + 0.05, t_front - 0.05, esp_y1, esp_z0 - 1.2, esp_z0 - esp_fit))      # ledge below the board (runs to the front wall: no overhang when printed)
ribs.append(box(esp_xp - 0.8, inner_x + 0.05, t_front - 0.05, esp_y1, esp_z1 + esp_fit, H - wall + 0.05))    # cap above the board (runs to the front wall)
# ESP32 "stick": a thin spring arm on the PIN side, between the two header rows, rooted on the front wall (a fin: prints as a
# column). While the board is slid in from the back, a small ridge on the arm presses it against the stand-off rails, so it
# cannot tip over towards the middle of the case. The ridge (flexing contact) is fused at the very end (flex_bumps).
stick_x1 = esp_xp - stick_gap
stick_y1 = esp_y1 - 2.0
stick_z0, stick_z1 = esp_zc - stick_h / 2, esp_zc + stick_h / 2
def _stick_rect(y, t, h):
    return Part.makePolygon([V(stick_x1, y, esp_zc - h / 2), V(stick_x1 - t, y, esp_zc - h / 2), V(stick_x1 - t, y, esp_zc + h / 2),
                             V(stick_x1, y, esp_zc + h / 2), V(stick_x1, y, esp_zc - h / 2)])
# triangular arm: root (front wall) stick_t_root x stick_h_root, tip stick_t x stick_h; the face towards the board stays flat
stick_solid = Part.makeLoft([_stick_rect(t_front - 0.05, stick_t_root, stick_h_root), _stick_rect(stick_y1, stick_t, stick_h)], True, True)
ribs.append(stick_solid)
_yb = stick_y1 - 5.0
flex_bumps = [prism_xy([(stick_x1 - 0.05, _yb), (stick_x1 + stick_bump, _yb + 0.4), (stick_x1 + stick_bump, _yb + 1.2),
                        (stick_x1 - 0.05, _yb + 4.0)], stick_z0, stick_z1)]
# BH1750 locating bump on the -X stop wall (touches the board's end edge; lead-in on the back side)
_bx_f, _bx_t = bl + 0.05, bl + 0.3 + 0.05
flex_bumps.append(prism_xy([(_bx_f, bh_y0 + 0.1), (_bx_t, bh_y0 + 0.1), (_bx_t, bh_y1 + 0.2), (_bx_f, bh_y1 + 1.2)], strip_zc - 2.5, strip_zc + 2.5))
# SCD40: locating pocket against the front wall (chip faces the back): top leg, left/right stop walls; the floor supports it
scd_y0, scd_y1 = t_front + pin_lift, t_front + pin_lift + scd_t
scd_z0 = wall + 0.2
scd_zc = scd_z0 + scd_h / 2
scd_x1 = scd_x0 + scd_w
scd_hx = scd_x0 + scd_hdr_u                        # x of the header pin row (the wires go straight up through the divider notch)
y_scd = scd_y1 + 2.5
ribs.append(box(scd_x0 - 0.2, scd_x1 + 0.2, t_front - 0.05, y_scd, scd_z0 + scd_h + 0.2, scd_z0 + scd_h + 0.2 + 1.2))   # top leg
ribs.append(box(scd_x0 - 0.2 - 1.2, scd_x0 - 0.2 + 0.05, t_front - 0.05, y_scd, wall - 0.05, scd_z0 + scd_h + 1.4))      # left stop
ribs.append(box(scd_x1 + 0.2 - 0.05, scd_x1 + 0.2 + 1.2, t_front - 0.05, y_scd, wall - 0.05, scd_z0 + scd_h + 1.4))      # right stop
# SHT40: own pocket, same scheme as the SCD40 (chip faces the back, top leg + left/right stops, floor below)
sht_y0, sht_y1 = t_front + pin_lift, t_front + pin_lift + sht_t
sht_z0 = wall + 0.2
sht_zc = sht_z0 + sht_h / 2
sht_x1 = sht_x0 + sht_w
sht_hx = sht_x1 - sht_hdr_u
y_sht = sht_y1 + 2.5
ribs.append(box(sht_x0 - sht_clear, sht_x1 + sht_clear, t_front - 0.05, y_sht, sht_z0 + sht_h + sht_clear, sht_z0 + sht_h + sht_clear + 1.2))
ribs.append(box(sht_x0 - sht_clear - 1.2, sht_x0 - sht_clear + 0.05, t_front - 0.05, y_sht, wall - 0.05, sht_z0 + sht_h + sht_clear + 1.2))
ribs.append(box(sht_x1 + sht_clear - 0.05, sht_x1 + sht_clear + 1.2, t_front - 0.05, y_sht, wall - 0.05, sht_z0 + sht_h + sht_clear + 1.2))
# ledges under the end opposite the header (header tails lift the header end by pin_lift)
ribs.append(box(scd_x1 - ledge_w, scd_x1, t_front - 0.05, scd_y0, scd_z0 + 0.8, scd_z0 + scd_h - 0.8))
ribs.append(box(sht_x0, sht_x0 + ledge_w, t_front - 0.05, sht_y0, sht_z0 + 0.8, sht_z0 + sht_h - 0.8))
# ----------------------------------------------------------------------------- SENSOR CLIPS
def make_clip(axis, c_w, y1, wl, wu, pads, wdt, foot):
    """fork clip between two opposite walls (inner faces at wl and wu along the engagement axis), board back face at y1.
    axis 'z': walls at z = wl / wu, the clip is extruded wdt along X around x = c_w. axis 'x': walls at x = wl / wu, extruded wdt along Z around z = c_w.
    pads = [(position along the engagement axis, size)]. Returns (clip, core without hooks, notch cuts for the shell)."""
    a0, a1 = c_w - wdt / 2, c_w + wdt / 2
    if axis == "z":
        bx = lambda y0, y1_, u0, u1: box(a0, a1, y0, y1_, u0, u1)
    else:
        bx = lambda y0, y1_, u0, u1: box(u0, u1, y0, y1_, a0, a1)
    yb0 = y1 + foot
    ybt = yb0 + clip_tb
    ytip = ybt + clip_Lp
    lo_o, hi_o = wl + clip_c, wu - clip_c
    lo_i, hi_i = lo_o + clip_b, hi_o - clip_b
    um = (lo_o + hi_o) / 2
    core = [bx(yb0, ybt, lo_o, hi_o), bx(yb0, ytip, lo_o, lo_i), bx(yb0, ytip, hi_i, hi_o),                       # bar + 2 prongs
            bx(ybt - 0.05, ytip - 0.8, um - 0.8, um + 0.8), bx(ytip - 0.8, ytip, um - 3.0, um + 3.0)]            # handle (to pull the clip out)
    core += [bx(y1, yb0 + 0.05, uc_ - us_ / 2, uc_ + us_ / 2) for uc_, us_ in pads]                                # pads on bare spots of the board
    yh0 = ytip - 2.7
    hooks = []
    for uf, sg in ((lo_o, -1), (hi_o, +1)):
        pts = [(uf - sg * 0.05, yh0), (uf + sg * clip_bump, yh0 + 1.4), (uf + sg * clip_bump, yh0 + 1.8), (uf - sg * 0.05, yh0 + 2.7)]
        if axis == "z":
            wire = Part.makePolygon([V(a0, y_, u_) for u_, y_ in pts] + [V(a0, pts[0][1], pts[0][0])])
            hooks.append(Part.Face(wire).extrude(V(wdt, 0, 0)))
        else:
            wire = Part.makePolygon([V(u_, y_, a0) for u_, y_ in pts] + [V(pts[0][0], pts[0][1], a0)])
            hooks.append(Part.Face(wire).extrude(V(0, 0, wdt)))
    core_s = fuse_all(core[0], core[1:])
    full = fuse_all(core_s, hooks)
    # notches: front edge below the hook, back edge clip_pre INTO the hook's release ramp (the ramp meets the wall plane at yh0 + 2.4):
    # the prongs then push the clip down onto the board
    yn0, yn1 = yh0 + 0.2, yh0 + 2.4 - clip_pre
    if axis == "z":
        cuts_ = [box(a0 - 0.6, a1 + 0.6, yn0, yn1, wl - clip_notch, wl + 0.02), box(a0 - 0.6, a1 + 0.6, yn0, yn1, wu - 0.02, wu + clip_notch)]
    else:
        cuts_ = [box(wl - clip_notch, wl + 0.02, yn0, yn1, a0 - 0.6, a1 + 0.6), box(wu - 0.02, wu + clip_notch, yn0, yn1, a0 - 0.6, a1 + 0.6)]
    return full, core_s, cuts_

clips, clip_cores, clip_cuts, clip_x = {}, {}, [], {}
def add_clip(name, axis, c_w, y1, wl, wu, pads, mode, wdt=clip_w, foot=clip_foot, margin=1.2, tw=None):
    """mode 'legs': both walls are pocket legs (local bosses); 'floor': lower wall = shell floor, upper wall = pocket top leg (local tower);
    'towers': both walls get a local tower (display: the end walls of the pocket)"""
    full, core_s, cuts_ = make_clip(axis, c_w, y1, wl, wu, pads, wdt, foot)
    clips[name], clip_cores[name] = full, core_s
    clip_cuts.extend(cuts_)
    clip_x[name] = (c_w - wdt / 2, c_w + wdt / 2) if axis == "z" else None
    ya, yt = t_front - 0.05, y1 + clip_rim
    a0, a1 = c_w - wdt / 2 - margin, c_w + wdt / 2 + margin
    th = clip_post                                     # support thickness behind the notch = the root thickness of the ESP32 stick arm (stick_t_root)
    tl, tr = tw if tw else (th, th)                     # thickness of the end towers ('towers' mode)
    if axis == "z":
        if mode == "legs":
            ribs.append(box(a0, a1, ya, yt, wu + 1.15, wu + th))
            ribs.append(box(a0, a1, ya, yt, wl - th, wl - 1.15))
        else:
            ribs.append(box(a0, a1, ya, yt, wu, wu + th))
    else:
        ribs.append(box(wl - tl, wl, ya, yt, a0, a1))
        ribs.append(box(wu, wu + tr, ya, yt, a0, a1))

add_clip("bh1750", "z", bh_x, bh_y1, strip_zc - (bh_h / 2 + brail_clear), strip_zc + (bh_h / 2 + brail_clear),
         [(strip_zc + bh_blade_dz, 2.0), (strip_zc - bh_blade_dz, 2.0)], "legs")
# LD2410C: a HORIZONTAL bar along the board across the middle, 1.6 mm above the PCB (clears all parts, max 1.3 mm), three pads on bare spots (photo), its
# prongs hook into the pocket's end walls: the left side wall of the shell and the BH1750 pocket's stop wall (a 0.8 mm tower closes the gap to it)
add_clip("radar", "x", strip_zc + radar_h / 2 - 9.4, radar_y1, -inner_x, rr,
         [(radar_x + radar_w / 2 - xc_, sz_) for xc_, sz_ in ((7.6, 2.0), (12.9, 1.8), (16.2, 1.4))], "towers",
         wdt=2.2, foot=clip_foot, margin=0.7, tw=(1.2, 0.8))   # left: the 2.4 mm side wall itself; right: 0.8 mm, limited by the BH1750 pocket
add_clip("scd40", "z", scd_x0 + scd_blade_u, scd_y1, wall, scd_z0 + scd_h + 0.2, [(scd_zc, 3.0)], "floor")
add_clip("sht40", "z", sht_x0 + sht_blade_u, sht_y1, wall, sht_z0 + sht_h + sht_clear, [(sht_zc + sht_blade_dz, 2.4)], "floor")
# e-paper module: two long bars along X in the bare bands near the top and the bottom edge of the PCB (the divider plate sits between them,
# so the bottom bar stays below z = 25), their prongs hook into the end walls of the pocket (the vertical legs of the corner brackets)
_exl, _exr = module_x - pocket_w / 2, module_x + pocket_w / 2
add_clip("disp_top", "x", zv(26.5), pcb_y1, _exl, _exr, [(xu(12), 2.0), (xu(45), 2.0)], "towers", wdt=3.0, foot=1.0, margin=1.2)
add_clip("disp_bot", "x", disp_zc - pocket_h / 2 + 2.0, pcb_y1, _exl, _exr, [(xu(12), 2.0), (xu(45), 2.0)], "towers", wdt=3.0, foot=1.0, margin=0.7)

# pivot bosses
for s in (-1, 1):
    xi = s * inner_x
    xa, xb = sorted((xi + s * 0.05, xi - s * boss_t))
    ribs.append(box(xa, xb, pivot_y - boss_r, pivot_y + boss_r, pivot_z - boss_r, pivot_z + boss_r))
    ribs.append(gusset_xy(s * (inner_x + 0.05), s * (inner_x - boss_t), pivot_y - boss_r + 0.01,
                          pivot_z - boss_r, pivot_z + boss_r, t_front - 0.05))                            # print support (45 deg)
# divider guide rails: two small ribs per side wall (above and below the divider), open to the back
for s_ in (-1, 1):
    xa, xb = sorted((s_ * (inner_x + 0.05), s_ * (inner_x - rail_d)))
    ribs.append(box(xa, xb, t_front - 0.05, Ds, div_z - div_fit - rail_t, div_z - div_fit))           # run to the front wall:
    ribs.append(box(xa, xb, t_front - 0.05, Ds, div_z + div_t + div_fit, div_z + div_t + div_fit + rail_t))   # columns when printed
shell = fuse_all(shell, ribs)

cuts = list(clip_cuts)
# display window = the visible frame drawn on the e-paper (measured) minus win_inset, centred on the front
win_hw, win_hh = frame_w / 2 - win_inset, frame_h / 2 - win_inset
cuts.append(box(-win_hw, win_hw, -1, t_front + 0.6, frame_zc - win_hh, frame_zc + win_hh))
# radar thin skin (recess from the inside leaving radar_skin of plastic)
cuts.append(box(radar_x - 10, radar_x + 10, radar_skin, t_front + 0.6, strip_zc - 7, strip_zc + 7))
# light window: a real through hole (the 0.5 mm white skin was not transparent enough)
bh_hole_x = bh_x + bh_w / 2 - bh_sensor_u                # the sensor chip sits bh_sensor_u mm from the header edge (caliper photo)
cuts.append(cyl_y(bh_hole_x, strip_zc, bh_win_d / 2, -1, t_front + 0.6))
# SCD40 chamber ventilation slots in the side walls (rear part only: the stand arms cover y = 2..18)
# base rows + optional extra rows from scd_side_extra (each extra row adds 2 slots per side, spaced by slot_pitch)
total_side_rows = side_rows + scd_side_extra
for i in range(total_side_rows):
    z0 = side_z0 + i * slot_pitch
    for s in (-1, 1):
        xa, xb = sorted((s * (inner_x - 0.05), s * (W / 2 + 0.1)))
        cuts.append(box(xa, xb, side_y0, side_y1, z0, z0 + slot))
# Top outlet and bottom intake slots run FRONT-TO-BACK (along Y = the printer's vertical axis when the shell is printed front-face-down),
# so they are vertical slits that print without supports. (Slots running left-to-right would need 50 mm bridges.)
def slot_columns(x0, x1):
    """x positions of slot columns packed between x0 and x1 (each column is `slot` wide, pitch `slot_pitch`)"""
    n = int((x1 - x0 + (slot_pitch - slot)) / slot_pitch)
    return [x0 + i * slot_pitch for i in range(n)]
top_cols = slot_columns(-40, 0) + slot_columns(10, 38)        # above the radar/BH1750 and above the ESP32 (hottest board); gap = top snap groove
bot_cols = slot_columns(-38, -19) + slot_columns(19, 38)      # left/right of the SCD40 posts
bot_cols = [c_ for c_ in bot_cols if not (c_ + slot > clip_x['sht40'][0] - 0.8 and c_ < clip_x['sht40'][1] + 0.8)]   # the SHT40 clip's floor notch sits here
top_y0, top_y1, bot_y0, bot_y1 = 6.5, 24.0, 5.0, 24.0         # stay clear of the cover lips (y >= 25) and the rails (y <= 6)
for xc in top_cols:
    cuts.append(box(xc, xc + slot, top_y0, top_y1, H - wall - 0.1, H + 0.1))
for xc in bot_cols:
    cuts.append(box(xc, xc + slot, bot_y0, bot_y1, -0.1, wall + 0.1))
# snap grooves for the 4 cover tongues (blind pockets from the inside, the outside stays smooth)
g_y0 = Ds - tongue_len - 0.3
g_y1 = Ds - tongue_len + 1.8 + bump - 0.2 - snap_preload      # groove back edge: touches the bump's release ramp, so the arms push the cover shut (no float)
for s_ in (-1, 1):                                                                   # left/right
    xi = s_ * inner_x
    xa, xb = sorted((xi - s_ * 0.05, xi + s_ * 0.9))
    cuts.append(box(xa, xb, g_y0, g_y1, H / 2 + tongue_dz - tongue_h / 2 - 0.5, H / 2 + tongue_dz + tongue_h / 2 + 0.5))
cuts.append(box(snap_top_x[0] - 0.5, snap_top_x[1] + 0.5, g_y0, g_y1, H - wall - 0.05, H - wall + 0.9))   # top
cuts.append(box(snap_bot_x[0] - 0.5, snap_bot_x[1] + 0.5, g_y0, g_y1, wall - 0.9, wall + 0.05))           # bottom
# tilt detents: radial V-grooves in the outer side walls around the pivot (hidden under the arms). The arm ridges sit at
# 270 deg (below the pin) and 90 deg (above); at tilt angle a a groove at 270 - a / 90 - a lines up -> one click per det_step.
for s in (-1, 1):
    for a_ in DET_ANGLES:
        for base_ in (270, 90):
            cuts.append(radial_v(pivot_y, pivot_z, base_ - a_, det_r, det_len, det_w, det_depth, s * W / 2, -s))
# pivot holes (blind, from the outside)
for s in (-1, 1):
    xo = s * (W / 2)
    xa, xb = sorted((xo + s * 0.1, xo - s * (wall + boss_t)))
    cuts.append(cyl_x(pivot_y, pivot_z, pin_r + hole_clear, xa, xb))
shell = cut_all(shell, cuts).removeSplitter()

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
    _ledge_z = frame_zc + win_hh + 0.9                                 # strokes end 0.9 mm above the window's top edge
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

# ----------------------------------------------------------------------------- BACK COVER
_lb = logo_solid.BoundBox
cover = outline(Ds, D, D)
lips = [box(-20, snap_top_x[0] - 1.0, Ds - 3, Ds + 0.05, H - wall - 0.2 - 1.2, H - wall - 0.2),
        box(-20, part_x - part_t / 2 - 0.8, Ds - 3, Ds + 0.05, wall + 0.2, wall + 0.2 + 1.2),
        box(12.0, 20, Ds - 3, Ds + 0.05, wall + 0.2, wall + 0.2 + 1.2)]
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

_zc0 = H / 2 + tongue_dz - tongue_h / 2                                         # bottom of the side arms' span
_zfree = _zc0 + arm_post + arm_len_side
snap_arms, snap_posts, snap_slots = [], [], []
for _args in [("x", -1, _zc0 + arm_post, _zfree, _zfree - 6.0, _zfree),         # left : root at the bottom, free end up
              ("x", +1, _zc0 + arm_post, _zfree, _zfree - 6.0, _zfree),         # right
              ("z", +1, snap_top_x[0] + arm_len_tb, snap_top_x[0], snap_top_x[0], snap_top_x[1]),        # top: free end at low x
              ("z", -1, snap_bot_x[1] - arm_len_bot, snap_bot_x[1], snap_bot_x[0], snap_bot_x[1])]:        # bottom: free end at +x, root post at -x (clear of the SCD40 dupont stack)
    _a, _p, _sl = snap_arm(*_args)
    snap_arms.append(_a); snap_posts.append(_p); snap_slots += _sl
tongues = snap_arms
tongue_parts = list(snap_arms) + list(snap_posts)
esp_cover_lips = []     # round 63: the small rear lips next to the USB port are gone: with the real ESP (header body, dupont housings, solder)
                        # they kept the cover ~1 mm open. The front lips + rails + arm still hold the board in every direction.
rbx = radar_x + 0.75                                  # blade centre (x): bare strip under the silkscreen text, ~middle of the board
rbz = strip_zc + radar_bar_dz
radar_blade = [box(rbx - radar_bar_w / 2, rbx + radar_bar_w / 2, 9.0, Ds + 0.05, rbz - 1.5, rbz + 1.5),                       # stiff root
               box(rbx - radar_bar_w / 2, rbx + radar_bar_w / 2, radar_y1 + blade_gap, 9.05, rbz - radar_bar_t / 2, rbz + radar_bar_t / 2)]   # tip (foam tape on the end)
display_blades = []
for u_ in dblade_u:                                    # photo view: u from the photo's left edge = +X side, v from the top edge
    bx = xu(u_)
    bz = zv(dblade_v)
    display_blades.append(box(bx - dblade_w / 2, bx + dblade_w / 2, 9.0, Ds + 0.05, bz - 1.5, bz + 1.5))                       # stiff root
    display_blades.append(box(bx - dblade_w / 2, bx + dblade_w / 2, pcb_y1 + 0.2, 9.05, bz - dblade_t / 2, bz + dblade_t / 2))  # tip (foam on the end)
cover = fuse_all(cover, lips + tongue_parts + esp_cover_lips)     # (round 65/66: no pressure blades any more: the sensors and the display are held by clips)
ccuts = list(snap_slots)
vent_spans = [(-36.0, part_x - part_t / 2 - 0.7), (part_x + part_t / 2 + 0.7, 36.0)]   # SHT40 compartment | SCD40 chamber (no vent across the partition)
for z0 in (4.8, 8.4, 12.0):      # lower chambers: intake (rear, low; above the bottom snap tongue root)
    for xa_, xb_ in vent_spans:
        if z0 == 4.8 and xa_ > part_x:             # keep the cover's bottom edge strong around the coin notch and the bottom snap arm:
            xa_ = 7.5                              # no vent slot of the lowest row between the partition and x = 7.5
        ccuts.append(box(xa_, xb_, Ds - 0.1, D + 0.1, z0, z0 + slot))
for z0 in (17.0, 20.6, 24.2):    # lower chambers: outlet (rear, just below the divider)
    for xa_, xb_ in vent_spans:
        ccuts.append(box(xa_, xb_, Ds - 0.1, D + 0.1, z0, z0 + slot))
for z0 in (30.0, 33.6, 37.2):    # upper compartment intake (rear, just above the divider)
    ccuts.append(box(-36, 36, Ds - 0.1, D + 0.1, z0, z0 + slot))
# cable exit: lets the USB-C plug reach the ESP32 connector (plug overmould up to ~9 x 15 mm)
ccuts.append(box(usb_xc - 4.5, usb_xc + 4.5, Ds - 0.1, D + 0.1, esp_zc - 7.5, esp_zc + 7.5))
ccuts.append(box(-pry_w / 2, pry_w / 2, Ds - 0.1, Ds + pry_d, -0.1, pry_h))   # coin notch: twist a coin here to lift the cover
cover = cut_all(cover, ccuts).removeSplitter()
# BH1750 and SCD40 pressure blades (fused after the slots are cut: the SCD40 blade root sits in a vent row)
bh_blade = []
for _dz in (bh_blade_dz, -bh_blade_dz):                  # two blades, symmetric about the centre line, so the board cannot tilt
    _bz = strip_zc + _dz
    bh_blade += [box(bh_x - bh_blade_w / 2, bh_x + bh_blade_w / 2, 9.0, Ds + 0.05, _bz - 1.5, _bz + 1.5),
                 box(bh_x - bh_blade_w / 2, bh_x + bh_blade_w / 2, bh_y1 + blade_gap, 9.05, _bz - bh_blade_t / 2, _bz + bh_blade_t / 2)]
scd_bx = scd_x0 + scd_blade_u
_scd_root_y = scd_y1 + scd_chip_h + 0.7                 # the thick root starts behind the chip (the chip is 6.5 mm tall)
scd_blade = [box(scd_bx - scd_blade_w / 2 - 0.5, scd_bx + scd_blade_w / 2 + 0.5, _scd_root_y, Ds + 0.05, scd_zc - 3.0, scd_zc + 3.0),
             box(scd_bx - scd_blade_w / 2, scd_bx + scd_blade_w / 2, scd_y1 + blade_gap, _scd_root_y + 0.05, scd_zc - scd_blade_l / 2, scd_zc + scd_blade_l / 2)]
sht_bx = sht_x0 + sht_blade_u
_sht_root_y = max(sht_y1 + sht_chip_h + 0.7, y_sht + 0.4)         # the thick root must start behind the pocket's top leg (y_sht), or the cover cannot close
sht_blade = [box(sht_bx - sht_blade_w / 2 - 0.5, sht_bx + sht_blade_w / 2 + 0.5, _sht_root_y, Ds + 0.05, sht_zc + sht_blade_dz - 3.0, sht_zc + sht_blade_dz + 3.0),
             box(sht_bx - sht_blade_w / 2, sht_bx + sht_blade_w / 2, sht_y1 + blade_gap, _sht_root_y + 0.05, sht_zc + sht_blade_dz - sht_blade_l / 2, sht_zc + sht_blade_dz + sht_blade_l / 2)]
cover = cover.removeSplitter()

# ----------------------------------------------------------------------------- SCD40 CHAMBER DIVIDER (removable)
# Plate that slides between the guide rails from the back (cover removed); the back cover holds it in place.
div_half = inner_x - 0.2
divider = box(-div_half, div_half, div_y0, Ds - 0.2, div_z, div_z + div_t)
divider = divider.cut(box(div_slot_x0, div_slot_x1, div_slot_y0, Ds + 1, div_z - 0.1, div_z + div_t + 0.1))   # SCD40 wire notch
divider = divider.cut(box(sht_hx - 1.8, sht_hx + 1.8, div_slot_y0, Ds + 1, div_z - 0.1, div_z + div_t + 0.1))   # SHT40 wire notch
# partition: a fin hanging under the plate (prints standing on the plate when the divider is turned over) closes the SHT40 compartment
divider = divider.fuse(box(part_x - part_t / 2, part_x + part_t / 2, div_y0, Ds - 0.2, wall + part_floor_gap, div_z + 0.05)).removeSplitter()

# ----------------------------------------------------------------------------- STAND (yoke + pivot pins + swivel base)
# Printability: the yoke prints plate-down with nothing sticking out (no horizontal pins, no stud under the plate);
# the 2 pivot pins are separate parts printed upright (head down); the swivel stud stands on the base (printed flat).
pz = gap_bottom + pivot_z                      # pivot height above the yoke plate top (z = 0)
swivel_y = pivot_y                             # swivel axis (centre of the yoke plate and the base)

def arm_nubs(arm_in, cz):
    return [radial_v(pivot_y, cz, ang_, det_r, det_len - 0.4, nub_w, nub_h, s_ * arm_in, -s_) for s_ in (-1, 1) for ang_ in (270, 90)]

def make_yoke(arm_in, nubs=True):
    parts = [box(-arm_in - arm_t, arm_in + arm_t, pivot_y - arm_w / 2, pivot_y + arm_w / 2, -5, 0)]
    for s_ in (-1, 1):
        xa, xb = sorted((s_ * arm_in, s_ * (arm_in + arm_t)))
        parts.append(box(xa, xb, pivot_y - arm_w / 2, pivot_y + arm_w / 2, -0.05, pz))
        parts.append(cyl_x(pivot_y, pz, arm_w / 2, xa, xb))
    if nubs:
        parts += arm_nubs(arm_in, pz)
    y = fuse_all(parts[0], parts[1:])
    for s_ in (-1, 1):                                                         # pin holes (press fit for the pins)
        xa, xb = sorted((s_ * (arm_in - 0.1), s_ * (arm_in + arm_t + 0.1)))
        y = y.cut(cyl_x(pivot_y, pz, pin_r - pin_press, xa, xb))
    y = y.cut(cyl_z(0, swivel_y, stud_r + 0.3, -5.1, 0.1))                   # swivel hole
    y = y.cut(Part.makeCone(stud_r + 0.3, stud_r + 0.9, 0.6, V(0, swivel_y, -0.6), V(0, 0, 1)))   # chamfer: seat for the snap head
    return y.removeSplitter()

yoke = make_yoke(W / 2 - arm_preload)          # printed: arms press on the body with arm_preload per side (tilt friction)
yoke_nom = make_yoke(W / 2 + 0.3)              # nominal, used for fit checks
yoke_clear = make_yoke(W / 2 + 0.3, nubs=False)  # tilt clearance sweep (the arms flex over the detent ridges)

def make_pin(side, arm_in):
    """pivot pin at its assembled position: head on the outside of the arm, shaft through the arm into the body's blind hole"""
    x_out = side * (arm_in + arm_t)
    x_tip = side * (W / 2 - wall - boss_t + 0.4)                                   # 0.4 short of the hole bottom
    xa, xb = sorted((x_out, x_tip))
    shaft = cyl_x(pivot_y, pz, pin_r, xa, xb)
    ha, hb = sorted((x_out, x_out + side * pin_head_t))
    head = cyl_x(pivot_y, pz, pin_head_r, ha, hb)
    tip = Part.makeCone(pin_r, pin_r - 0.4, 0.4, V(x_tip, pivot_y, pz), V(-side, 0, 0))
    return fuse_all(shaft.cut(cyl_x(pivot_y, pz, pin_r + 1, *sorted((x_tip, x_tip - side * 0.4)))), [head, tip]).removeSplitter()

pins_nom = [make_pin(s_, W / 2 + 0.3) for s_ in (-1, 1)]
pin_print = make_pin(1, W / 2 + 0.3)

# base: disk (bottom chamfered, top filleted) + hollow stud with 4 flexing fingers and a snap head above the yoke plate
base = cyl_z(0, swivel_y, base_d / 2, -5 - base_t, -5)
base = base.makeFillet(1.5, [e for e in base.Edges if e.Curve.__class__.__name__ == "Circle" and e.Vertexes[0].Point.z > -5.5])
base = base.makeChamfer(1.0, [e for e in base.Edges if e.Curve.__class__.__name__ == "Circle" and e.Vertexes[0].Point.z < -5 - base_t + 0.1])
z_head = 0.25                                                                   # catch face, just above the yoke plate top
stud = cyl_z(0, swivel_y, stud_r, -5.05, z_head)
head = Part.makeCone(stud_r + head_over, stud_r - 0.4, head_h, V(0, swivel_y, z_head), V(0, 0, 1))
base = fuse_all(base, [stud, head])
z_slot0 = -5 - 2.0                                                              # fingers start 2 mm inside the base
base = base.cut(cyl_z(0, swivel_y, stud_r - stud_wall, z_slot0, z_head + head_h + 0.1))
base = base.cut(box(-stud_slot / 2, stud_slot / 2, swivel_y - stud_r - 2, swivel_y + stud_r + 2, z_slot0, z_head + head_h + 0.1))
base = base.cut(box(-stud_r - 2, stud_r + 2, swivel_y - stud_slot / 2, swivel_y + stud_slot / 2, z_slot0, z_head + head_h + 0.1)).removeSplitter()

# ----------------------------------------------------------------------------- ACCESSORIES
# Wall bracket (body frame, no stand): back plate on the wall + 2 horizontal arms to the same pivot holes and pins.
wb_y0 = D + wall_gap                                    # plate front face
def make_wall_bracket(arm_in, nubs=True):
    parts = [box(-arm_in - arm_t, arm_in + arm_t, wb_y0, wb_y0 + wplate_t, pivot_z - arm_w / 2, pivot_z + arm_w / 2)]
    for s_ in (-1, 1):
        xa, xb = sorted((s_ * arm_in, s_ * (arm_in + arm_t)))
        parts.append(box(xa, xb, pivot_y, wb_y0 + 0.05, pivot_z - arm_w / 2, pivot_z + arm_w / 2))
        parts.append(cyl_x(pivot_y, pivot_z, arm_w / 2, xa, xb))
    if nubs:
        parts += arm_nubs(arm_in, pivot_z)
    wb = fuse_all(parts[0], parts[1:])
    for s_ in (-1, 1):
        xa, xb = sorted((s_ * (arm_in - 0.1), s_ * (arm_in + arm_t + 0.1)))
        wb = wb.cut(cyl_x(pivot_y, pivot_z, pin_r - pin_press, xa, xb))
        hx = s_ * wscrew_x                                                            # countersunk screw holes (head towards the room)
        wb = wb.cut(cyl_y(hx, pivot_z, wscrew_d / 2, wb_y0 - 0.1, wb_y0 + wplate_t + 0.1))
        wb = wb.cut(Part.makeCone(wscrew_head / 2, wscrew_d / 2, (wscrew_head - wscrew_d) / 2, V(hx, wb_y0 - 0.01, pivot_z), V(0, 1, 0)))
    return wb.removeSplitter()
wall_bracket = make_wall_bracket(W / 2 - arm_preload)
wall_bracket_nom = make_wall_bracket(W / 2 + 0.3)
wall_bracket_clear = make_wall_bracket(W / 2 + 0.3, nubs=False)
wall_pins = [p.copy() for p in pins_nom]
for p in wall_pins:
    p.translate(V(0, 0, pivot_z - pz))                                                # same pins, at the wall-mount pivot height

# Cable clip: clamps onto a yoke / wall-bracket arm from the outside (the arm's inner face touches the body), holds the
# USB cable next to the arm so a pull on the cable does not reach the USB-C plug. 2D profile extruded clip_h (prints flat).
def make_cable_clip():
    xi, xo = W / 2 + 0.3 + 0.05, W / 2 + 0.3 + arm_t + 0.05                            # arm faces (nominal) + clearance
    ya, yb = pivot_y - arm_w / 2 - 0.05, pivot_y + arm_w / 2 + 0.05
    prof = []
    bar = box(xo, xo + clip_t, ya - clip_t, yb + clip_t, 0, clip_h)
    legs = [box(xi + 0.2, xo, ya - clip_t, ya, 0, clip_h), box(xi + 0.2, xo, yb, yb + clip_t, 0, clip_h)]
    ridges = [box(xi + 0.4, xi + 1.2, ya - 0.01, ya + 0.25, 0, clip_h), box(xi + 0.4, xi + 1.2, yb - 0.25, yb + 0.01, 0, clip_h)]
    rc = xo + clip_t + clip_cable_d / 2 + 0.2
    ring = cyl_z(rc, pivot_y, clip_cable_d / 2 + 1.4, 0, clip_h).cut(cyl_z(rc, pivot_y, clip_cable_d / 2, -0.1, clip_h + 0.1))
    ring = ring.cut(box(rc + clip_cable_d / 2 - 0.6, rc + clip_cable_d / 2 + 2.0, pivot_y - clip_open / 2, pivot_y + clip_open / 2, -0.1, clip_h + 0.1))
    return fuse_all(bar, legs + [ring]).removeSplitter(), fuse_all(ridges[0], ridges[1:])
_clip_body, _clip_ridges = make_cable_clip()
cable_clip = _clip_body.fuse(_clip_ridges).removeSplitter()
cable_clip_body_on_yoke = _clip_body.copy(); cable_clip_body_on_yoke.translate(V(0, 0, clip_z))
cable_clip_ridges_on_yoke = _clip_ridges.copy(); cable_clip_ridges_on_yoke.translate(V(0, 0, clip_z))
cable_clip_on_yoke = cable_clip.copy()
cable_clip_on_yoke.translate(V(0, 0, clip_z))                                          # on the +X yoke arm, stand frame

# ----------------------------------------------------------------------------- MOCK-UPS (fit check only)
# LD2410C component side (from the owner's photo, mm from the left edge / from the top edge as seen in the photo, height).
# The board is mounted with the header on the top long edge; photo-left = +X (the photo is a view from the cover side).
def rp(xp0, xp1, yp0, yp1, h):
    return box(radar_x + radar_w / 2 - xp1, radar_x + radar_w / 2 - xp0, radar_y1, radar_y1 + h,
               strip_zc + radar_h / 2 - yp1, strip_zc + radar_h / 2 - yp0)
# (round 68: re-measured on four caliper photos of the component side, scale 19.3 px/mm, board 22 x 16)
radar_part_list = [(0.1, 5.0, 1.5, 6.2, 1.8),      # SOT-223 regulator
                   (5.4, 8.4, 2.0, 4.0, 0.9), (5.6, 8.0, 4.1, 5.4, 0.6), (6.8, 7.9, 5.7, 7.8, 0.7),          # passives next to it
                   (2.2, 6.3, 8.5, 12.7, 0.9),     # QFN MCU
                   (0.2, 1.8, 5.0, 10.3, 0.6), (2.4, 5.0, 12.9, 14.4, 0.6),                                   # passives along the left edge
                   (5.6, 8.7, 12.9, 15.7, 1.3),    # white capacitor (bottom)
                   (14.1, 17.2, 12.3, 15.8, 1.3),  # dark part (bottom right)
                   (17.2, 20.1, 10.1, 13.5, 1.3),  # white capacitor (right)
                   (11.5, 15.9, 6.0, 8.3, 0.7), (11.2, 14.3, 3.1, 5.2, 0.7), (14.1, 15.4, 9.8, 11.4, 0.5)]  # resistor networks
radar_parts = [rp(*t) for t in radar_part_list]
# WeAct 2.13 back side (owner's photo; u = mm from the photo's left edge = +X side, v = mm from the top edge, height above the PCB)
def dp(u0, u1, v0, v1, h):
    xa, xb = sorted((xu(u0), xu(u1)))
    za, zb = sorted((zv(v0), zv(v1)))
    return box(xa, xb, pcb_y1, pcb_y1 + h, za, zb)
disp_part_list = [(35.6, 38.9, 12.3, 15.8, 0.6), (49.0, 52.0, 9.4, 12.0, 0.3), (36.9, 45.0, 15.8, 18.7, 0.3), (49.3, 52.6, 15.2, 18.0, 1.8),
                  (46.0, 49.0, 15.5, 22.5, 1.1), (52.8, 56.5, 15.2, 22.5, 1.1), (54.0, 56.2, 9.1, 12.0, 0.6)]
disp_fpc_parts = [(59.0, 63.0, 7.2, 21.2, 2.0), (63.0, 69.6, 7.5, 20.8, 0.4)]            # FPC connector + the panel's flex on the PCB
disp_parts = [dp(*t) for t in disp_part_list + disp_fpc_parts]
disp_white = dp(disp_conn_edge - disp_conn_depth, disp_conn_edge, pcb_h / 2 - disp_conn_l / 2, pcb_h / 2 + disp_conn_l / 2, disp_conn_h)

mock = {
    "panel": box(module_x + panel_dx - panel_w / 2, module_x + panel_dx + panel_w / 2, panel_y0, panel_y1,
                 disp_zc - panel_h / 2, disp_zc + panel_h / 2),
    "dispcb": fuse_all(box(module_x - pcb_w / 2, module_x + pcb_w / 2, pcb_y0, pcb_y1, disp_zc - pcb_h / 2, disp_zc + pcb_h / 2), disp_parts + [disp_white]),
    "radar": fuse_all(box(radar_x - radar_w / 2, radar_x + radar_w / 2, radar_y0, radar_y1, strip_zc - radar_h / 2, strip_zc + radar_h / 2),
                      radar_parts),
    "bh1750": fuse_all(box(bh_x - bh_w / 2, bh_x + bh_w / 2, bh_y0, bh_y1, strip_zc - bh_h / 2, strip_zc + bh_h / 2),
                       [box(bh_x - bh_w / 2 + u0, bh_x - bh_w / 2 + u1, bh_y1, bh_y1 + 0.6, strip_zc + z0, strip_zc + z1)
                        for u0, u1, z0, z1 in ((4.4, 8.0, -0.7, 1.0), (9.3, 11.9, -0.7, 0.8), (7.9, 11.4, 1.8, 3.1))]),   # 3 small SMD parts (photo)
    "esp32c3": fuse_all(box(esp_xp, esp_xp + esp_t, esp_y0, esp_y1, esp_z0, esp_z1),
                        [box(esp_xp + esp_t, esp_xp + esp_t + esp_top, esp_y0, esp_y1, esp_z0 + 1.0, esp_z1 - 1.0)] +  # parts <= 16 mm
                        [box(esp_xp + esp_t, esp_xp + esp_t + esp_blob, esp_y0 + 1.1 + i * 2.54 + 0.27, esp_y0 + 1.1 + i * 2.54 + 2.27, zr, zr + 2.0)   # solder blobs on the header pins (ASSUMED 2 x 2 mm)
                         for i in range(esp_hdr_rows) for zr in (esp_z1 - 2.27, esp_z0 + 0.27)]),
    "scd40": fuse_all(box(scd_x0, scd_x1, scd_y0, scd_y1, scd_z0, scd_z0 + scd_h),
                      [box(scd_x0 + scd_chip_u - scd_chip / 2, scd_x0 + scd_chip_u + scd_chip / 2, scd_y1, scd_y1 + scd_chip_h,
                           scd_zc - scd_chip / 2, scd_zc + scd_chip / 2)]),
    "sht40": fuse_all(box(sht_x0, sht_x1, sht_y0, sht_y1, sht_z0, sht_z0 + sht_h),
                      [box(sht_x0 + sht_chip_u - sht_chip / 2, sht_x0 + sht_chip_u + sht_chip / 2, sht_y1, sht_y1 + sht_chip_h,
                           sht_zc + sht_chip_dz - sht_chip / 2, sht_zc + sht_chip_dz + sht_chip / 2)]),
}

# ----------------------------------------------------------------------------- checks
report = []
for n, s in (("shell", shell), ("cover", cover), ("divider", divider), ("yoke", yoke), ("base", base), ("pin", pin_print),
             ("wallbr", wall_bracket), ("cclip", cable_clip)):
    report.append("%-6s valid=%s solids=%d volume=%.1f mm3 (~%.1f g PLA)" % (n, s.isValid(), len(s.Solids), s.Volume, s.Volume * 1.24e-3))

for n, m in mock.items():
    for pn, part in (("shell", shell), ("cover", cover)):
        v = overlap(m, part)
        report.append("INTERFERENCE %-8s x %-5s = %.3f mm3 %s" % (n, pn, v, "OK" if v < 0.5 else "<-- CHECK"))
pairs = list(mock.items())
for i in range(len(pairs)):
    for j in range(i + 1, len(pairs)):
        v = overlap(pairs[i][1], pairs[j][1])
        if v > 0.5 and {pairs[i][0], pairs[j][0]} != {"panel", "dispcb"}:
            report.append("INTERFERENCE %s x %s = %.3f mm3 <-- CHECK" % (pairs[i][0], pairs[j][0], v))
_cs = overlap(cover, shell)
report.append("INTERFERENCE cover x shell = %.3f mm3 %s" % (_cs, "OK (the cover closes; the snap bumps may touch the groove edge: intended preload)" if _cs < 1.0 else "<-- CHECK: the cover cannot close"))
report.append("LOGO '%s': %.1f x %.1f mm at z %.1f..%.1f, engraved %.2f mm deep, wall left %.2f mm, reaches the inside: %s (volume into the cavity %.3f mm3)"
              % (logo_text, _lb.XLength, _lb.ZLength - 0.0, _lb.ZMin, _lb.ZMax, logo_depth, t_front - logo_depth, "NO" if _logo_in_cavity < 1e-6 else "YES <-- CHECK", _logo_in_cavity))
for pn_, part in (("shell", shell), ("cover", cover)):
    report.append("INTERFERENCE divider x %s = %.3f mm3" % (pn_, overlap(divider, part)))
for mn, m in mock.items():
    v = overlap(divider, m)
    report.append("INTERFERENCE divider x %-8s = %.3f mm3 %s" % (mn, v, "OK" if v < 0.5 else "<-- CHECK"))
body_lift = V(0, 0, gap_bottom)
shell_up, cover_up = shell.copy(), cover.copy()
shell_up.translate(body_lift)
cover_up.translate(body_lift)
for n, s in (("yoke", yoke_nom), ("base", base), ("pins", pins_nom[0].fuse(pins_nom[1]))):
    for pn, part in (("shell", shell_up), ("cover", cover_up)):
        v = overlap(s, part)
        report.append("INTERFERENCE %-5s x %-5s = %.3f mm3 %s" % (n, pn, v, "OK" if v < 0.5 else "<-- CHECK"))

# tilt sweep: rotate the body about the pivot axis (parallel to X)
standing = yoke_clear.fuse(base).fuse(pins_nom[0]).fuse(pins_nom[1])
body = shell_up.fuse(cover_up)
free = []
for ang in range(-40, 41, 5):
    b = body.copy()
    b.rotate(V(0, pivot_y, gap_bottom + pivot_z), V(1, 0, 0), ang)
    free.append((ang, b.common(standing).Volume < 0.5))
good = [a for a, ok in free if ok]
report.append("TILT clear angles: %s" % ", ".join("%d%s" % (a, "" if ok else "x") for a, ok in free))
a_top = len(top_cols) * slot * (top_y1 - top_y0)
a_up_in = 3 * 72 * slot
a_side = 2 * side_rows * (side_y1 - side_y0) * slot
vw_sht = vent_spans[0][1] - vent_spans[0][0]
vw_scd = vent_spans[1][1] - vent_spans[1][0]
cols_sht = [c for c in bot_cols if c < part_x]
cols_scd = [c for c in bot_cols if c > part_x]
a_sht_in = len(cols_sht) * slot * (bot_y1 - bot_y0) + 3 * vw_sht * slot
a_sht_out = 3 * vw_sht * slot + side_rows * (side_y1 - side_y0) * slot
a_ch_in = len(cols_scd) * slot * (bot_y1 - bot_y0) + 3 * vw_scd * slot - (7.5 - vent_spans[1][0]) * slot
a_ch_out = 3 * vw_scd * slot + side_rows * (side_y1 - side_y0) * slot
a_side = total_side_rows * (side_y1 - side_y0) * slot

report.append("VENTS upper compartment: inlet (rear) %.0f mm2 -> outlet (top) %.0f mm2 (out/in %.2f)" % (a_up_in, a_top, a_top / a_up_in))
report.append("VENTS SCD40 chamber: inlet (bottom + rear low) %.0f mm2 -> outlet (rear high) %.0f mm2 (out/in %.2f); side slots %.0f mm2 (count as in+out), wire notch %.0f mm2"
              % (a_ch_in, a_ch_out, a_ch_out / a_ch_in, a_side, (div_slot_x1 - div_slot_x0) * (Ds - 0.2 - div_slot_y0)))
report.append("VENTS SHT40 compartment: inlet (bottom + rear low) %.0f mm2 -> outlet (rear high + left side slots) %.0f mm2 (out/in %.2f); partition x=%.1f, vents do not cross it"
              % (a_sht_in, a_sht_out, a_sht_out / a_sht_in, part_x))
report.append("TILT usable range: %d .. %d deg" % (min(good), max(good)))

# ----------------------------------------------------------------------------- wiring check (dupont, v1)
L_CONN = HDR + DUP
def stack(x0, x1, y0, y1, z0, z1, axis, sign, bend=None):
    """connector stack as a hard box + a soft wire-bend box (BEND longer in the pointing direction)"""
    hard = {"x": [x0, x1], "y": [y0, y1], "z": [z0, z1]}
    soft = {k: list(v) for k, v in hard.items()}
    bend = BEND if bend is None else bend
    if sign > 0:
        soft[axis][1] += bend
    else:
        soft[axis][0] -= bend
    mk = lambda d: box(d["x"][0], d["x"][1], d["y"][0], d["y"][1], d["z"][0], d["z"][1])
    return mk(hard), mk(soft)

def pin_stack(base_axis_pos, axis, sign, centre, size):
    """centre = {'x','y','z'} of the pin block footprint; size = {'x','y','z'} footprint sizes (2.54 per pin)"""
    lo = {k: centre[k] - size[k] / 2 for k in "xyz"}
    hi = {k: centre[k] + size[k] / 2 for k in "xyz"}
    if sign > 0:
        lo[axis], hi[axis] = base_axis_pos, base_axis_pos + L_CONN
    else:
        lo[axis], hi[axis] = base_axis_pos - L_CONN, base_axis_pos
    return stack(lo["x"], hi["x"], lo["y"], hi["y"], lo["z"], hi["z"], axis, sign)

pn = 2.54
wires = {}
# LD2410C (USER photo): 5-pin 2.54 header along the long (top) edge on the component side, pins pointing to the back cover
radar_hx = radar_x + radar_w / 2 - radar_hdr_from_left - 2.5 * pn            # header centre (x), board seen from the component side
radar_hz = strip_zc + radar_h / 2 - radar_hdr_edge - pn / 2                  # header centre (z): top long edge
wires["radar"] = ("radar", pin_stack(radar_y1, "y", +1, dict(x=radar_hx, y=0, z=radar_hz), dict(x=5 * pn, y=0, z=pn)))
wires["bh1750"] = ("bh1750", pin_stack(bh_y1, "y", +1, dict(x=bh_x + bh_w / 2 - 2.0, y=0, z=strip_zc), dict(x=pn, y=0, z=5 * pn)))
# ESP32-C3 (USER: headers + dupont): two rows along the long edges, pointing at the housing centre (-X)
for name, zrow in (("esp_top", esp_z1 - 1.27), ("esp_bot", esp_z0 + 1.27)):
    wires[name] = ("esp32c3", pin_stack(esp_xp, "x", -1, dict(x=0, y=(esp_y0 + esp_y1) / 2, z=zrow),
                                        dict(x=0, y=esp_hdr_rows * pn, z=pn)))
# WeAct 2.13 display: small white connector on the back + plug; the cable leaves AWAY from the header end (towards +X as built)
cx_a, cx_b = xu(disp_conn_edge - disp_conn_depth), xu(disp_conn_edge)
cx_c = cx_b - hdr_dir * disp_plug_len
wires["display"] = ("dispcb", stack(min(cx_a, cx_b, cx_c), max(cx_a, cx_b, cx_c), pcb_y1, pcb_y1 + disp_conn_h + 0.5,
                                    disp_zc - disp_conn_l / 2, disp_zc + disp_conn_l / 2, "x", int(-hdr_dir)))
# SCD40: 4-pin header row along Z on the back of the board (pins point to the back cover); the wires go up through the divider notch
wires["scd40"] = ("scd40", stack(scd_hx - pn / 2, scd_hx + pn / 2, scd_y1, scd_y1 + L_CONN, scd_zc - 2 * pn, scd_zc + 2 * pn, "y", +1))
wires["sht40"] = ("sht40", stack(sht_hx - pn / 2, sht_hx + pn / 2, sht_y1, sht_y1 + L_CONN, sht_zc - 2 * pn, sht_zc + 2 * pn, "y", +1))

report.append("--- WIRING (worst case: straight headers + dupont; connector stack %.1f mm + %.0f mm bend) ---" % (L_CONN, BEND))
for n, (own, (hard, soft)) in wires.items():
    clash = []
    for pn_, part in (("shell", shell), ("cover", cover)):
        h = overlap(hard, part)
        sft = overlap(soft, part)
        if h > 0.5:
            clash.append("%s HARD %.0f mm3" % (pn_, h))
        elif sft > 0.5:
            clash.append("%s wire-bend zone %.0f mm3" % (pn_, sft))
    for mn, m in mock.items():
        if mn != own and not (own == "dispcb" and mn == "panel") and overlap(hard, m) > 0.5:
            clash.append("HARD collides with %s" % mn)
    if overlap(hard, divider) > 0.5:
        clash.append("HARD collides with the divider")
    for n2, (own2, (h2, s2)) in wires.items():
        if n2 > n and overlap(hard, h2) > 0.5:
            clash.append("HARD collides with %s connectors" % n2)
    bb = hard.BoundBox
    report.append("%-8s stack bbox x[%.1f,%.1f] y[%.1f,%.1f] z[%.1f,%.1f]: %s" % (
        n, bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax, "; ".join(clash) if clash else "OK"))
# wire-bend zones touching the display module are fine (wires bend over it), but pivot bosses must stay clear
for s in (-1, 1):
    xa, xb = sorted((s * inner_x, s * (inner_x - boss_t)))
    boss = box(xa, xb, pivot_y - boss_r, pivot_y + boss_r, pivot_z - boss_r, pivot_z + boss_r)
    for n, (own, (hard, soft)) in wires.items():
        if overlap(soft, boss) > 0.5:
            report.append("pivot boss (%+d) x %s wire-bend zone: CHECK" % (s, n))

# divider slide-in path: the plate enters from the back (cover removed) and travels along -Y to its seat
blocked = []
for dy in (30, 24, 18, 12, 6, 3, 0):
    d = divider.copy()
    d.translate(V(0, dy, 0))
    v = overlap(d, shell) + sum(overlap(d, m) for m in mock.values()) + sum(overlap(d, h) for _, (h, _) in wires.values())
    if v > 0.5:
        blocked.append(dy)
report.append("DIVIDER slide-in path (offsets 30..0 mm from the seat): %s" % ("clear" if not blocked else "BLOCKED at %s" % blocked))
# SUPPORT check: nothing may float. Drop each board 0.5 mm (gravity, -Z); it must hit the housing (a ledge/leg/bracket under it).
for n_ in ("scd40", "sht40", "esp32c3", "radar", "bh1750", "dispcb"):
    d_ = mock[n_].copy()
    d_.translate(V(0, 0, -0.5))
    v_ = overlap(d_, shell)
    report.append("SUPPORT %-8s %s" % (n_, "supported from below" if v_ > 0.05 else "FLOATING <-- CHECK"))

# SEATED check: the sensor boards are lifted pin_lift off the front wall (header tails); the ledge under the end opposite the header
# must carry the board: pushed 0.3 mm towards the front wall it must hit the housing.
for n_ in ("bh1750", "radar", "scd40", "sht40"):
    d_ = mock[n_].copy()
    d_.translate(V(0, -0.3, 0))
    v_ = overlap(d_, shell)
    report.append("SEATED  %-8s %s (board plane %.1f mm off the wall)" % (n_, "rests on its ledge" if v_ > 0.05 else "NO LEDGE CONTACT <-- CHECK", pin_lift))

# CLIP checks: no collision with shell / board / wire stacks / cover, pads touch the board, the clip can be inserted from the back
for n_, cl in clips.items():
    own = {"bh1750": "bh1750", "radar": "radar", "scd40": "scd40", "sht40": "sht40", "disp_top": "dispcb", "disp_bot": "dispcb"}[n_]
    v_shell = overlap(cl, shell)
    v_board = overlap(cl, mock[own])
    v_other = sum(overlap(cl, m_) for k_, m_ in mock.items() if k_ != own)
    v_wire = sum(overlap(cl, h_) for _, (h_, _s) in wires.values())
    v_cover = overlap(cl, cover)
    touch = cl.copy(); touch.translate(V(0, -0.05, 0))
    pads_ = overlap(touch, mock[own])
    bad = []
    for k_ in (16, 12, 8, 4, 2, 0):
        c_ = clip_cores[n_].copy(); c_.translate(V(0, k_, 0))
        if overlap(c_, shell) + overlap(c_, mock[own]) + sum(overlap(c_, h_) for _, (h_, _s) in wires.values()) > 0.3:
            bad.append(k_)
    report.append("CLIP %-7s shell %.2f (hook preload), board %.2f, other boards %.2f, wire stacks %.2f, cover %.2f mm3; pads touch the board: %s; insertion path from the back: %s %s"
                  % (n_, v_shell, v_board, v_other, v_wire, v_cover, "yes" if pads_ > 0.001 else "NO <-- CHECK", "free" if not bad else "BLOCKED at %s <-- CHECK" % bad,
                     "" if (v_shell < 1.0 and v_board < 0.05 and v_other < 0.05 and v_wire < 0.05 and v_cover < 0.05) else "<-- CHECK"))

# RETAIN check (cover on, divider in): a board pulled backwards (+Y, away from the front wall; ESP32: -X, away from its wall)
# by 0.8 mm must hit the cover blades, rail lips or lips; otherwise a pulled dupont wire could drag it out.
hold = shell.fuse(cover).fuse(divider)
for _cl in clips.values():
    hold = hold.fuse(_cl)
for n_, vec in (("dispcb", (0, 0.8, 0)), ("radar", (0, 0.8, 0)), ("bh1750", (0, 0.8, 0)), ("esp32c3", (-0.8, 0, 0)), ("scd40", (0, 0.8, 0)), ("sht40", (0, 0.8, 0))):
    d_ = mock[n_].copy()
    d_.translate(V(*vec))
    v_ = overlap(d_, hold)
    report.append("RETAIN  %-8s %s" % (n_, "held (blocked by lips/clips/blades/divider)" if v_ > 0.05 else "NOT HELD <-- CHECK"))

# ESP32 six-direction check (cover on): a 0.5 mm move in each direction must be blocked
esp_dirs = (("+X (towards its wall)", (0.5, 0, 0)), ("-X (away from the wall, dupont pull)", (-0.5, 0, 0)), ("+Y (towards the cover)", (0, 0.5, 0)),
            ("-Y (towards the front)", (0, -0.5, 0)), ("+Z (up)", (0, 0, 0.5)), ("-Z (down, gravity)", (0, 0, -0.5)))
for label_, vec_ in esp_dirs:
    d_ = mock["esp32c3"].copy()
    d_.translate(V(*vec_))
    report.append("ESP32 %-38s %s" % (label_, "blocked" if overlap(d_, hold) > 0.01 else "FREE <-- CHECK"))

# SNAP checks: each bump sits in its groove (cover closed), strain while flexing, and the room a tongue needs to flex inwards
# (by `bump`) along its whole insertion path must be free of housing, boards, connectors, divider and clip.
eps_t = 1.5 * tongue_t * bump / min(arm_len_side, arm_len_tb, arm_len_bot) ** 2
report.append("SNAP 4 in-plane arms (left, right, top, bottom), 45-deg release ramps; strain while snapping ~%.2f %% IN the layer plane (PLA ok < ~2 %%; the old across-layer tongues had 1.9 %% and broke)" % (eps_t * 100))
obstacles = [shell, divider] + list(mock.values()) + [h for _, (h, _) in wires.values()]
for i_, (tg, name_) in enumerate(zip(tongues, ("left", "right", "top", "bottom"))):
    inward = [V(bump + 0.05, 0, 0), V(-bump - 0.05, 0, 0), V(0, 0, -bump - 0.05), V(0, 0, bump + 0.05)][i_]
    hit = []
    for off in (0.0, 1.5, 3.0, 5.0, 7.5, 10.0, 12.0):
        t_ = tg.copy()
        t_.translate(inward + V(0, off, 0))
        v_ = sum(overlap(t_, o_) for o_ in obstacles)
        if v_ > 0.3:
            hit.append(off)
    rest = overlap(tg, shell)
    report.append("SNAP %-6s closed: overlap with shell %.2f mm3 (bump in groove); flex room along the insertion path: %s"
                  % (name_, rest, "free" if not hit else "BLOCKED at %s <-- CHECK" % hit))

# accessories
v_ = overlap(cable_clip_body_on_yoke, yoke_nom) + overlap(cable_clip_on_yoke, shell_up) + overlap(cable_clip_on_yoke, cover_up) + sum(overlap(cable_clip_on_yoke, p) for p in pins_nom)
report.append("INTERFERENCE cable clip body on yoke = %.3f mm3 %s" % (v_, "OK" if v_ < 0.5 else "<-- CHECK"))
bite_ = overlap(cable_clip_ridges_on_yoke, yoke_nom)
grip_ = cable_clip_body_on_yoke.copy(); grip_.translate(V(0, 0.3, 0))
report.append("CABLE CLIP: grip ridges bite %.1f mm3 into the arm (intended); legs lock it along the arm width: %s"
              % (bite_, "yes" if overlap(grip_, yoke_nom) > 0.01 else "NO <-- CHECK"))
for ang in (-40, 40):                                       # the clip sits outside the body's width, so tilting cannot hit it
    b = shell_up.fuse(cover_up); b.rotate(V(0, pivot_y, gap_bottom + pivot_z), V(1, 0, 0), ang)
    if overlap(b, cable_clip_on_yoke) > 0.5:
        report.append("CABLE CLIP hit by the body at %d deg <-- CHECK" % ang)
body0 = shell.fuse(cover)
v_ = overlap(wall_bracket_nom, body0) + sum(overlap(p, body0) for p in wall_pins)
report.append("INTERFERENCE wall bracket x body = %.3f mm3 %s" % (v_, "OK" if v_ < 0.5 else "<-- CHECK"))
wall_set = wall_bracket_clear.fuse(wall_pins[0]).fuse(wall_pins[1])
wfree = []
for ang in range(-40, 41, 5):
    b = body0.copy()
    b.rotate(V(0, pivot_y, pivot_z), V(1, 0, 0), ang)
    wfree.append((ang, b.common(wall_set).Volume < 0.5))
wgood = [a for a, ok in wfree if ok]
report.append("WALL tilt clear angles: %s -> usable %d .. %d deg; wall %.0f mm behind the cover (USB plug room)"
              % (", ".join("%d%s" % (a, "" if ok else "x") for a, ok in wfree), min(wgood), max(wgood), wall_gap + wplate_t))

# board slide-in paths (cover off): ESP32 along -Y from the back; BH1750 then LD2410C along -X from the right
def path_clear(name, shape, vec, steps, extra=()):
    bad = []
    for k in steps:
        d = shape.copy()
        d.translate(V(vec[0] * k, vec[1] * k, vec[2] * k))
        v = overlap(d, shell) + sum(overlap(d, o) for o in extra)
        if v > 0.5:
            bad.append(k)
    report.append("SLIDE-IN %-8s %s" % (name, "clear" if not bad else "BLOCKED at offsets %s" % bad))
path_clear("esp32c3", mock["esp32c3"], (0, 1, 0), (24, 18, 12, 6, 3, 0))
path_clear("bh1750", mock["bh1750"], (0, 1, 0), (24, 18, 12, 6, 3, 0))                  # pushed in from the back
path_clear("radar", mock["radar"], (0, 1, 0), (24, 18, 12, 6, 3, 0))                        # pushed in from the back
path_clear("scd40", mock["scd40"], (0, 1, 0), (24, 18, 12, 6, 3, 0))                          # pushed in from the back
path_clear("sht40", mock["sht40"], (0, 1, 0), (24, 18, 12, 6, 3, 0))

# Printability (supports, bridges, overhangs) is checked on the exported STLs by hardware/tools/check_printability.py

# DETENT checks: ridges at the assembled arm position (arm face on the body side, x = W/2) must sit free in a groove at every
# click and must ride over a ridge half-way between clicks (that is the click). Holding torque from the arm preload.
_n = arm_nubs(W / 2, gap_bottom + pivot_z)
nubs_on_body = fuse_all(_n[0], _n[1:])
seated, between = [], []
for a_ in DET_ANGLES + [a_ + det_step / 2 for a_ in DET_ANGLES[:-1]]:
    b_ = shell_up.copy()
    b_.rotate(V(0, pivot_y, gap_bottom + pivot_z), V(1, 0, 0), a_)
    v_ = overlap(b_, nubs_on_body)
    (seated if a_ in DET_ANGLES else between).append((a_, v_))
ok_seat = all(v < 0.01 for _, v in seated)
ok_click = all(v > 0.02 for _, v in between)
flank = math.atan(2 * det_depth / det_w)
F_arm = 3 * 2000.0 * (arm_w * arm_t ** 3 / 12.0) * arm_preload / (pz ** 3)
T_hold = 2 * F_arm * math.tan(flank + math.atan(0.35)) * det_r
report.append("DETENT %d clicks every %.0f deg (%+d..%+d): ridges seated free at every click: %s; ride over a ridge between clicks: %s"
              % (len(DET_ANGLES), det_step, DET_ANGLES[0], DET_ANGLES[-1], "yes" if ok_seat else "NO <-- CHECK", "yes" if ok_click else "NO <-- CHECK"))
report.append("DETENT holding torque ~%.0f N*mm (vs ~3 N*mm needed at 40 deg); extra arm flex per click %.2f mm" % (T_hold, nub_h))

# DISPLAY alignment (measured module): the visible frame must be centred on the window and the window must lie inside the glass
glass_x0, glass_x1 = module_x + panel_dx - panel_w / 2, module_x + panel_dx + panel_w / 2
glass_z0, glass_z1 = disp_zc - panel_h / 2, disp_zc + panel_h / 2
inside = (glass_x0 <= -win_hw and win_hw <= glass_x1 and glass_z0 <= frame_zc - win_hh and frame_zc + win_hh <= glass_z1)
report.append("DISPLAY window x[%.1f,%.1f] z[%.1f,%.1f] (%.1f x %.1f mm); module centre at x=%+.1f, header end at %s; visible frame offset from the window centre "
              "dx %.2f dz %.2f mm; window inside the glass: %s; PCB spans x[%.1f,%.1f] (side walls at +-%.1f)"
              % (-win_hw, win_hw, frame_zc - win_hh, frame_zc + win_hh, 2 * win_hw, 2 * win_hh, module_x, "-X" if hdr_dir < 0 else "+X",
                 module_x + frame_dx, 0.0, "yes" if inside else "NO <-- CHECK", module_x - pcb_w / 2, module_x + pcb_w / 2, inner_x))

# ----------------------------------------------------------------------------- stability check
rho = 1.24e-3
items = [(shell.Volume * rho, cm(shell)), (cover.Volume * rho, cm(cover)), (divider.Volume * rho, cm(divider))]
for n, g in (("panel", 6.0), ("dispcb", 8.0), ("radar", 4.0), ("bh1750", 2.0), ("esp32c3", 3.0), ("scd40", 3.0), ("sht40", 2.0)):
    items.append((g, cm(mock[n])))
items.append((14.0, V(0, 15, H / 2)))                 # dupont connectors + wires (assumed, roughly mid-body)
mb = sum(m for m, _ in items)
com = V(sum(m * c.x for m, c in items) / mb, sum(m * c.y for m, c in items) / mb, sum(m * c.z for m, c in items) / mb)
dz, dy = com.z - pivot_z, com.y - pivot_y
L_f = (z_head + head_h) - z_slot0
eps_f = 1.5 * stud_wall * head_over / L_f ** 2
report.append("SWIVEL snap: finger length %.1f mm, wall %.1f, head overhang %.1f -> strain ~%.1f %% (PLA ok < ~2.5 %%, PETG < ~4 %%)" % (L_f, stud_wall, head_over, eps_f * 100))
report.append("--- STABILITY ---")
report.append("body mass ~%.0f g, COM at x=%.1f y=%.1f z=%.1f; pivot z=%.1f y=%.1f -> COM %.1f mm above / %.1f mm behind the pivot  (set pivot_z=%.0f)"
              % (mb, com.x, com.y, com.z, pivot_z, pivot_y, dz, dy, round(com.z)))
g = 9.81e-3
for ang in (20, 40):
    a = math.radians(ang)
    report.append("  tilt %2d deg: weight torque about pivot = %.1f N*mm" % (ang, mb * g * (dz * math.sin(a) + dy * math.cos(a))))
I_arm = arm_w * arm_t ** 3 / 12.0
F_pre = 3 * 2000.0 * I_arm * arm_preload / (pz ** 3)
fric = 2 * 0.35 * F_pre * (arm_w / 3.0)
eps_inst = 3 * arm_t * arm_preload / (2 * pz ** 2)            # arms only flex by the preload (pins are inserted afterwards)
need = mb * g * (abs(dz) * math.sin(math.radians(40)) + abs(dy))
report.append("arm preload %.2f mm/side -> ~%.1f N/arm, friction ~%.1f N*mm vs ~%.1f N*mm needed at 40 deg (margin x%.1f); install strain ~%.1f %%"
              % (arm_preload, F_pre, fric, need, fric / max(need, 1e-6), eps_inst * 100))
stand = [(yoke.Volume * rho, cm(yoke)), (base.Volume * rho, cm(base))] + [(p.Volume * rho, cm(p)) for p in pins_nom]
ms = sum(m for m, _ in stand)
for ang in (0, 40, -40):
    a = math.radians(ang)
    comy = pivot_y + dy * math.cos(a) + dz * math.sin(a)
    tot_y = (mb * comy + sum(m * c.y for m, c in stand)) / (mb + ms)
    report.append("  tilt %+3d deg: combined COM %.1f mm from the base centre (base radius %.0f) -> %s"
                  % (ang, abs(tot_y - swivel_y), base_d / 2, "stable" if abs(tot_y - swivel_y) < base_d / 2 - 5 else "TIPS"))

# ----------------------------------------------------------------------------- document + export
try:
    here = os.path.dirname(os.path.abspath(__file__))
except NameError:
    here = os.getcwd()
stl_dir = os.path.abspath(os.path.join(here, "..", "stl"))
os.makedirs(stl_dir, exist_ok=True)

doc = App.newDocument("SniffyHousing")

def add(name, shape, placement=None):
    o = doc.addObject("Part::Feature", name)
    o.Shape = shape
    if placement is not None:
        o.Placement = placement
    return o

add("FrontShell", shell, App.Placement(body_lift, App.Rotation()))
add("BackCover", cover, App.Placement(body_lift, App.Rotation()))
add("Divider", divider, App.Placement(body_lift, App.Rotation()))
add("Yoke", yoke)
add("Base", base)
add("CableClip", cable_clip_on_yoke)
add("WallBracket_alt", wall_bracket, App.Placement(V(200, 0, 0), App.Rotation()))
pass
for i_, p_ in enumerate(pins_nom):
    add("PivotPin%d" % (i_ + 1), p_)
for n, m in mock.items():
    add("MOCK_" + n, m, App.Placement(body_lift, App.Rotation()))
for n, (own, (hard, soft)) in wires.items():
    add("MOCK_dupont_" + n, hard, App.Placement(body_lift, App.Rotation()))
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

# ESP32 stick ridge: the flexing contact is added last so the collision checks above see the rigid arm only
_ridge = fuse_all(flex_bumps[0], flex_bumps[1:])
report.append("STICK ridge presses the ESP32 board by %.2f mm (the arm flexes; arm strain ~%.2f %%); ridge vs board overlap %.2f mm3"
              % (stick_bump - stick_gap, 1.5 * stick_t * (stick_bump - stick_gap + 0.2) / ((_yb - t_front) ** 2) * 100, overlap(_ridge, mock["esp32c3"])))
shell = shell.fuse(_ridge).removeSplitter() if False else shell.fuse(_ridge)

# geometry the doc renderer needs (hardware/tools/render_docs.py), body frame, mm
import json as _json
_json.dump({
    "display_active": {"x0": -frame_w / 2, "x1": frame_w / 2, "z0": frame_zc - frame_h / 2, "z1": frame_zc + frame_h / 2, "y": panel_y0},
    "display_window": {"x0": -win_hw, "x1": win_hw, "z0": frame_zc - win_hh, "z1": frame_zc + win_hh},
    "D": D, "body_lift": gap_bottom, "yoke_back_y": pivot_y + arm_w / 2, "base_shift": 5 + base_t,
    "clip_z": clip_z, "wall_bracket_shift": pivot_z - arm_w / 2,
}, open(os.path.join(here, "render_meta.json"), "w"), indent=1)

export("sniffy_front_shell", shell, 90, (0, 0, 0))
export("sniffy_back_cover", cover, -90, (0, 0, D))
export("sniffy_divider", divider, 180, (0, Ds, div_z + div_t))   # turned over: the partition fin stands on the plate
export("sniffy_stand_yoke", yoke, -90, (0, 0, pivot_y + arm_w / 2))   # lying on its back edge: low, wide, strong arms
export("sniffy_stand_base", base, 0, (0, 0, 5 + base_t))
export("sniffy_wall_bracket", wall_bracket, 0, (0, 0, -(pivot_z - arm_w / 2)))          # lying on its bottom face
export("sniffy_cable_clip", cable_clip, 0, (0, 0, 0))                                      # flat
for _n, _cl in clips.items():                      # printed on their side: the extrusion axis (X) becomes the vertical axis, prongs bend in the layer plane
    _c = _cl.copy()
    if clip_x[_n] is not None:                    # clips along Z-walls (extruded along X) are turned so that X becomes the vertical axis; the X-axis ones already print flat
        _c.rotate(V(0, 0, 0), V(0, 1, 0), 90)
    _b = _c.BoundBox
    export("sniffy_clip_" + _n, _c, 0, (-_b.XMin, -_b.YMin, -_b.ZMin))
pass
_pin_up = pin_print.copy()                       # print upright, head down: axis +X -> +Z
_pin_up.translate(V(-(W / 2 + 0.3 + arm_t + pin_head_t), -pivot_y, -pz))
_pin_up.rotate(V(0, 0, 0), V(0, 1, 0), 90)
_bb = _pin_up.BoundBox
export("sniffy_pivot_pin", _pin_up, 0, (-(_bb.XMin + _bb.XMax) / 2, -(_bb.YMin + _bb.YMax) / 2, -_bb.ZMin))

print("\n".join(report))

# ----------------------------------------------------------------------------- PREVIEW MODELS (docs renders only)
# Visual stand-ins for the real parts, built from typical public dimensions (NOT manufacturer CAD).
# Only exported when SNIFFY_PREVIEW_DIR is set:  SNIFFY_PREVIEW_DIR=/tmp/prev freecadcmd build_housing.py
# then:  python3 ../tools/render_docs.py /tmp/prev   (see hardware/tools)
pv_dir = os.environ.get("SNIFFY_PREVIEW_DIR")
if pv_dir:
    import json
    os.makedirs(pv_dir, exist_ok=True)
    groups, colors = {}, {}

    def grp(name, color, shapes):
        groups[name] = shapes if isinstance(shapes, list) else [shapes]
        colors[name] = color

    def tube(points, r=0.55):
        out = []
        for a, b in zip(points[:-1], points[1:]):
            d = V(*b) - V(*a)
            if d.Length > 1e-6:
                out.append(Part.makeCylinder(r, d.Length, V(*a), d))
            out.append(Part.makeSphere(r, V(*b)))
        return out

    # --- display module (PCB, panel, white connector + plug)
    d_out = -hdr_dir                                   # direction the display cable leaves the connector (+1 = +X)
    grp("divider", (205, 212, 225), divider)
    grp("disp_pcb", (20, 20, 25), box(module_x - pcb_w / 2, module_x + pcb_w / 2, pcb_y0, pcb_y1, disp_zc - pcb_h / 2, disp_zc + pcb_h / 2))
    grp("disp_panel", (235, 235, 230), mock["panel"])
    grp("disp_parts", (70, 70, 78), [dp(*t) for t in disp_part_list + disp_fpc_parts[:1]])
    grp("disp_flex", (230, 160, 40), dp(*disp_fpc_parts[1]))
    _ca, _cb = sorted((xu(disp_conn_edge - disp_conn_depth), xu(disp_conn_edge)))
    _pa, _pb = sorted((xu(disp_conn_edge), xu(disp_conn_edge) + d_out * disp_plug_len))
    grp("disp_conn", (245, 245, 240), [box(_ca, _cb, pcb_y1, pcb_y1 + disp_conn_h, disp_zc - disp_conn_l / 2, disp_zc + disp_conn_l / 2),
                                       box(_pa, _pb, pcb_y1 + 0.2, pcb_y1 + disp_conn_h + 0.3, disp_zc - disp_conn_l / 2 - 0.3, disp_zc + disp_conn_l / 2 + 0.3)])
    # --- ESP32-C3 SuperMini (standing on its long edge, components towards the wall)
    grp("esp_pcb", (30, 30, 45), box(esp_xp, esp_xp + esp_t, esp_y0, esp_y1, esp_z0, esp_z1))
    grp("esp_parts", (190, 195, 200), [box(esp_xp + esp_t, esp_xp + esp_t + 1.1, esp_y0 + 0.6, esp_y0 + 0.6 + 16.6, esp_zc - 6.6, esp_zc + 6.6),
                                       box(esp_xp + esp_t, esp_xp + esp_t + esp_top, esp_y1 - 7.3, esp_y1, esp_zc - 4.5, esp_zc + 4.5)])
    pin_y = lambda i: esp_y0 + 1.1 + pn / 2 + i * pn
    hdr, dups = [], []
    for zrow in (esp_z1 - pn, esp_z0):
        hdr.append(box(esp_xp - HDR, esp_xp, esp_y0 + 1.1, esp_y0 + 1.1 + esp_hdr_rows * pn, zrow, zrow + pn))
    used_top, used_bot = [0, 1, 2, 3, 4, 5, 6, 7], list(range(8))
    for zrow, used in ((esp_z1 - pn, used_top), (esp_z0, used_bot)):
        for i in used:
            yy = pin_y(i)
            dups.append(box(esp_xp - HDR - DUP, esp_xp - HDR, yy - 1.2, yy + 1.2, zrow + 0.1, zrow + pn - 0.1))
    grp("esp_header", (15, 15, 15), hdr)
    grp("dupont", (70, 70, 80), dups)
    # --- SCD40 breakout (against the front wall, chip facing the back; 4-pin header row along Z, wires up through the divider notch)
    grp("scd_pcb", (30, 80, 170), box(scd_x0, scd_x1, scd_y0, scd_y1, scd_z0, scd_z0 + scd_h))
    grp("scd_chip", (200, 205, 210), box(scd_x0 + scd_chip_u - scd_chip / 2, scd_x0 + scd_chip_u + scd_chip / 2, scd_y1, scd_y1 + scd_chip_h,
                                         scd_zc - scd_chip / 2, scd_zc + scd_chip / 2))
    grp("scd_header", (15, 15, 15), box(scd_hx - pn / 2, scd_hx + pn / 2, scd_y1, scd_y1 + HDR, scd_zc - 2 * pn, scd_zc + 2 * pn))
    for i in range(4):
        zz = scd_zc - 1.5 * pn + i * pn
        groups.setdefault("dupont", []).append(box(scd_hx - 1.2, scd_hx + 1.2, scd_y1 + HDR, scd_y1 + L_CONN, zz - 1.2, zz + 1.2))
    grp("sht_pcb", (200, 40, 60), box(sht_x0, sht_x1, sht_y0, sht_y1, sht_z0, sht_z0 + sht_h))
    grp("sht_chip", (200, 205, 210), box(sht_x0 + sht_chip_u - sht_chip / 2, sht_x0 + sht_chip_u + sht_chip / 2, sht_y1, sht_y1 + sht_chip_h,
                                         sht_zc + sht_chip_dz - sht_chip / 2, sht_zc + sht_chip_dz + sht_chip / 2))
    grp("sht_header", (15, 15, 15), box(sht_hx - pn / 2, sht_hx + pn / 2, sht_y1, sht_y1 + HDR, sht_zc - 2 * pn, sht_zc + 2 * pn))
    for i in range(4):
        zz = sht_zc - 1.5 * pn + i * pn
        groups.setdefault("dupont", []).append(box(sht_hx - 1.2, sht_hx + 1.2, sht_y1 + HDR, sht_y1 + L_CONN, zz - 1.2, zz + 1.2))
    for _n, _cl in clips.items():
        grp("clip_" + _n, (232, 232, 235), _cl)
    grp("esp_stick", (232, 232, 235), [stick_solid] + flex_bumps)
    # --- LD2410C radar (antenna side faces the front wall)
    grp("radar_pcb", (25, 60, 200, 0) if False else (20, 70, 150), box(radar_x - radar_w / 2, radar_x + radar_w / 2, radar_y0, radar_y1, strip_zc - radar_h / 2, strip_zc + radar_h / 2))
    grp("radar_parts", (60, 60, 65), radar_parts)
    groups["esp_header"].append(box(radar_hx - 2.5 * pn, radar_hx + 2.5 * pn, t_front + radar_t, radar_y1 + HDR, radar_hz - pn / 2, radar_hz + pn / 2))
    for i in range(5):
        xx = radar_hx - 2 * pn + i * pn
        groups["dupont"].append(box(xx - 1.2, xx + 1.2, radar_y1 + HDR, radar_y1 + L_CONN, radar_hz - 1.2, radar_hz + 1.2))
    # --- BH1750 (GY-302)
    grp("bh_pcb", (90, 50, 130), box(bh_x - bh_w / 2, bh_x + bh_w / 2, bh_y0, bh_y1, strip_zc - bh_h / 2, strip_zc + bh_h / 2))
    bx = bh_x + bh_w / 2 - 2.0
    groups["esp_header"].append(box(bx - pn / 2, bx + pn / 2, bh_y1, bh_y1 + HDR, strip_zc - 2.5 * pn, strip_zc + 2.5 * pn))
    for i in range(5):
        zz = strip_zc - 2 * pn + i * pn
        groups["dupont"].append(box(bx - 1.2, bx + 1.2, bh_y1 + HDR, bh_y1 + L_CONN, zz - 1.2, zz + 1.2))
    # --- illustrative wires (shared nets such as 3V3/GND/SDA/SCL share ESP pins here; a real build needs a splitter/hub)
    xe = esp_xp - HDR - DUP                                 # dupont end face on the ESP32
    zb_row, zt_row = esp_z0 + pn / 2, esp_z1 - pn / 2
    cols_disp = [(150, 90, 40), (220, 40, 40), (240, 140, 30), (240, 220, 40), (50, 170, 70), (50, 100, 220), (150, 70, 190), (150, 150, 150)]
    wires_ = []
    xp, yp = xu(disp_conn_edge) + d_out * disp_plug_len, pcb_y1 + 1.8
    for i in range(8):
        zp = disp_zc + (i - 3.5) * 2.0
        lane = 9.0 + i * 1.2
        pts = [(xp, yp, zp), (xp + d_out * 7, yp, zp), (xp + d_out * 7, lane, zp + 6), (xp + d_out * 7, lane, 50), (xe - 6, lane, zb_row), (xe, pin_y(i), zb_row)]
        grp("wire_d%d" % i, cols_disp[i], tube(pts))
    cols5 = [(220, 40, 40), (20, 20, 20), (240, 220, 40), (50, 170, 70), (245, 245, 245)]
    for i in range(5):       # radar -> ESP top row (5 pins along X on the long edge)
        xx = radar_hx - 2 * pn + i * pn
        lane = 22.5 + i * 0.9
        pts = [(xx, radar_y1 + L_CONN, radar_hz), (xx, lane, radar_hz), (xe - 8, lane, zt_row), (xe - 6, pin_y(i), zt_row), (xe, pin_y(i), zt_row)]
        grp("wire_r%d" % i, cols5[i], tube(pts))
    for i in range(4):       # BH1750 -> ESP top row
        z0 = strip_zc - 1.5 * pn + i * pn
        pts = [(bx, bh_y1 + L_CONN, z0), (bx, 22.0, z0), (bx + 4, 24.0, z0), (xe - 9, 24.0, z0), (xe - 6, pin_y(4 + i), zt_row), (xe, pin_y(4 + i), zt_row)]
        grp("wire_b%d" % i, cols5[i], tube(pts))
    for i in range(4):       # SCD40 -> ESP top row: from the header stack end straight up through the divider notch
        zz = scd_zc - 1.5 * pn + i * pn
        lane = 14.0 + i * 1.6
        pts = [(scd_hx, scd_y1 + L_CONN, zz), (scd_hx, lane, zz + 2), (scd_hx + 0.3, lane, div_z + div_t + 3), (scd_hx + 1, lane, 40), (scd_hx + 1, lane, 66), (xe - 5, lane + 1, zt_row), (xe, pin_y(4 + i), zt_row)]
        grp("wire_s%d" % i, cols5[i], tube(pts))
    for i in range(4):       # SHT40 -> ESP top row: straight up through its own divider notch
        zz = sht_zc - 1.5 * pn + i * pn
        lane = 15.0 + i * 1.6
        pts = [(sht_hx, sht_y1 + L_CONN, zz), (sht_hx, lane, zz + 2), (sht_hx + 0.3, lane, div_z + div_t + 3), (sht_hx + 1, lane, 40), (sht_hx + 1, lane, 66), (xe - 5, lane + 1, zt_row), (xe, pin_y(4 + i), zt_row)]
        grp("wire_h%d" % i, cols5[i], tube(pts))
    for name, shapes in groups.items():
        sh = shapes[0]
        for s_ in shapes[1:]:
            sh = sh.fuse(s_)
        tmp = App.newDocument("pv_" + name)
        o = tmp.addObject("Part::Feature", name)
        o.Shape = sh
        tmp.recompute()
        Mesh.export([o], os.path.join(pv_dir, name + ".stl"))
        App.closeDocument(tmp.Name)
    tmp = App.newDocument("pv_shell")
    o = tmp.addObject("Part::Feature", "shell")
    o.Shape = shell
    tmp.recompute()
    Mesh.export([o], os.path.join(pv_dir, "shell.stl"))
    App.closeDocument(tmp.Name)
    colors["shell"] = (232, 232, 235)
    json.dump({k: list(v) for k, v in colors.items()}, open(os.path.join(pv_dir, "colors.json"), "w"))
    print("preview models written to", pv_dir)
