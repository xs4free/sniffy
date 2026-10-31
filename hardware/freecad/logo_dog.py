"""Dog-head profile for the engraved logo (pure data, no FreeCAD import). Units: arbitrary, ~13 wide x 10 tall.
The head faces right (towards the name). Closed shapes are interpolated with a periodic spline in build_housing.py."""
HEAD = [(0.0, 0.5), (-0.6, 3.0), (-0.5, 5.6), (0.6, 7.9), (2.4, 9.3), (4.6, 9.7), (6.4, 9.0), (7.5, 7.7), (9.3, 7.0),
        (11.4, 6.6), (12.7, 5.9), (13.1, 4.8), (12.5, 3.9), (11.0, 3.5), (9.2, 3.0), (7.6, 2.0), (6.2, 0.7), (5.0, 0.0), (2.5, 0.0)]
EAR = [(2.2, 9.0), (4.4, 8.9), (5.3, 7.2), (5.0, 5.0), (4.0, 3.6), (2.9, 3.4), (2.0, 4.6), (1.6, 6.6)]
EYE = (6.7, 6.5, 0.45)          # x, y, radius (filled dot)
NOSE = (11.3, 5.3, 0.55, 0.55)  # x, y, rx, ry (filled)
TILT_DEG = -8.0                 # rotate the whole head (negative = nose down, "sniffing")
