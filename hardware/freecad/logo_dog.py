"""Line-art sitting dog for the engraved logo (pure data, no FreeCAD import). Units: arbitrary, ~19 wide x 13.5 tall.
Style: continuous-line "wire" drawing, facing right (towards the name). Each piece is an OPEN smooth curve through the given points
(a spline); build_housing.py turns every piece into an engraved stroke of constant width and unions them.
Pieces that cross are split so that no single piece crosses itself."""

# head outline from the chin, over the nose, forehead and crown, down the back of the neck and back into the haunch + tail
BACK = [(14.3, 8.9), (15.2, 9.5), (15.4, 10.3), (14.5, 11.1), (13.1, 11.6), (11.7, 12.9), (9.9, 12.7), (8.9, 11.2), (8.4, 9.3),
        (7.2, 7.4), (5.4, 6.2), (3.6, 4.8), (2.5, 3.0), (2.7, 1.3), (4.2, 0.8), (5.8, 1.0), (7.0, 1.6)]
# chest: from under the chin down the front of the body to the front leg and paw
CHEST = [(13.6, 8.8), (12.4, 7.9), (11.8, 6.0), (12.0, 3.8), (11.8, 1.6), (12.6, 0.8), (14.0, 0.8), (14.9, 1.3)]
# back of the front leg
LEG = [(9.6, 5.6), (10.0, 3.6), (9.9, 1.6), (10.5, 0.7), (11.6, 0.7), (12.2, 1.0)]
# tail: from the haunch, sweeping out to the left and curling up
TAIL = [(3.0, 2.4), (1.4, 2.2), (0.0, 2.8), (-1.0, 4.0), (-0.9, 5.5), (0.0, 6.2)]
# pointed floppy ear hanging from the crown (open stroke: starts on the head line, ends short of its start so it never overlaps itself)
EAR = [(10.9, 12.5), (9.6, 10.9), (9.4, 9.0), (10.7, 8.7), (11.7, 10.2)]
EYE = (13.2, 10.2, 0.4)         # x, y, radius (filled dot)
NOSE = (14.8, 10.0, 0.5)        # x, y, radius (filled dot)
OPEN_PIECES = [BACK, CHEST, LEG, TAIL, EAR]
CLOSED_PIECES = []
TILT_DEG = 0.0
