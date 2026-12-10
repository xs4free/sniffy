#!/usr/bin/env python3
"""Generate the Sniffy v2 carrier-board schematic (KiCad 10) from the pin map below, then verify it.

    python3 hardware/pcb/gen_schematic.py          # writes sniffy-carrier/sniffy-carrier.kicad_sch (+ .kicad_pro)
    python3 hardware/pcb/check_schematic.py        # KiCad ERC + netlist compared with PINMAP (see README)

The carrier replaces all v1 dupont wires and splitters: the modules plug into sockets on one PCB.
Pin orders marked ASSUMED must be checked against the real modules before a PCB is ordered (see README.md).
"""
import json
import os
import re
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = "sniffy-carrier"
OUT = os.path.join(HERE, PROJ)
KICAD_SYM = os.environ.get("KICAD_SYMBOL_DIR", "/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols")

# ------------------------------------------------------------------------------------------------- design (single source)
# ref: (lib symbol, value, footprint, {pin number: net or None for not connected}, dnp, note)
PARTS = {
    # ESP32-C3 SuperMini (Tenstar), seen from the component side, USB-C up. ASSUMED common pinout: verify on your board.
    "J1": ("Connector_Generic:Conn_01x08", "ESP32-C3 SuperMini left", "Connector_PinSocket_2.54mm:PinSocket_1x08_P2.54mm_Vertical",
           {1: "+5V", 2: "GND", 3: "+3V3", 4: "SDA", 5: "EPD_DC", 6: "IO2", 7: "EPD_RST", 8: "EPD_BUSY"}, False,
           "pins 5V, GND, 3V3, GPIO4, GPIO3, GPIO2 -> expansion header, GPIO1, GPIO0", ""),
    "J2": ("Connector_Generic:Conn_01x08", "ESP32-C3 SuperMini right", "Connector_PinSocket_2.54mm:PinSocket_1x08_P2.54mm_Vertical",
           {1: "SCL", 2: "EPD_SCK", 3: "EPD_MOSI", 4: "IO8", 5: "IO9", 6: "EPD_CS", 7: "LD_TX", 8: "LD_RX"}, False,
           "pins GPIO5, GPIO6, GPIO7, GPIO8 -> expansion header, GPIO9 (BOOT) -> expansion header, GPIO10, GPIO20 (RX), GPIO21 (TX)", ""),
    # SCD40 breakout. ASSUMED order VCC, GND, SCL, SDA (differs between breakouts!)
    "J3": ("Connector_Generic:Conn_01x04", "SCD40 breakout", "Connector_PinSocket_2.54mm:PinSocket_1x04_P2.54mm_Vertical",
           {1: "SDA", 2: "SCL", 3: "+3V3", 4: "GND"}, False, "silkscreen read top to bottom on the paper: SDA, SCL, VCC, GND (owner, round 77)", ""),
    # BH1750 GY-302: VERIFIED from the owner's photo: ADDR, SDA, SCL, GND, VCC. ADDR open = 0x23.
    "J4": ("Connector_Generic:Conn_01x05", "BH1750 GY-302", "Connector_PinSocket_2.54mm:PinSocket_1x05_P2.54mm_Vertical",
           {1: "+3V3", 2: "GND", 3: "SCL", 4: "SDA", 5: None}, False, "silkscreen read top to bottom on the paper: VCC, GND, SCL, SDA, ADDR (owner, round 77)", ""),
    # HLK-LD2410C. ASSUMED order TX, RX, OUT, GND, VCC(5 V): verify on the module/datasheet.
    "J5": ("Connector_Generic:Conn_01x05", "HLK-LD2410C", "Connector_PinSocket_2.54mm:PinSocket_1x05_P2.54mm_Vertical",
           {1: "LD_TX", 2: "LD_RX", 3: None, 4: "GND", 5: "+5V"}, False, "ASSUMED order TX, RX, OUT, GND, VCC 5 V", ""),
    # WeAct 2.13" e-paper, plugged in with its own 2x4 header (pads 1..8, labelled on the board). VERIFIED from the owner's photo (round 72):
    # pad number = pin of the white connector: 1 BUSY, 2 RES, 3 D/C, 4 CS, 5 SCL(SCK), 6 SDA(MOSI), 7 GND, 8 VCC.
    # Odd pads form the row nearest the module's end edge (1 at the right, seen from the back); even pads the row behind it.
    "J6": ("Connector_Generic:Conn_02x04_Odd_Even", "WeAct 2.13 e-paper (2x4 header)", "sniffy:PinSocket_2x04_P2.54mm_WeAct_EPD",
           {1: "EPD_BUSY", 2: "EPD_RST", 3: "EPD_DC", 4: "EPD_CS", 5: "EPD_SCK", 6: "EPD_MOSI", 7: "GND", 8: "+3V3"}, False,
           "verified: pads 1..8 = BUSY, RES, D/C, CS, SCL, SDA, GND, VCC; mirrored on the carrier, see README", ""),
    # SHT40 breakout (main temperature/humidity sensor, I2C 0x44). Silkscreen order from the owner's photo (docs/measurements.md): SDA, SCL, GND, VIN.
    "J9": ("Connector_Generic:Conn_01x04", "SHT40 breakout", "Connector_PinSocket_2.54mm:PinSocket_1x04_P2.54mm_Vertical",
           {1: "+3V3", 2: "GND", 3: "SCL", 4: "SDA"}, False, "silkscreen read top to bottom on the paper: VIN, GND, SCL, SDA; on a thermally isolated strip", ""),
    # I2C expansion (Qwiic order) for an optional SHT40 / SGP41 later
    "J7": ("Connector_Generic:Conn_01x04", "I2C expansion", "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
           {1: "GND", 2: "+3V3", 3: "SDA", 4: "SCL"}, False, "Qwiic order GND, 3V3, SDA, SCL", ""),
    # No SMD parts at all (round 75): the board is ordered bare and everything is hand-soldered, so PCBWay needs no assembly.
    # Power comes in through the ESP32-C3 SuperMini's own USB-C (the cable leaves through the side wall): its 5V pin feeds +5V (LD2410C).
    # Bulk caps: radial electrolytics standing on the FRONT face in free spots (like v1's 470 uF / 100-220 uF), soldered from the back.
    "C1": ("Device:C_Polarized", "470uF radial D8 P3.5", "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm", {1: "+3V3", 2: "GND"}, False, "3V3 bulk (SCD40 / e-paper / Wi-Fi peaks), radial D8 (3.5 mm pitch), + on the square pad", ""),
    "C2": ("Device:C_Polarized", "220uF radial D6.3 P2.5", "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm", {1: "+5V", 2: "GND"}, False, "5 V bulk for the radar, radial D8 (3.5 mm pitch), + on the square pad", ""),
    "C3": ("Device:C", "100nF 50V ceramic radial", "Capacitor_THT:C_Disc_D3.8mm_W2.6mm_P2.50mm", {1: "+3V3", 2: "GND"}, False, "decoupling at the SCD40 (tongue)", ""),
    "C5": ("Device:C", "100nF 50V ceramic radial", "Capacitor_THT:C_Disc_D3.8mm_W2.6mm_P2.50mm", {1: "+3V3", 2: "GND"}, False, "decoupling at the BH1750", ""),
    "C6": ("Device:C", "100nF 50V ceramic radial", "Capacitor_THT:C_Disc_D3.8mm_W2.6mm_P2.50mm", {1: "+3V3", 2: "GND"}, False, "decoupling at the display header", ""),
    "R1": ("Device:R", "4k7 axial (vertical)", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P2.54mm_Vertical", {1: "+3V3", 2: "SDA"}, True,
           "I2C pull-up, DNP (breakouts have their own)", ""),
    "R2": ("Device:R", "4k7 axial (vertical)", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P2.54mm_Vertical", {1: "+3V3", 2: "SCL"}, True,
           "I2C pull-up, DNP (breakouts have their own)", ""),
    # Every free ESP32-C3 pin on one labelled header, for whatever comes later (buttons, a sensor...): GPIO2, GPIO8, GPIO9 + GND.
    # GPIO8 is pulled up through the on-board blue LED's resistor and GPIO9 has the module's BOOT resistor, so a plain button to GND works without extra parts.
    "J10": ("Connector_Generic:Conn_01x05", "Expansion: 3V3, GND, IO2, IO8, IO9", "Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical",
            {1: "+3V3", 2: "GND", 3: "IO2", 4: "IO8", 5: "IO9"}, False,
            "male header: 3V3 and GND first (so a module can be fed), then the three free GPIOs; labelled on the silkscreen", ""),
}
# schematic position of every part (mm, on a 2.54 mm grid)
POS = {"J1": (50.8, 60.96), "J2": (50.8, 106.68), "J3": (139.7, 40.64), "J4": (139.7, 76.2), "J5": (139.7, 111.76),
       "J6": (139.7, 152.4), "J9": (215.9, 76.2), "J7": (215.9, 40.64), "C1": (193.04, 93.98), "C2": (254.0, 93.98),
       "C3": (193.04, 124.46), "C5": (223.52, 124.46), "C6": (254.0, 124.46), "R1": (193.04, 152.4), "R2": (223.52, 152.4), "J10": (254.0, 40.64)}


# ------------------------------------------------------------------------------------------------- tiny s-expression tools
def tokenize(text):
    tok = re.compile(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()"]+')
    return tok.findall(text)


def parse(tokens, i=0):
    out = []
    while i < len(tokens):
        t = tokens[i]
        if t == "(":
            sub, i = parse(tokens, i + 1)
            out.append(sub)
        elif t == ")":
            return out, i + 1
        else:
            out.append(t)
            i += 1
    return out, i


def extract_block(text, start):
    """balanced (...) block starting at text[start] == '(' (quotes respected)"""
    depth, i, inq = 0, start, False
    while i < len(text):
        c = text[i]
        if inq:
            if c == "\\":
                i += 1
            elif c == '"':
                inq = False
        elif c == '"':
            inq = True
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return text[start:i + 1]
        i += 1
    raise ValueError("unbalanced")


_lib_cache = {}


def lib_symbol(lib_id):
    lib, name = lib_id.split(":")
    if lib not in _lib_cache:
        _lib_cache[lib] = open(os.path.join(KICAD_SYM, lib + ".kicad_sym")).read()
    text = _lib_cache[lib]
    m = re.search(r'\(symbol "%s"' % re.escape(name), text)
    block = extract_block(text, m.start())
    if "(extends" in block:
        raise ValueError("%s extends another symbol; not supported" % lib_id)
    return block.replace('(symbol "%s"' % name, '(symbol "%s"' % lib_id, 1)


def pins_of(block):
    """{number: (x, y, angle)} – pin connection points in symbol coordinates (y up)"""
    tree, _ = parse(tokenize(block))
    pins = {}

    def walk(node):
        if isinstance(node, list) and node:
            if node[0] == "pin":
                at = next(n for n in node if isinstance(n, list) and n[0] == "at")
                num = next(n for n in node if isinstance(n, list) and n[0] == "number")[1].strip('"')
                pins[num] = (float(at[1]), float(at[2]), float(at[3]))
            for n in node:
                walk(n)
    walk(tree)
    return pins


# ------------------------------------------------------------------------------------------------- writer
def U():
    return str(uuid.uuid4())


def eff(hide=False, justify=None):
    return "(effects (font (size 1.27 1.27))%s%s)" % (" (justify %s)" % justify if justify else "", " (hide yes)" if hide else "")


def main():
    os.makedirs(OUT, exist_ok=True)
    root = U()
    libs = {}
    body = []
    for ref, (lib_id, value, fp, pinnets, dnp, note, lcsc) in PARTS.items():
        if lib_id not in libs:
            libs[lib_id] = lib_symbol(lib_id)
        sx, sy = POS[ref]
        pins = pins_of(libs[lib_id])
        pinnets = {str(k): v for k, v in pinnets.items()}
        assert set(pinnets) == set(pins), (ref, sorted(pins))
        is_conn = lib_id.startswith("Connector")
        body.append(
            '(symbol (lib_id "%s") (at %.2f %.2f 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp %s) (uuid "%s")\n'
            '  (property "Reference" "%s" (at %.2f %.2f 0) %s)\n'
            '  (property "Value" "%s" (at %.2f %.2f 0) %s)\n'
            '  (property "Footprint" "%s" (at %.2f %.2f 0) %s)\n'
            '  (property "Datasheet" "~" (at %.2f %.2f 0) %s)\n'
            '  (property "Description" "%s" (at %.2f %.2f 0) %s)\n'
            '  (property "LCSC" "%s" (at %.2f %.2f 0) %s)\n'
            '%s'
            '  (instances (project "%s" (path "/%s" (reference "%s") (unit 1)))))'
            % (lib_id, sx, sy, "yes" if dnp else "no", U(),
               ref, sx + (0 if is_conn else 3.81), sy - (12.7 if is_conn else 1.27), eff(justify=None if is_conn else "left"),
               value, sx + (0 if is_conn else 3.81), sy + (13.97 if is_conn else 1.27), eff(justify=None if is_conn else "left"),
               fp, sx, sy, eff(hide=True), sx, sy, eff(hide=True), note.replace('"', "'"), sx, sy, eff(hide=True), lcsc, sx, sy, eff(hide=True),
               "".join('  (pin "%s" (uuid "%s"))\n' % (n, U()) for n in sorted(pins)),
               PROJ, root, ref))
        for num, (px, py, pa) in pins.items():
            ax, ay = round(sx + px, 2), round(sy - py, 2)              # symbol y-up -> schematic y-down
            net = pinnets[num]
            if net is None:
                body.append('(no_connect (at %.2f %.2f) (uuid "%s"))' % (ax, ay, U()))
                continue
            pa = int(pa) % 360
            if pa in (0, 180):        # horizontal pin (connectors): label at the pin end, text away from the body
                ang = 180 if pa == 0 else 0
                body.append('(label "%s" (at %.2f %.2f %d) %s (uuid "%s"))'
                            % (net, ax, ay, ang, eff(justify="right bottom" if ang == 180 else "left bottom"), U()))
            else:                     # vertical pin (C/R): 2.54 mm wire stub away from the body, horizontal label at its end
                ey = ay - 2.54 if pa == 270 else ay + 2.54          # lib 270 = pin points down -> it is the top pin
                body.append('(wire (pts (xy %.2f %.2f) (xy %.2f %.2f)) (stroke (width 0) (type solid)) (uuid "%s"))' % (ax, ay, ax, ey, U()))
                body.append('(label "%s" (at %.2f %.2f 0) %s (uuid "%s"))' % (net, ax, ey, eff(justify="left bottom"), U()))

    notes = ("Sniffy v2 carrier board - replaces the v1 dupont wiring and splitters.\\n"
             "ASSUMED pin orders (verify before ordering a PCB): ESP32-C3 SuperMini rows, SCD40 breakout, LD2410C header.\\n"
             "VERIFIED from photos: BH1750 GY-302 (ADDR SDA SCL GND VCC), WeAct 2.13 e-paper 2x4 header (pads 1-8 = BUSY RES D/C CS SCL SDA GND VCC), SHT40 silkscreen (SDA SCL GND VIN).\\n"
             "Power: the SuperMini's own USB-C; its 5V pin -> +5V (LD2410C); 3V3 (SuperMini LDO) -> everything else. R1/R2 not fitted.\\n"
             "No SMD parts: order the bare board, solder everything by hand. J3 (SCD40) and J9 (SHT40) sit on thermally isolated board tongues.")
    body.append('(text "%s" (exclude_from_sim no) (at 25.4 177.8 0) %s (uuid "%s"))' % (notes, eff(justify="left bottom"), U()))

    sch = ('(kicad_sch (version 20250114) (generator "sniffy_gen_schematic") (generator_version "1.0") (uuid "%s") (paper "A4")\n'
           ' (title_block (title "Sniffy v2 carrier board") (rev "0.1") (company "Sniffy (Apache-2.0)") (comment 1 "Generated by hardware/pcb/gen_schematic.py - edit the script, not this file"))\n'
           ' (lib_symbols\n%s\n )\n%s\n (sheet_instances (path "/" (page "1")))\n)\n'
           % (root, "\n".join(libs.values()), "\n".join(body)))
    open(os.path.join(OUT, PROJ + ".kicad_sch"), "w").write(sch)
    pro = {"meta": {"filename": PROJ + ".kicad_pro", "version": 3}, "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
           "sheets": [[root, "Root"]], "boards": [], "text_variables": {},
           "board": {"design_settings": {"rules": {"min_clearance": 0.2, "min_copper_edge_clearance": 0.3, "min_track_width": 0.2,
                                                   "min_via_diameter": 0.6, "min_through_hole_diameter": 0.3, "min_via_annular_width": 0.13,
                                                   "min_hole_to_hole": 0.25, "min_resolved_spokes": 1, "min_text_height": 0.8, "min_text_thickness": 0.12}}}}
    json.dump(pro, open(os.path.join(OUT, PROJ + ".kicad_pro"), "w"), indent=2)
    # intended connectivity for the checker
    intended = {ref: {str(k): v for k, v in p[3].items()} for ref, p in PARTS.items()}
    json.dump(intended, open(os.path.join(OUT, "pinmap.json"), "w"), indent=2, sort_keys=True)
    print("wrote", os.path.join(OUT, PROJ + ".kicad_sch"))


if __name__ == "__main__":
    main()
