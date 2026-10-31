#!/usr/bin/env python3
"""Render the images in docs/images from the generated STL files (tiny software z-buffer, no GPU/FreeCAD needed).

    pip install numpy numpy-stl pillow
    python3 hardware/tools/render_docs.py                  # housing images from hardware/stl
    python3 hardware/tools/render_docs.py /tmp/prev        # + component images (preview dir from build_housing.py)

Component preview dir:  SNIFFY_PREVIEW_DIR=/tmp/prev freecadcmd hardware/freecad/build_housing.py
"""
import json
import os
import sys

import numpy as np
from PIL import Image
from stl import mesh

HERE = os.path.dirname(os.path.abspath(__file__))
STL = os.path.join(HERE, "..", "stl")
OUT = os.path.join(HERE, "..", "..", "docs", "images")


def load(path, lin=None, shift=(0, 0, 0)):
    v = mesh.Mesh.from_file(path).vectors.astype(float)
    if lin is not None:
        v = v @ np.array(lin, float).T
    return v + np.array(shift, float)


def rot(yaw, pitch):
    cy, sy = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
    cp, sp = np.cos(np.radians(pitch)), np.sin(np.radians(pitch))
    return np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]]) @ np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]])


def render(objs, yaw, pitch, out, size=700, edge=0.35):
    """objs = [(triangles, (r,g,b)), ...]; camera looks along +Y after rotation (smaller y = nearer)."""
    R = rot(yaw, pitch)
    allv = np.concatenate([t for t, _ in objs]) @ R.T
    mn, mx = allv.reshape(-1, 3).min(0), allv.reshape(-1, 3).max(0)
    sc = (size - 40) / max(mx[0] - mn[0], mx[2] - mn[2])
    img = np.full((size, size, 3), 255, np.uint8)
    zb = np.full((size, size), -1e9)
    light = np.array([0.4, -0.7, 0.6])
    light /= np.linalg.norm(light)
    for tris, color in objs:
        v = tris @ R.T
        n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
        n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12
        col = np.array(color, float)
        for t, nn in zip(v, n):
            shade = 0.35 + 0.65 * abs(nn @ light)
            px = (t[:, 0] - mn[0]) * sc + 20
            py = size - ((t[:, 2] - mn[2]) * sc + 20)
            dz = -t[:, 1]
            x0, x1 = int(max(px.min(), 0)), int(min(px.max() + 1, size - 1))
            y0, y1 = int(max(py.min(), 0)), int(min(py.max() + 1, size - 1))
            if x1 <= x0 or y1 <= y0:
                continue
            xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
            d = (py[1] - py[2]) * (px[0] - px[2]) + (px[2] - px[1]) * (py[0] - py[2])
            if abs(d) < 1e-9:
                continue
            a = ((py[1] - py[2]) * (xs - px[2]) + (px[2] - px[1]) * (ys - py[2])) / d
            b = ((py[2] - py[0]) * (xs - px[2]) + (px[0] - px[2]) * (ys - py[2])) / d
            c = 1 - a - b
            m = (a >= -1e-6) & (b >= -1e-6) & (c >= -1e-6)
            z = a * dz[0] + b * dz[1] + c * dz[2]
            sub = zb[y0:y1 + 1, x0:x1 + 1]
            upd = m & (z > sub)
            sub[upd] = z[upd]
            img[y0:y1 + 1, x0:x1 + 1][upd] = (col * shade).astype(np.uint8)
    valid = zb > -1e8
    lo, hi = zb[valid].min(), zb[valid].max()
    depth = np.where(valid, (zb - lo) / (hi - lo + 1e-9), 0)
    gy, gx = np.gradient(np.where(valid, zb, lo))
    edges = (np.hypot(gx, gy) > edge) & valid
    img = np.where(valid[..., None], (img * (0.6 + 0.4 * depth)[..., None]).astype(np.uint8), 255)
    img[edges] = (40, 40, 50)
    Image.fromarray(img).save(out)
    print("wrote", out)


def housing_images():
    """Housing only. STLs are in print orientation -> undo it to get the body frame."""
    D = 30.0
    shell = load(os.path.join(STL, "sniffy_front_shell.stl"), [[1, 0, 0], [0, 0, 1], [0, -1, 0]])
    cover = load(os.path.join(STL, "sniffy_back_cover.stl"), [[1, 0, 0], [0, 0, -1], [0, 1, 0]], (0, D, 0))
    white, white2 = (235, 235, 238), (225, 225, 230)
    render([(shell, white)], 180, 0, os.path.join(OUT, "housing-inside.png"))
    render([(shell, white), (cover, white2)], -35, -22, os.path.join(OUT, "housing-front.png"))
    render([(shell, white), (cover, white2)], 150, -25, os.path.join(OUT, "housing-back.png"))
    render([(shell, white)], 0, 0, os.path.join(OUT, "housing-front-flat.png"), size=1500, edge=0.12)
    # top and bottom faces (vent slots run front-to-back); pitch +88 looks down onto the top, -88 up at the bottom
    render([(shell, white), (cover, white2)], 0, 88, os.path.join(OUT, "housing-top.png"), size=1000, edge=0.3)
    render([(shell, white), (cover, white2)], 0, -88, os.path.join(OUT, "housing-bottom.png"), size=1000, edge=0.3)   # straight-on front view (engraved name)
    up = (0, 0, 5)
    # yoke STL lies on its back edge (print orientation): undo the -90 deg rotation about X and the shift (pivot_y + arm_w/2 = 18)
    yoke = load(os.path.join(STL, "sniffy_stand_yoke.stl"), [[1, 0, 0], [0, 0, -1], [0, 1, 0]], (0, 18.0, 0))
    base = load(os.path.join(STL, "sniffy_stand_base.stl"), None, (0, 0, -11))       # base bottom at z = -11 (stud up)
    clip = load(os.path.join(STL, "sniffy_cable_clip.stl"), None, (0, 0, 14.0))         # cable clip on the +X yoke arm (clip_z)
    render([(shell + up, white), (cover + up, white2), (yoke, (150, 170, 200)), (base, (120, 130, 150)), (clip, (240, 160, 40))],
           -35, -12, os.path.join(OUT, "housing-stand.png"))
    # wall mount: bracket STL lies on its bottom face (shifted down by pivot_z - arm_w/2 = 31); body frame, no stand
    wb = load(os.path.join(STL, "sniffy_wall_bracket.stl"), None, (0, 0, 31.0))
    render([(shell, white), (cover, white2), (wb, (150, 170, 200))], 145, -20, os.path.join(OUT, "housing-wallmount.png"))


def component_images(pv):
    colors = json.load(open(os.path.join(pv, "colors.json")))
    objs = [(load(os.path.join(pv, n + ".stl")), tuple(c)) for n, c in colors.items()]
    shell = [o for o, n in zip(objs, colors) if n == "shell"]
    rest = [o for o, n in zip(objs, colors) if n != "shell"]
    render(shell + rest, 180, 0, os.path.join(OUT, "housing-components-inside.png"), size=900, edge=0.6)
    render(shell + rest, 160, -35, os.path.join(OUT, "housing-components-iso.png"), size=900, edge=0.6)


if __name__ == "__main__":
    housing_images() if len(sys.argv) < 2 or sys.argv[1] != "--components-only" else None
    pv = [a for a in sys.argv[1:] if not a.startswith("--")]
    if pv:
        component_images(pv[0])
