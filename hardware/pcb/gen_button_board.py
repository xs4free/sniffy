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

W, H = 19.5, 8.0            # board: the pads span 18.5 mm, plus the 0.5 mm board-edge clearance each side
SW_C = (4.75, 14.75)        # switch centres, 10 mm apart, centred on the board (must match the caps in the housing)
SW_ANCHOR_Y = 1.6           # footprint anchor row: the pad rows then span y 0.6 .. 7.1 (0.6/0.9 mm from the edges)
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

for i, xc in enumerate(SW_C):
    sw = load("Button_Switch_THT", "SW_PUSH_6mm")
    sw.SetReference("SW%d" % (i + 1))
    sw.SetValue("tactile 6x6x5")
    sw.SetPosition(VECTOR2I(mm(MX + xc - 3.25), mm(MY + SW_ANCHOR_Y)))
    board.Add(sw)


t = pcbnew.PCB_TEXT(board)
t.SetText("SW1=UP SW2=DN  pad1=signal pad2=GND")
t.SetLayer(pcbnew.B_SilkS)
t.SetPosition(VECTOR2I(mm(MX + W / 2), mm(MY + H / 2)))
t.SetTextSize(VECTOR2I(mm(0.8), mm(0.8)))
t.SetTextThickness(mm(0.13))
t.SetMirrored(True)
board.Add(t)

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
for i, xc in enumerate(SW_C):
    ref = "SW%d" % (i + 1)
    p1 = sorted(got[ref]["1"])
    p2 = sorted(got[ref]["2"])
    want1 = [(round(xc - 3.25, 2), SW_ANCHOR_Y), (round(xc + 3.25, 2), SW_ANCHOR_Y)]
    want2 = [(round(xc - 3.25, 2), round(SW_ANCHOR_Y + 4.5, 2)), (round(xc + 3.25, 2), round(SW_ANCHOR_Y + 4.5, 2))]
    if p1 != want1 or p2 != want2:
        print("MISMATCH", ref, p1, p2)
        ok = False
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
