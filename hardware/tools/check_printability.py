#!/usr/bin/env python3
"""Support-free printability check for the exported STLs (as a slicer sees them: print orientation, dropped onto the bed).

    pip install numpy trimesh shapely
    python3 hardware/tools/check_printability.py            # all STLs in hardware/stl
    python3 hardware/tools/check_printability.py part.stl   # one file

Method: slice every layer (0.2 mm), and compare each layer with the one below. Material that is more than the allowed 45-degree
step (= one layer height) outside the layer below is "unsupported". Each unsupported region is classified by how it is anchored
to supported material of the same layer:
  - floating : not connected to anything      -> cannot print (error)
  - bridge   : anchored on two or more sides   -> fine up to MAX_BRIDGE mm span
  - overhang : anchored on one side only       -> fine up to MAX_CANTILEVER mm reach
Exit code 1 if anything fails.
"""
import glob
import os
import sys

import numpy as np
import trimesh
from shapely.geometry import MultiPolygon, Point, Polygon
from shapely.ops import unary_union

LAYER = 0.2           # mm
ALLOW = LAYER * 1.0   # 45 deg: a layer may stick out one layer height beyond the one below
MIN_AREA = 0.3        # mm2: ignore tinier slivers (tessellation noise)
MAX_BRIDGE = 15.0     # mm
MAX_CANTILEVER = 1.0  # mm of unsupported reach that still prints acceptably
HERE = os.path.dirname(os.path.abspath(__file__))


def layer_polys(mesh, zs):
    secs = mesh.section_multiplane(plane_origin=[0, 0, 0], plane_normal=[0, 0, 1], heights=list(zs))
    out = []
    for sec in secs:
        if sec is None:
            out.append(Polygon())
            continue
        polys = [p for p in sec.polygons_full if p.is_valid and p.area > 1e-6]
        out.append(unary_union(polys) if polys else Polygon())
    return out


def parts(geom):
    if geom.is_empty:
        return []
    return list(geom.geoms) if isinstance(geom, MultiPolygon) or hasattr(geom, "geoms") else [geom]


def classify(region, supported):
    """anchors = pieces of supported material touching the region; reach = max distance of the region to an anchor"""
    touch = region.buffer(0.05)
    anchors = [a for a in parts(supported.intersection(touch)) if a.area > 0.002]
    if not anchors:
        return "floating", float("inf")
    anchor_union = unary_union(anchors)
    # sample the region interior and edges to estimate the farthest point from any anchor
    minx, miny, maxx, maxy = region.bounds
    step = max(0.15, min(maxx - minx, maxy - miny) / 25.0)
    pts = [Point(x, y) for x in np.arange(minx, maxx + step, step) for y in np.arange(miny, maxy + step, step)]
    pts = [p for p in pts if region.contains(p)] or [region.representative_point()]
    reach = max(anchor_union.distance(p) for p in pts)
    if len(anchors) >= 2:
        return "bridge", 2 * reach
    return "overhang", reach


def check(path):
    mesh = trimesh.load_mesh(path)
    mesh.apply_translation([0, 0, -mesh.bounds[0][2]])          # drop onto the bed like a slicer
    top = mesh.bounds[1][2]
    zs = np.arange(LAYER / 2, top, LAYER)
    layers = layer_polys(mesh, zs)
    issues = []
    for i in range(1, len(layers)):
        cur, below = layers[i], layers[i - 1]
        if cur.is_empty:
            continue
        sup = cur.intersection(below.buffer(ALLOW))
        uns = cur.difference(below.buffer(ALLOW))
        for r in parts(uns):
            if r.area < MIN_AREA or r.buffer(-0.15).is_empty:     # thinner than ~0.3 mm: printable as part of the perimeter
                continue
            kind, size = classify(r, sup)
            bad = kind == "floating" or (kind == "bridge" and size > MAX_BRIDGE) or (kind == "overhang" and size > MAX_CANTILEVER)
            issues.append(dict(z=zs[i], kind=kind, size=size, area=r.area, bad=bad, centroid=r.centroid.coords[0]))
    return mesh, issues


def summarize(name, mesh, issues):
    # merge the same feature over consecutive layers (same kind, centroid within 3 mm, z within 0.6 mm)
    groups = []
    for it in issues:
        for g in groups:
            if g["kind"] == it["kind"] and abs(g["z1"] - it["z"]) <= 0.61 and np.hypot(g["c"][0] - it["centroid"][0], g["c"][1] - it["centroid"][1]) < 3:
                g["z1"] = it["z"]
                g["size"] = max(g["size"], it["size"])
                g["area"] += it["area"]
                g["bad"] = g["bad"] or it["bad"]
                break
        else:
            groups.append(dict(kind=it["kind"], z0=it["z"], z1=it["z"], c=it["centroid"], size=it["size"], area=it["area"], bad=it["bad"]))
    ext = mesh.extents
    bad = [g for g in groups if g["bad"]]
    print("== %s  (%.1f x %.1f x %.1f mm, watertight=%s)  unsupported features: %d, FAILING: %d"
          % (name, ext[0], ext[1], ext[2], mesh.is_watertight, len(groups), len(bad)))
    for g in sorted(groups, key=lambda g: (not g["bad"], -g["area"]))[:14]:
        print("   %-4s %-8s z %5.1f-%5.1f at (%6.1f,%6.1f)  %s %5.1f mm  area %6.1f mm2"
              % ("FAIL" if g["bad"] else "ok", g["kind"], g["z0"], g["z1"], g["c"][0], g["c"][1],
                 "span" if g["kind"] == "bridge" else "reach", g["size"], g["area"]))
    return len(bad)


if __name__ == "__main__":
    files = sys.argv[1:] or sorted(glob.glob(os.path.join(HERE, "..", "stl", "*.stl")))
    fails = 0
    for f in files:
        m, iss = check(f)
        fails += summarize(os.path.basename(f), m, iss)
    print("\nRESULT: %s" % ("all parts print without supports" if fails == 0 else "%d failing feature(s)" % fails))
    sys.exit(1 if fails else 0)
