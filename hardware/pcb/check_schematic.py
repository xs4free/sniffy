#!/usr/bin/env python3
"""Verify the generated carrier schematic with KiCad itself:
  1. ERC (kicad-cli sch erc) must report no errors,
  2. the netlist KiCad extracts must match the intended pin map (pinmap.json) exactly – pin by pin,
  3. exports a PDF of the schematic and a BOM (CSV) next to it.
Exit code 1 on any failure.
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = "sniffy-carrier"
D = os.path.join(HERE, PROJ)
SCH = os.path.join(D, PROJ + ".kicad_sch")
CLI = os.environ.get("KICAD_CLI", "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli")
fail = False

# 1. ERC
erc = os.path.join(D, "erc.json")
subprocess.run([CLI, "sch", "erc", "--format", "json", "--severity-all", "-o", erc, SCH], check=True, capture_output=True)
rep = json.load(open(erc))
viol = [v for s in rep.get("sheets", []) for v in s.get("violations", [])]
errors = [v for v in viol if v.get("severity") == "error"]
warnings = [v for v in viol if v.get("severity") != "error"]
print("ERC: %d error(s), %d warning(s)" % (len(errors), len(warnings)))
for v in viol:
    print("   %-7s %s: %s" % (v.get("severity"), v.get("type"), v.get("description")))
fail |= bool(errors)

# 2. netlist vs intended pin map
net = os.path.join(D, PROJ + ".net")
subprocess.run([CLI, "sch", "export", "netlist", "--format", "kicadsexpr", "-o", net, SCH], check=True, capture_output=True)
text = open(net).read()
tokens = re.findall(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()"]+', text)
def parse(i=0):
    out = []
    while i < len(tokens):
        t = tokens[i]
        if t == "(":
            sub, i = parse(i + 1); out.append(sub)
        elif t == ")":
            return out, i + 1
        else:
            out.append(t.strip('"')); i += 1
    return out, i
tree = parse()[0][0]
got = {}
def field(node, key):
    return next((n[1] for n in node if isinstance(n, list) and n and n[0] == key), None)
for sec in tree:
    if isinstance(sec, list) and sec and sec[0] == "nets":
        for n in sec[1:]:
            name = field(n, "name").lstrip("/")
            for node in n:
                if isinstance(node, list) and node and node[0] == "node":
                    got[(field(node, "ref"), field(node, "pin"))] = name
intended = json.load(open(os.path.join(D, "pinmap.json")))
mismatch = []
for ref, pins in intended.items():
    for pin, want in pins.items():
        have = got.get((ref, pin))
        if want is None:
            if have is not None and not have.startswith("unconnected-"):
                mismatch.append("%s.%s should be unconnected, is on %s" % (ref, pin, have))
        elif have != want:
            mismatch.append("%s.%s should be %s, is %s" % (ref, pin, want, have))
nets = sorted({n for n in got.values() if not n.startswith("unconnected-")})
print("Netlist: %d pins checked, %d nets: %s" % (sum(len(p) for p in intended.values()), len(nets), ", ".join(nets)))
for x in mismatch:
    print("   MISMATCH", x)
fail |= bool(mismatch)

# 3. exports
subprocess.run([CLI, "sch", "export", "pdf", "-o", os.path.join(D, PROJ + ".pdf"), SCH], check=True, capture_output=True)
subprocess.run([CLI, "sch", "export", "bom", "-o", os.path.join(D, PROJ + "-bom.csv"),
                "--fields", "Reference,Value,Footprint,LCSC,${QUANTITY},${DNP}", "--labels", "Designator,Comment,Footprint,LCSC,Quantity,DNP", "--group-by", "Value,Footprint,LCSC,${DNP}", SCH],
               check=True, capture_output=True)
import csv
rows = list(csv.DictReader(open(os.path.join(D, PROJ + "-bom.csv"))))
jlc = [r for r in rows if r["LCSC"] and not r["DNP"]]                  # JLCPCB assembles only these (SMD with an LCSC number)
with open(os.path.join(D, PROJ + "-jlcpcb-bom.csv"), "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["Comment", "Designator", "Footprint", "LCSC"])
    for r in jlc:
        w.writerow([r["Comment"], r["Designator"], r["Footprint"].split(":")[-1], r["LCSC"]])
missing = [r["Designator"] for r in rows if not r["LCSC"] and "SMD" in r["Footprint"]]
if missing:
    print("   SMD part(s) without an LCSC number:", ", ".join(missing)); fail = True
print("exported %s.pdf, %s-bom.csv and %s-jlcpcb-bom.csv (%d SMD lines for JLCPCB assembly)" % (PROJ, PROJ, PROJ, len(jlc)))
print("RESULT:", "FAIL" if fail else "schematic OK (ERC clean, netlist matches the pin map)")
sys.exit(1 if fail else 0)
