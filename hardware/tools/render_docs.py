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


def _persp_coeffs(src, dst):
    """coefficients for PIL's PERSPECTIVE transform mapping output points dst -> input points src (4 each)"""
    A, b = [], []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); b.append(v)
    return np.linalg.solve(np.array(A, float), np.array(b, float)).tolist()


def render(objs, yaw, pitch, out, size=700, edge=0.35, overlays=()):
    """objs = [(triangles, (r,g,b)), ...]; camera looks along +Y after rotation (smaller y = nearer).
    overlays = [(object index, PIL image, [3D corners: top-left, top-right, bottom-right, bottom-left])]: the image is
    mapped onto that rectangle and shown only where that object is the visible surface."""
    R = rot(yaw, pitch)
    allv = np.concatenate([t for t, _ in objs]) @ R.T
    mn, mx = allv.reshape(-1, 3).min(0), allv.reshape(-1, 3).max(0)
    sc = (size - 40) / max(mx[0] - mn[0], mx[2] - mn[2])
    img = np.full((size, size, 3), 255, np.uint8)
    zb = np.full((size, size), -1e9)
    ids = np.full((size, size), -1, int)
    light = np.array([0.4, -0.7, 0.6])
    light /= np.linalg.norm(light)
    for oi, (tris, color) in enumerate(objs):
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
            ids[y0:y1 + 1, x0:x1 + 1][upd] = oi
    valid = zb > -1e8
    lo, hi = zb[valid].min(), zb[valid].max()
    depth = np.where(valid, (zb - lo) / (hi - lo + 1e-9), 0)
    gy, gx = np.gradient(np.where(valid, zb, lo))
    edges = (np.hypot(gx, gy) > edge) & valid
    img = np.where(valid[..., None], (img * (0.6 + 0.4 * depth)[..., None]).astype(np.uint8), 255)
    for oi, tex, corners in overlays:
        pc = np.array(corners, float) @ R.T
        dst = [((p[0] - mn[0]) * sc + 20, size - ((p[2] - mn[2]) * sc + 20)) for p in pc]
        w_, h_ = tex.size
        warped = tex.convert("RGB").transform((size, size), Image.PERSPECTIVE,
                                              _persp_coeffs([(0, 0), (w_, 0), (w_, h_), (0, h_)], dst), Image.BICUBIC)
        m = (ids == oi)
        img[m] = np.asarray(warped)[m]
    img[edges] = (40, 40, 50)
    Image.fromarray(img).save(out)
    print("wrote", out)


EPAPER = (222, 222, 212)                                   # e-paper "white"
META = json.load(open(os.path.join(HERE, "..", "freecad", "render_meta.json")))


def display_parts(lift=0.0):
    """panel quad behind the window (slightly larger than the window) + the screen content mapped on its active area"""
    a, w = META["display_active"], META["display_window"]
    y = a["y"] + 0.01
    def quad(x0, x1, z0, z1):
        p = [(x0, y, z0 + lift), (x1, y, z0 + lift), (x1, y, z1 + lift), (x0, y, z1 + lift)]
        return np.array([[p[0], p[1], p[2]], [p[0], p[2], p[3]]], float)
    panel = quad(w["x0"] - 1, w["x1"] + 1, w["z0"] - 1, w["z1"] + 1)
    tex = Image.open(os.path.join(OUT, "display-example.png"))
    tex = Image.eval(tex.convert("L"), lambda v: int(30 + v * (EPAPER[0] - 30) / 255))   # ink grey-black, paper off-white
    corners = [(a["x0"], y, a["z1"] + lift), (a["x1"], y, a["z1"] + lift), (a["x1"], y, a["z0"] + lift), (a["x0"], y, a["z0"] + lift)]
    return panel, tex, corners


def housing_images():
    """Housing STLs are in print orientation -> undo it to get the body frame."""
    D = META["D"]
    shell = load(os.path.join(STL, "sniffy_front_shell.stl"), [[1, 0, 0], [0, 0, 1], [0, -1, 0]])
    cover = load(os.path.join(STL, "sniffy_back_cover.stl"), [[1, 0, 0], [0, 0, -1], [0, 1, 0]], (0, D, 0))
    white, white2 = (235, 235, 238), (225, 225, 230)
    panel, tex, corners = display_parts()
    render([(shell, white)], 180, 0, os.path.join(OUT, "housing-inside.png"))
    render([(shell, white), (cover, white2), (panel, EPAPER)], -35, -22, os.path.join(OUT, "housing-front.png"),
           overlays=[(2, tex, corners)])
    render([(shell, white), (cover, white2)], 150, -25, os.path.join(OUT, "housing-back.png"))
    render([(shell, white), (panel, EPAPER)], 0, 0, os.path.join(OUT, "housing-front-flat.png"), size=1500, edge=0.12,
           overlays=[(1, tex, corners)])
    render([(shell, white), (cover, white2)], 0, 88, os.path.join(OUT, "housing-top.png"), size=1000, edge=0.3)
    render([(shell, white), (cover, white2)], 0, -88, os.path.join(OUT, "housing-bottom.png"), size=1000, edge=0.3)
    lift = META["body_lift"]
    up = (0, 0, lift)
    yoke = load(os.path.join(STL, "sniffy_stand_yoke.stl"), [[1, 0, 0], [0, 0, -1], [0, 1, 0]], (0, META["yoke_back_y"], 0))
    base = load(os.path.join(STL, "sniffy_stand_base.stl"), None, (0, 0, -META["base_shift"]))
    clip = load(os.path.join(STL, "sniffy_cable_clip.stl"), None, (0, 0, META["clip_z"]))
    panel_u, tex_u, corners_u = display_parts(lift)
    render([(shell + up, white), (cover + up, white2), (yoke, (150, 170, 200)), (base, (120, 130, 150)), (clip, (240, 160, 40)),
            (panel_u, EPAPER)], -35, -12, os.path.join(OUT, "housing-stand.png"), overlays=[(5, tex_u, corners_u)])
    wb = load(os.path.join(STL, "sniffy_wall_bracket.stl"), None, (0, 0, META["wall_bracket_shift"]))
    render([(shell, white), (cover, white2), (wb, (150, 170, 200))], 145, -20, os.path.join(OUT, "housing-wallmount.png"))
    render([(shell, white), (cover, white2), (wb, (150, 170, 200)), (panel, EPAPER)], -35, -15,
           os.path.join(OUT, "housing-wallmount-front.png"), overlays=[(3, tex, corners)])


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
