#!/usr/bin/env python3
"""Export everything needed to order the carrier from PCBWay (or any fab) and the 1:1 paper test.

    python3 hardware/pcb/export_fab.py            # after gen_pcb.py

Writes into hardware/pcb/sniffy-carrier/fab/:
  sniffy-carrier-gerbers.zip   Gerber + Excellon drill (upload this to PCBWay)
  sniffy-carrier-paper-test.pdf  1:1 front view: print at 100 % ("actual size") and hold the real modules against it
and runs DRC (must be 0 violations, 0 unconnected).
"""
import json
import os
import shutil
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "sniffy-carrier")
PCB = os.path.join(D, "sniffy-carrier.kicad_pcb")
FAB = os.path.join(D, "fab")
CLI = os.environ.get("KICAD_CLI", "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli")


def run(*a):
    r = subprocess.run([CLI, *a], capture_output=True, text=True)
    if r.returncode:
        print(r.stdout, r.stderr)
        sys.exit(1)


shutil.rmtree(FAB, ignore_errors=True)
os.makedirs(os.path.join(FAB, "gerber"))
run("pcb", "drc", "--format", "json", "--severity-all", "--all-track-errors", "-o", os.path.join(D, "drc.json"), PCB)
d = json.load(open(os.path.join(D, "drc.json")))
print("DRC: %d violation(s), %d unconnected" % (len(d["violations"]), len(d["unconnected_items"])))
for v in d["violations"]:
    print("   %s: %s" % (v["type"], v["description"]))
ok = not d["violations"] and not d["unconnected_items"]
g = os.path.join(FAB, "gerber")
run("pcb", "export", "gerbers", "--layers", "F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts",
    "--subtract-soldermask", "--no-protel-ext", "-o", g, PCB)
run("pcb", "export", "drill", "--format", "excellon", "--drill-origin", "absolute", "--excellon-units", "mm",
    "--excellon-separate-th", "-o", g + "/", PCB)
with zipfile.ZipFile(os.path.join(FAB, "sniffy-carrier-gerbers.zip"), "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(os.listdir(g)):
        if not f.endswith((".gbrjob", ".rpt")):
            z.write(os.path.join(g, f), f)
shutil.rmtree(g)
run("pcb", "export", "pdf", "--layers", "F.Mask,F.Silkscreen,Dwgs.User,Edge.Cuts", "--black-and-white", "--mode-single",
    "-o", os.path.join(FAB, "sniffy-carrier-paper-test.pdf"), PCB)
print("fab files:", ", ".join(sorted(os.listdir(FAB))))
print("RESULT:", "ready for the fab (still: verify the assumed pin orders on the paper test)" if ok else "FAIL")
sys.exit(0 if ok else 1)
