#!/usr/bin/env python3
"""Render the v2 housing images in docs/images (tiny software z-buffer, same renderer as render_docs.py).

    python3 hardware/tools/render_docs_v2.py [/tmp/prev2]       # needs numpy numpy-stl pillow

Housing images come from hardware/stl/sniffy2_*.stl and the stand STLs of v0.2. The optional preview dir (carrier + module mock-ups) is made with
    SNIFFY_PREVIEW_DIR=/tmp/prev2 freecadcmd hardware/freecad/build_housing_v2.py
"""
import json
import os
import sys

import numpy as np
from PIL import Image

import render_docs as R

HERE = os.path.dirname(os.path.abspath(__file__))
META = json.load(open(os.path.join(HERE, "..", "freecad", "render_meta_v2.json")))
OUT, STL = R.OUT, R.STL


def panel_quad(lift=0.0):
    a = META["display_active"]
    y = a["y"] + 0.01
    p = [(a["x0"], y, a["z0"] + lift), (a["x1"], y, a["z0"] + lift), (a["x1"], y, a["z1"] + lift), (a["x0"], y, a["z1"] + lift)]
    quad = np.array([[p[0], p[1], p[2]], [p[0], p[2], p[3]]], float)
    tex = Image.open(os.path.join(OUT, "display-example.png"))
    tex = Image.eval(tex.convert("L"), lambda v: int(30 + v * (R.EPAPER[0] - 30) / 255))
    corners = [(a["x0"], y, a["z1"] + lift), (a["x1"], y, a["z1"] + lift), (a["x1"], y, a["z0"] + lift), (a["x0"], y, a["z0"] + lift)]
    return quad, tex, corners


def main(pv):
    D = META["D"]
    shell = R.load(os.path.join(STL, "sniffy2_front_shell.stl"), [[1, 0, 0], [0, 0, 1], [0, -1, 0]])
    cover = R.load(os.path.join(STL, "sniffy2_back_cover.stl"), [[1, 0, 0], [0, 0, -1], [0, 1, 0]], (0, D, 0))
    white, white2 = (235, 235, 238), (225, 225, 230)
    panel, tex, corners = panel_quad()
    R.render([(shell, white)], 180, 0, os.path.join(OUT, "housing2-inside.png"))
    R.render([(shell, white), (cover, white2), (panel, R.EPAPER)], -35, -22, os.path.join(OUT, "housing2-front.png"), overlays=[(2, tex, corners)])
    R.render([(shell, white), (cover, white2)], 150, -25, os.path.join(OUT, "housing2-back.png"))
    # the v0.2 stand is reused unchanged
    lift = META["body_lift"]
    up = (0, 0, lift)
    yoke = R.load(os.path.join(STL, "sniffy_stand_yoke.stl"), [[1, 0, 0], [0, 0, -1], [0, 1, 0]], (0, META["yoke_back_y"], 0))
    base = R.load(os.path.join(STL, "sniffy_stand_base.stl"), None, (0, 0, -META["base_shift"]))
    panel_u, tex_u, corners_u = panel_quad(lift)
    R.render([(shell + up, white), (cover + up, white2), (yoke, (150, 170, 200)), (base, (120, 130, 150)), (panel_u, R.EPAPER)], -35, -12,
             os.path.join(OUT, "housing2-stand.png"), overlays=[(4, tex_u, corners_u)])
    if pv:
        colors = json.load(open(os.path.join(pv, "colors.json")))
        objs = [(R.load(os.path.join(pv, n + ".stl")), tuple(c)) for n, c in colors.items()]
        sh = [o for o, n in zip(objs, colors) if n == "shell"]
        rest = [o for o, n in zip(objs, colors) if n != "shell"]
        R.render(sh + rest, 180, 0, os.path.join(OUT, "housing2-components-inside.png"), size=900, edge=0.6)
        R.render(sh + rest, 160, -35, os.path.join(OUT, "housing2-components-iso.png"), size=900, edge=0.6)
        R.render(rest, 180, 0, os.path.join(OUT, "housing2-carrier-back.png"), size=900, edge=0.6)


if __name__ == "__main__":
    sys.path.insert(0, HERE)
    main(sys.argv[1] if len(sys.argv) > 1 else None)
