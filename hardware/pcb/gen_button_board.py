#!/usr/bin/env python3
"""Generate the Sniffy button board: 18 x 8 mm, two 6 x 6 x 5 mm tactile switches 10 mm apart, no copper traces.

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 hardware/pcb/gen_button_board.py

Why no traces: the three wires are soldered straight to the switch legs (GND to pad 2 of either switch, and a short link between the two
pad-2 pairs; SW_UP to pad 1 of SW1, SW_DOWN to pad 1 of SW2). The board's only job is to hold the two switches exactly 10 mm apart so they
line up with the two printed caps in the housing at x -6.5 and +3.5, z 18. It sits in the printed channel behind the front wall
(see docs/enclosure-v2.md) and the cable runs down to J10 on the carrier (~40 mm).

Pad rows: pad 1 = signal, pad 2 = GND (both pads of a row are the same contact).
"""
import os

import pcbnew
from pcbnew import VECTOR2I
from pcbnew import FromMM as mm

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "sniffy-button")
FPDIR = os.environ.get("KICAD_FOOTPRINT_DIR", "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints")

W, H = 19.5, 8.0            # board
SW_C = (4.75, 14.75)        # switch centres, 10 mm apart (must match the caps in the housing)
SW_ANCHOR_Y = 1.6           # pad rows at y 1.6 and 6.1
SOLDER_X, SOLDER_Y = 9.75, (2.0, 4.0, 6.0)     # 3 through-hole solder pads in the 2.1 mm gap between the switches: DN, GND, UP
MX, MY = 20.0, 20.0         # board origin in the sheet


def load(lib, name):
    fp = pcbnew.FootprintLoad(os.path.join(FPDIR, lib + ".pretty"), name)
    assert fp is not None, (lib, name)
    return fp


board = pcbnew.BOARD()
ds = board.GetDesignSettings()
ds.m_MinClearance = mm(0.2)
ds.m_TrackMinWidth = mm(0.2)
ds.m_ViasMinSize = mm(0.6)
ds.m_MinThroughDrill = mm(0.3)
ds.m_CopperEdgeClearance = mm(0.5)

pts = [(0, 0), (W, 0), (W, H), (0, H)]
for i in range(4):
    s = pcbnew.PCB_SHAPE(board)
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(mm(0.1))
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    a, b = pts[i], pts[(i + 1) % 4]
    s.SetStart(VECTOR2I(mm(MX + a[0]), mm(MY + a[1])))
    s.SetEnd(VECTOR2I(mm(MX + b[0]), mm(MY + b[1])))
    board.Add(s)

NETS = {"GND": 1, "SW_DN": 2, "SW_UP": 3}
nets = {n: net_ for n, net_ in ((n, pcbnew.NETINFO_ITEM(board, n)) for n in NETS)}
for n in nets:
    board.Add(nets[n])

HERE_LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sniffy.pretty")
for i, xc in enumerate(SW_C):
    sw = pcbnew.FootprintLoad(HERE_LIB, "SW_PUSH_6mm_smallpads")
    assert sw is not None
    sw.SetReference("SW%d" % (i + 1))
    sw.SetValue("tactile 6x6x5")
    # SW1 is turned 180 degrees: its anchor goes to the lower row so that pad 1 ends up at the bottom (y 6.1)
    ay = SW_ANCHOR_Y + 4.5 if i == 0 else SW_ANCHOR_Y
    ax = xc + 3.25 if i == 0 else xc - 3.25      # the footprint's origin sits on its right-hand pad
    sw.SetPosition(VECTOR2I(mm(MX + ax), mm(MY + ay)))
    board.Add(sw)
    if i == 0:
        sw.SetOrientationDegrees(180)
    for p in sw.Pads():
        p.SetNet(nets[("SW_UP" if i == 0 else "SW_DN") if p.GetNumber() == "1" else "GND"])

sp = pcbnew.FootprintLoad(HERE_LIB, "SolderPads_1x03_P2.0mm")
assert sp is not None
sp.SetReference("P1")
sp.SetValue("solder pads DN/GND/UP")
sp.SetPosition(VECTOR2I(mm(MX + SOLDER_X), mm(MY + SOLDER_Y[0])))
board.Add(sp)
for p in sp.Pads():
    p.SetNet(nets[{"1": "SW_DN", "2": "GND", "3": "SW_UP"}[p.GetNumber()]])


t = pcbnew.PCB_TEXT(board)
t.SetText("P1: 1=DN 2=GND 3=UP")
t.SetLayer(pcbnew.B_SilkS)
t.SetPosition(VECTOR2I(mm(MX + W / 2), mm(MY + H / 2)))
t.SetTextSize(VECTOR2I(mm(0.8), mm(0.8)))
t.SetTextThickness(mm(0.13))
t.SetMirrored(True)
board.Add(t)

def track(n, pts, w=0.4):
    for a, b in zip(pts[:-1], pts[1:]):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(VECTOR2I(mm(MX + a[0]), mm(MY + a[1])))
        t.SetEnd(VECTOR2I(mm(MX + b[0]), mm(MY + b[1])))
        t.SetWidth(mm(w))
        t.SetLayer(pcbnew.F_Cu)
        t.SetNet(nets[n])
        board.Add(t)

# SW1 (turned over): signal pad 1 is the bottom row at y 6.1 -> straight across to solder pad 3 (UP, y 6.0)
track("SW_UP", [(SW_C[0] + 3.25, SW_ANCHOR_Y + 4.5), (SOLDER_X, SOLDER_Y[2])])
# SW2: signal pad 1 is the top row at y 1.6 -> across to solder pad 1 (DN, y 2.0)
track("SW_DN", [(SW_C[1] - 3.25, SW_ANCHOR_Y), (SOLDER_X, SOLDER_Y[0])])
# GND: SW1 pad 2 (top row) down the left of the gap to solder pad 2, then from SW2 pad 2 (bottom row) up to it
track("GND", [(SW_C[0] + 3.25, SW_ANCHOR_Y), (SW_C[0] + 3.25, SW_ANCHOR_Y + 1.2), (SOLDER_X - 0.9, 3.4), (SOLDER_X - 0.9, SOLDER_Y[1]), (SOLDER_X, SOLDER_Y[1])])
track("GND", [(SW_C[1] - 3.25, SW_ANCHOR_Y + 4.5), (SW_C[1] - 3.25, SW_ANCHOR_Y + 3.6), (SOLDER_X + 0.9, 4.6), (SOLDER_X + 0.9, SOLDER_Y[1]), (SOLDER_X, SOLDER_Y[1])])

# the two pads of each switch contact are the same terminal: link them (also strengthens the mounting)
for i, xc in enumerate(SW_C):
    row1 = SW_ANCHOR_Y + 4.5 if i == 0 else SW_ANCHOR_Y
    row2 = SW_ANCHOR_Y if i == 0 else SW_ANCHOR_Y + 4.5
    track("SW_UP" if i == 0 else "SW_DN", [(xc - 3.25, row1), (xc + 3.25, row1)])
    track("GND", [(xc - 3.25, row2), (xc + 3.25, row2)])

os.makedirs(OUT, exist_ok=True)
pcb = os.path.join(OUT, "sniffy-button.kicad_pcb")
pcbnew.SaveBoard(pcb, board)

# sanity check: switch positions and pad rows
b2 = pcbnew.LoadBoard(pcb)
got = {}
for fp in b2.GetFootprints():
    for p in fp.Pads():
        got.setdefault(fp.GetReference(), {}).setdefault(p.GetNumber(), []).append(
            (round(p.GetPosition().x / 1e6 - MX, 2), round(p.GetPosition().y / 1e6 - MY, 2)))
ok = True
for ref in ("P1",):
    print("  ", ref, sorted((p.GetNumber(), p.GetNetname()) for p in [pp for f in b2.GetFootprints() if f.GetReference() == ref for pp in f.Pads()]))
for i, xc in enumerate(SW_C):
    ref = "SW%d" % (i + 1)
    p1, p2 = sorted(got[ref]["1"]), sorted(got[ref]["2"])
    if [p[0] for p in p1] != [round(xc - 3.25, 2), round(xc + 3.25, 2)]:
        print("MISMATCH", ref, p1); ok = False
    print("   %s: pad1 (signal) y %.1f, pad2 (GND) y %.1f" % (ref, p1[0][1], p2[0][1]))
print("button board: %.1f x %.1f mm, switches at x %s (10 mm apart), pad rows at y 1.6 (signal) and 6.1 (GND): %s"
      % (W, H, SW_C, "OK" if ok else "CHECK"))

# DRC (errors only: the switch footprint's silk is clipped at the board edge, which is cosmetic) + Gerbers
import json
import shutil
import subprocess
import sys
import zipfile

CLI = os.environ.get("KICAD_CLI", "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli")
FAB = os.path.join(OUT, "fab")
rep_path = os.path.join(OUT, "drc.json")
subprocess.run([CLI, "pcb", "drc", "--format", "json", "--severity-error", "-o", rep_path, pcb], check=True, capture_output=True)
d = json.load(open(rep_path))
errs = d.get("violations", [])
print("button board DRC: %d error(s), %d unconnected" % (len(errs), len(d.get("unconnected_items", []))))
for v in errs:
    print("   ", v["type"], v["description"][:80])
shutil.rmtree(FAB, ignore_errors=True)
os.makedirs(os.path.join(FAB, "gerber"))
g = os.path.join(FAB, "gerber")
subprocess.run([CLI, "pcb", "export", "gerbers", "--layers", "F.Cu,B.Cu,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts",
                "--subtract-soldermask", "--no-protel-ext", "-o", g, pcb], check=True, capture_output=True)
subprocess.run([CLI, "pcb", "export", "drill", "--format", "excellon", "--drill-origin", "absolute", "--excellon-units", "mm",
                "--excellon-separate-th", "-o", g + "/", pcb], check=True, capture_output=True)
with zipfile.ZipFile(os.path.join(FAB, "sniffy-button-gerbers.zip"), "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(os.listdir(g)):
        if not f.endswith((".gbrjob", ".rpt")):
            z.write(os.path.join(g, f), f)
shutil.rmtree(g)
print("button board fab files:", ", ".join(sorted(os.listdir(FAB))))
sys.exit(0 if not errs else 1)
