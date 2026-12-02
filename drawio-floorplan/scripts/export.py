#!/usr/bin/env python3
"""Export a floor plan as SVG, PNG or PDF through draw.io, or as DXF or GLB.

SVG, PNG and PDF come from the draw.io desktop CLI. DXF (for CAD) and GLB (a 3D
model, for example for a Home Assistant floor plan card) are written here from
the plan that plan.py reads back, so a sheet edited by hand in draw.io exports
as it is now.

Usage:
    python3 export.py svg|png|pdf PLAN.drawio OUT
    python3 export.py dxf PLAN OUT.dxf
    python3 export.py glb PLAN OUT.glb [--height 240] [--sill 90] [--head 210]

Set DRAWIO_BIN to the draw.io binary when it is not on the PATH.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import struct
import subprocess
import sys

import plan as pl

MAC_APP = "/Applications/draw.io.app/Contents/MacOS/draw.io"

FLAGS = {
    "svg": ["-e", "--embed-svg-fonts", "false", "--size", "page"],
    "png": ["-s", "2", "--size", "page"],
    "pdf": ["--size", "page"],
}
"""draw.io CLI flags for each format. -e embeds the model so the SVG stays editable."""


def drawio_binary() -> str:
    """Find the draw.io desktop binary.

    On macOS call the binary inside the app bundle: a copy or a link outside
    the bundle fails with "Unable to find helper app".

    Example:
        >>> drawio_binary  # doctest: +ELLIPSIS
        <function drawio_binary at ...>
    """
    for path in (os.environ.get("DRAWIO_BIN"), shutil.which("drawio"), MAC_APP):
        if path and os.path.exists(path):
            return path
    raise FileNotFoundError("draw.io desktop not found: install it, or set DRAWIO_BIN")


def render_command(src: str, out: str, fmt: str, binary: str = "") -> list[str]:
    """Build the draw.io CLI command that exports a sheet.

    Example:
        >>> render_command("p.drawio", "p.png", "png", "drawio")[:4]
        ['drawio', '-x', '-f', 'png']
    """
    return [binary or drawio_binary(), "-x", "-f", fmt, *FLAGS[fmt], "-o", out, src]


def render(src: str, out: str, fmt: str) -> str:
    """Export a .drawio sheet as SVG, PNG or PDF with draw.io desktop, and return the path.

    Example:
        >>> render  # doctest: +ELLIPSIS
        <function render at ...>
    """
    subprocess.run(render_command(src, out, fmt), check=True, capture_output=True)
    return out


# ---------------------------------------------------------------- DXF


def _pairs(*codes: tuple[int, object]) -> list[str]:
    """Write DXF group codes and values, one per line.

    Example:
        >>> _pairs((0, "LINE"))
        ['0', 'LINE']
    """
    out = []
    for code, value in codes:
        out += [str(code), f"{value:.3f}" if isinstance(value, float) else str(value)]
    return out


def _line(layer: str, x1: float, y1: float, x2: float, y2: float) -> list[str]:
    """Write a DXF LINE. Coordinates are in cm with y down; DXF gets mm with y up.

    Example:
        >>> _line("WALLS", 0, 0, 10, 0)[-2:]
        ['21', '0.000']
    """
    return _pairs((0, "LINE"), (8, layer), (10, x1 * 10.0), (20, -y1 * 10.0), (11, x2 * 10.0), (21, -y2 * 10.0))


def _box(layer: str, r: pl.Rect) -> list[str]:
    """Write the four sides of a box as DXF lines.

    Example:
        >>> len(_box("WALLS", (0, 0, 10, 10)))
        48
    """
    x, y, w, h = r
    corners = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
    out = []
    for (ax, ay), (bx, by) in zip(corners, corners[1:] + corners[:1]):
        out += _line(layer, ax, ay, bx, by)
    return out


def _text(layer: str, x: float, y: float, height: float, text: str) -> list[str]:
    """Write a DXF TEXT in plain ASCII, at a point given in cm.

    Example:
        >>> _text("ROOMS", 0, 0, 10, "Bed")[-1]
        'Bed'
    """
    ascii_text = text.replace("²", "2").replace("×", "x").encode("ascii", "replace").decode()
    return _pairs((0, "TEXT"), (8, layer), (10, x * 10.0), (20, -y * 10.0), (40, height * 10.0), (1, ascii_text))


def _door_dxf(d: pl.Item) -> list[str]:
    """Draw a door as its open leaf and its swing arc.

    Example:
        >>> d = pl.Item("door", "D", 0, 0, 80, 80, band=(0, -10, 80, 10), side="north", hinge="west")
        >>> _door_dxf(d).count("ARC")
        1
    """
    x, y, s, _ = d.rect
    corner = {
        ("north", "west"): (x, y),
        ("north", "east"): (x + s, y),
        ("south", "west"): (x, y + s),
        ("south", "east"): (x + s, y + s),
        ("west", "north"): (x, y),
        ("east", "north"): (x + s, y),
        ("west", "south"): (x, y + s),
        ("east", "south"): (x + s, y + s),
    }
    hx, hy = corner[(d.side, d.hinge)]
    away = {"north": (0, 1), "south": (0, -1), "west": (1, 0), "east": (-1, 0)}[d.side]
    leaf = (hx + away[0] * s, hy + away[1] * s)
    shut = next(c for k, c in corner.items() if k[0] == d.side and c != (hx, hy))
    angles = [math.degrees(math.atan2(-(py - hy), px - hx)) % 360 for px, py in (leaf, shut)]
    start, end = angles if (angles[1] - angles[0]) % 360 <= 180 else angles[::-1]
    return _line("DOORS", hx, hy, *leaf) + _pairs(
        (0, "ARC"), (8, "DOORS"), (10, hx * 10.0), (20, -hy * 10.0), (40, s * 10.0), (50, start), (51, end)
    )


LAYERS = {"WALLS": 7, "DOORS": 1, "WINDOWS": 5, "FURNITURE": 8, "ROOMS": 3}


def to_dxf(plan: list[pl.Item], path: str) -> str:
    """Write the plan as an AutoCAD R12 DXF in millimetres, and return the path.

    Layers: WALLS, DOORS, WINDOWS, FURNITURE and ROOMS. Each room gets its name
    and area as text. R12 is the oldest common version, so CAD programs and
    Blender's DXF importer read it.

    Example:
        >>> to_dxf  # doctest: +ELLIPSIS
        <function to_dxf at ...>
    """
    body = []
    for i in plan:
        if i.kind == "wall":
            body += _box("WALLS", i.rect)
        elif i.kind == "door":
            body += _door_dxf(i)
        elif i.kind == "window":
            x, y, w, h = i.band
            body += _box("WINDOWS", i.band)
            body += (
                _line("WINDOWS", x, y + h / 2, x + w, y + h / 2)
                if w >= h
                else _line("WINDOWS", x + w / 2, y, x + w / 2, y + h)
            )
        elif i.kind == "slider":
            body += _box("DOORS", i.band)
        elif i.kind == "furniture":
            body += _box("FURNITURE", i.rect)
            body += _text("FURNITURE", i.x + 3, i.y + i.h / 2, 6, i.name)
        elif i.kind == "room":
            body += _text("ROOMS", i.x + 10, i.y + 25, 12, i.name)
            body += _text("ROOMS", i.x + 10, i.y + 45, 9, f"{i.w:g} x {i.h:g} cm  {pl.area(i):.2f} m2")
    table = _pairs((0, "TABLE"), (2, "LAYER"), (70, len(LAYERS)))
    for name, colour in LAYERS.items():
        table += _pairs((0, "LAYER"), (2, name), (70, 0), (62, colour), (6, "CONTINUOUS"))
    lines = (
        _pairs((0, "SECTION"), (2, "HEADER"), (9, "$ACADVER"), (1, "AC1009"), (9, "$INSUNITS"), (70, 4), (0, "ENDSEC"))
        + _pairs((0, "SECTION"), (2, "TABLES"))
        + table
        + _pairs((0, "ENDTAB"), (0, "ENDSEC"), (0, "SECTION"), (2, "ENTITIES"))
        + body
        + _pairs((0, "ENDSEC"), (0, "EOF"))
    )
    with open(path, "w", encoding="ascii") as fh:
        fh.write("\n".join(lines) + "\n")
    return path


# ---------------------------------------------------------------- GLB

HEIGHTS = {
    "Bed": 55,
    "Wardrobe": 210,
    "Sofa": 85,
    "Armchair": 85,
    "Dining table": 75,
    "Coffee table": 45,
    "Desk": 75,
    "Office chair": 95,
    "Laptop": 2,
    "TV": 70,
    "Plant": 100,
    "Fireplace": 110,
    "Dresser": 85,
    "Bookcase": 180,
    "Toilet": 80,
    "Basin": 85,
    "Bathtub": 58,
    "Shower": 5,
    "Refrigerator": 180,
    "Cooktop": 90,
    "Kitchen sink": 90,
    "Washing machine": 85,
    "Dryer": 85,
}
"""Typical heights in cm by catalogue prefix. Anything else is 75 cm."""

MATERIALS = {
    "wall": ([0.92, 0.92, 0.90, 1.0], "OPAQUE"),
    "floor": ([0.76, 0.66, 0.52, 1.0], "OPAQUE"),
    "furniture": ([0.55, 0.60, 0.68, 1.0], "OPAQUE"),
    "glass": ([0.70, 0.85, 0.95, 0.35], "BLEND"),
}

Box = tuple[float, float, float, float, float, float]  # x0, x1, z0, z1 in cm on plan; y0, y1 height in cm


def _height(i: pl.Item) -> float:
    """Return the height of a piece in cm from its catalogue entry.

    Example:
        >>> _height(pl.Item("furniture", "B", 0, 0, 1, 1, type="Bed double"))
        55
    """
    return next((h for k, h in HEIGHTS.items() if i.type.startswith(k)), 75)


def _solids(plan: list[pl.Item], height: float, sill: float, head: float) -> dict[str, list[Box]]:
    """Turn plan items into boxes, grouped by material.

    Walls run full height. A door or a slider leaves the wall open up to `head`.
    A window leaves it open from `sill` to `head`, with a glass pane. A piece
    that sits fully on another piece stands on top of it.

    Example:
        >>> _solids([pl.Item("wall", "w", 0, 0, 100, 10)], 240, 90, 210)["wall"]
        [(0, 100, 0, 10, 0, 240)]
    """
    out: dict[str, list[Box]] = {m: [] for m in MATERIALS}
    pieces = pl._of(plan, "furniture")
    for i in plan:
        if i.kind == "wall":
            out["wall"].append((i.x, i.x + i.w, i.y, i.y + i.h, 0, height))
        elif i.kind == "room":
            out["floor"].append((i.x, i.x + i.w, i.y, i.y + i.h, -2, 0))
        elif i.kind in ("door", "slider", "window"):
            x, y, w, h = i.band
            top = min(head, height)
            out["wall"].append((x, x + w, y, y + h, top, height))
            if i.kind == "door":
                out["wall"] += _jambs(i, height)
            if i.kind == "window":
                out["wall"].append((x, x + w, y, y + h, 0, sill))
            if i.kind in ("window", "slider"):
                bottom = sill if i.kind == "window" else 0
                if w >= h:
                    out["glass"].append((x, x + w, y + h / 2 - 0.5, y + h / 2 + 0.5, bottom, top))
                else:
                    out["glass"].append((x + w / 2 - 0.5, x + w / 2 + 0.5, y, y + h, bottom, top))
        elif i.kind == "furniture":
            base = max((_height(o) for o in pieces if o is not i and pl.inside(i.rect, o.rect)), default=0)
            out["furniture"].append((i.x, i.x + i.w, i.y, i.y + i.h, base, base + _height(i)))
    return out


def _jambs(d: pl.Item, height: float) -> list[Box]:
    """Return the two door jambs, which fill the band outside the leaf, at full height.

    Example:
        >>> _jambs(pl.Item("door", "D", 4, 0, 82, 82, band=(0, -10, 90, 10), side="north"), 240)
        [(0, 4, -10, 0, 0, 240), (86, 90, -10, 0, 0, 240)]
    """
    x, y, w, h = d.band
    if w >= h:
        parts = [(x, d.x), (d.x + d.w, x + w)]
        return [(a, b, y, y + h, 0, height) for a, b in parts if b - a > pl.TOL]
    parts = [(y, d.y), (d.y + d.h, y + h)]
    return [(x, x + w, a, b, 0, height) for a, b in parts if b - a > pl.TOL]


def _mesh(boxes: list[Box]) -> tuple[list[float], list[float], list[int]]:
    """Return positions, normals and indices in metres for a set of boxes, y up.

    The plan's y becomes the model's z, so north stays away from the viewer.

    Example:
        >>> len(_mesh([(0, 100, 0, 100, 0, 100)])[0])
        72
    """
    pos: list[float] = []
    nor: list[float] = []
    idx: list[int] = []
    for x0, x1, z0, z1, y0, y1 in boxes:
        a = [v / 100 for v in (x0, y0, z0)]
        b = [v / 100 for v in (x1, y1, z1)]
        faces = [
            ((1, 0, 0), [(b[0], a[1], a[2]), (b[0], b[1], a[2]), (b[0], b[1], b[2]), (b[0], a[1], b[2])]),
            ((-1, 0, 0), [(a[0], a[1], a[2]), (a[0], a[1], b[2]), (a[0], b[1], b[2]), (a[0], b[1], a[2])]),
            ((0, 1, 0), [(a[0], b[1], a[2]), (a[0], b[1], b[2]), (b[0], b[1], b[2]), (b[0], b[1], a[2])]),
            ((0, -1, 0), [(a[0], a[1], a[2]), (b[0], a[1], a[2]), (b[0], a[1], b[2]), (a[0], a[1], b[2])]),
            ((0, 0, 1), [(a[0], a[1], b[2]), (b[0], a[1], b[2]), (b[0], b[1], b[2]), (a[0], b[1], b[2])]),
            ((0, 0, -1), [(a[0], a[1], a[2]), (a[0], b[1], a[2]), (b[0], b[1], a[2]), (b[0], a[1], a[2])]),
        ]
        for normal, quad in faces:
            base = len(pos) // 3
            for corner in quad:
                pos += corner
                nor += normal
            idx += [base, base + 1, base + 2, base, base + 2, base + 3]
    return pos, nor, idx


def to_glb(plan: list[pl.Item], path: str, height: float = 240.0, sill: float = 90.0, head: float = 210.0) -> str:
    """Write the plan as a binary glTF (GLB) model in metres, and return the path.

    `height` is the ceiling height in cm. Use the surveyed ceiling height: 240 cm
    is only the NSW minimum for a habitable room. `sill` and `head` are the
    window sill and the door and window head heights in cm.

    Example:
        >>> to_glb  # doctest: +ELLIPSIS
        <function to_glb at ...>
    """
    blob = bytearray()
    gltf: dict = {
        "asset": {"version": "2.0", "generator": "drawio-floorplan"},
        "scene": 0,
        "scenes": [{"nodes": []}],
        "nodes": [],
        "meshes": [],
        "materials": [],
        "accessors": [],
        "bufferViews": [],
    }

    def view(data: bytes, target: int) -> int:
        while len(blob) % 4:
            blob.append(0)
        gltf["bufferViews"].append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(data), "target": target})
        blob.extend(data)
        return len(gltf["bufferViews"]) - 1

    for material, boxes in _solids(plan, height, sill, head).items():
        if not boxes:
            continue
        pos, nor, idx = _mesh(boxes)
        colour, mode = MATERIALS[material]
        gltf["materials"].append(
            {
                "name": material,
                "pbrMetallicRoughness": {"baseColorFactor": colour, "metallicFactor": 0.0, "roughnessFactor": 0.9},
                "alphaMode": mode,
                "doubleSided": material == "glass",
            }
        )
        xyz = [pos[k::3] for k in range(3)]
        accessors = gltf["accessors"]
        accessors.append(
            {
                "bufferView": view(struct.pack(f"<{len(pos)}f", *pos), 34962),
                "componentType": 5126,
                "count": len(pos) // 3,
                "type": "VEC3",
                "min": [min(c) for c in xyz],
                "max": [max(c) for c in xyz],
            }
        )
        accessors.append(
            {
                "bufferView": view(struct.pack(f"<{len(nor)}f", *nor), 34962),
                "componentType": 5126,
                "count": len(nor) // 3,
                "type": "VEC3",
            }
        )
        accessors.append(
            {
                "bufferView": view(struct.pack(f"<{len(idx)}I", *idx), 34963),
                "componentType": 5125,
                "count": len(idx),
                "type": "SCALAR",
            }
        )
        n = len(accessors)
        primitive = {"attributes": {"POSITION": n - 3, "NORMAL": n - 2}, "indices": n - 1}
        gltf["meshes"].append({"name": material, "primitives": [{**primitive, "material": len(gltf["materials"]) - 1}]})
        gltf["nodes"].append({"name": material, "mesh": len(gltf["meshes"]) - 1})
        gltf["scenes"][0]["nodes"].append(len(gltf["nodes"]) - 1)
    while len(blob) % 4:
        blob.append(0)
    gltf["buffers"] = [{"byteLength": len(blob)}]
    text = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    text += b" " * (-len(text) % 4)
    total = 12 + 8 + len(text) + 8 + len(blob)
    with open(path, "wb") as fh:
        fh.write(struct.pack("<4sII", b"glTF", 2, total))
        fh.write(struct.pack("<I4s", len(text), b"JSON") + text)
        fh.write(struct.pack("<I4s", len(blob), b"BIN\0") + bytes(blob))
    return path


def main(argv: list[str] | None = None) -> int:
    """Run the command line.

    Example:
        >>> main  # doctest: +ELLIPSIS
        <function main at ...>
    """
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("format", choices=["svg", "png", "pdf", "dxf", "glb"])
    ap.add_argument("plan")
    ap.add_argument("out")
    ap.add_argument("--scale", type=int, default=25)
    ap.add_argument("--wall", type=float, default=10.0)
    ap.add_argument("--height", type=float, default=240.0, help="ceiling height in cm")
    ap.add_argument("--sill", type=float, default=90.0, help="window sill height in cm")
    ap.add_argument("--head", type=float, default=210.0, help="door and window head height in cm")
    args = ap.parse_args(argv)
    try:
        if args.format in FLAGS:
            render(args.plan, args.out, args.format)
        elif args.format == "dxf":
            to_dxf(pl.read(args.plan, args.scale, args.wall), args.out)
        else:
            to_glb(pl.read(args.plan, args.scale, args.wall), args.out, args.height, args.sill, args.head)
    except (OSError, ValueError, subprocess.CalledProcessError) as err:
        print(f"export.py: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
