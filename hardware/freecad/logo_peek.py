"""Peeking-dog logo for the front face (pure data, no FreeCAD import). Units: mm, absolute housing coordinates (x, z).
The dog's head rises above the top edge of the display window (the "ledge"): crown, floppy ears, the right eye and the nose are
engraved, the LEFT EYE is the Ø5 light-sensor hole (cut separately), and two paws rest on the window edge.
Every piece is an OPEN smooth curve (a spline through the points); build_housing.py turns it into a constant-width V-carved stroke.
`build(xc, zl, ez)`: xc = head centre x, zl = z where the strokes meet the ledge, ez = z of the eyes."""

def build(xc, zl, ez):
    def P(pts, mirror=False):
        return [(xc + (-dx if mirror else dx), zl + dz) for dx, dz in pts]
    # head: from the ledge on one side, over the crown, down to the ledge on the other side (relative: dx from xc, dz from the ledge)
    head = [(-11.4, 0.0), (-12.5, 4.5), (-12.6, 9.5), (-11.0, 14.6), (-7.4, 18.3), (-2.6, 19.9), (2.6, 19.9), (7.4, 18.3), (11.0, 14.6),
            (12.6, 9.5), (12.5, 4.5), (11.4, 0.0)]
    # floppy ear (right side; the left one is the mirror image): starts on the crown line, hangs outwards, ends on the cheek line
    ear = [(9.0, 17.0), (12.6, 17.6), (14.9, 13.8), (15.0, 9.6), (13.9, 7.6), (12.5, 6.9)]
    # nose + mouth (relative to the head centre)
    mouth_l = [(0.0, 6.0), (0.0, 4.6), (-1.7, 3.5), (-3.4, 3.6)]
    mouth_r = [(-dx, dz) for dx, dz in mouth_l]
    # paws on the ledge (right one; the left is the mirror image): arch with two toe lines
    paw = [(4.3, 0.0), (4.2, 1.7), (5.3, 2.9), (6.8, 3.2), (8.3, 2.9), (9.4, 1.7), (9.3, 0.0)]
    toe1 = [(6.0, 3.0), (6.0, 1.5)]
    toe2 = [(7.6, 3.0), (7.6, 1.5)]
    # right eye: an open ring (a filled disc would be an unsupported roof when the shell prints front-face-down); the gap is
    # the "highlight". Centreline radius 3.2 + stroke 0.8 = outer O7.2, the same as the light hole (the left eye); the centre
    # is the mirror of the light hole about the head centre (xc +/- 6.75 with logo_eye_gap 13.5). The arc starts at 75 deg
    # (not 70) so its upper-right end keeps 0.8 mm to the head outline.
    import math
    ring = [(xc + 6.75 + 3.2 * math.cos(math.radians(a)), ez + 3.2 * math.sin(math.radians(a))) for a in range(75, 356, 20)]
    open_pieces = [ring, P(head), P(ear), P(ear, True), P(mouth_l), P(mouth_r), P(paw), P(paw, True), P(toe1), P(toe1, True), P(toe2), P(toe2, True)]
    # filled dots (x, z, radius): nose
    dots = [(xc, zl + 6.6, 1.3)]
    return open_pieces, dots
