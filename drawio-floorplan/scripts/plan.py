#!/usr/bin/env python3
"""Read a floor plan back from a draw.io sheet, and check it.

The checks read the drawing, not the generator's intent: a .drawio file, an
editable SVG with the model embedded, or a Sheet still in memory. Every finding
is a dict with a `code`, the `element` it is about, the `elements` it involves,
a `message` and a `fix`. Codes that start with `E_` are errors, `W_` warnings
and `I_` information.

Usage:
    python3 plan.py lint PLAN [--brief BRIEF.json] [--min-pass 60] [--strict]
    python3 plan.py impact OLD NEW [--lock NAME,NAME]
    python3 plan.py schedule PLAN

The exit status is 0 when the plan is clean, 2 when there is an error (or any
finding with --strict), and 1 when a file cannot be read.
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import re
import sys
import urllib.parse
import xml.etree.ElementTree as ET
import zlib
from collections import deque
from dataclasses import dataclass, replace

import floorplan as fp

TOL = 0.5  # cm; cells are written to 0.01 page units, so coordinates round
FACING = 20.0  # cm; two edges face each other when they overlap by this much
SMALL = 2000.0  # cm²; a piece smaller than this can sit close to anything
FLUSH = 5.0  # cm; a gap smaller than this counts as touching
MIN_PASS = 60.0  # cm; the narrowest gap that a person walks through
WINDOWED = ("bedroom", "living")  # room uses that need daylight

SIDES = ["north", "east", "south", "west"]
Rect = tuple[float, float, float, float]


@dataclass(frozen=True)
class Item:
    """One element of a plan, in centimetres.

    Attributes:
        kind: "wall", "room", "door", "window", "slider" or "furniture".
        name: the element's name, or its catalogue entry when it has none.
        x: left edge. For a door, the left edge of its swing square.
        y: top edge.
        w: width along x.
        h: depth along y.
        named: True when the cell has a stable name that a lock can use.
        band: the part of the wall that an opening fills, as (x, y, w, h).
        side: the side of a door's swing square that its band is on.
        hinge: the end of a door's band that the leaf hangs from.
        use: what a room is for, for example "bedroom".
        type: the catalogue entry of a piece of furniture.
    """

    kind: str
    name: str
    x: float
    y: float
    w: float
    h: float
    named: bool = False
    band: Rect | None = None
    side: str = ""
    hinge: str = ""
    use: str = ""
    type: str = ""

    @property
    def rect(self) -> Rect:
        """Return the bounding box as (x, y, w, h).

        Example:
            >>> Item("wall", "w", 0, 0, 10, 20).rect
            (0, 0, 10, 20)
        """
        return (self.x, self.y, self.w, self.h)


# ---------------------------------------------------------------- geometry


def turn(side: str, degrees: int) -> str:
    """Turn a compass side clockwise by a multiple of 90 degrees.

    Example:
        >>> turn("north", 90)
        'east'
    """
    return SIDES[(SIDES.index(side) + degrees // 90) % 4]


def overlap(a: Rect, b: Rect) -> bool:
    """Return True when two boxes share an area, not only an edge.

    Example:
        >>> overlap((0, 0, 10, 10), (10, 0, 10, 10))
        False
    """
    dx = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])
    dy = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
    return dx > TOL and dy > TOL


def inside(a: Rect, b: Rect) -> bool:
    """Return True when box a lies inside box b.

    Example:
        >>> inside((1, 1, 5, 5), (0, 0, 10, 10))
        True
    """
    return (
        a[0] >= b[0] - TOL
        and a[1] >= b[1] - TOL
        and a[0] + a[2] <= b[0] + b[2] + TOL
        and a[1] + a[3] <= b[1] + b[3] + TOL
    )


def holds(r: Rect, px: float, py: float) -> bool:
    """Return True when the point lies in the box or on its edge.

    Example:
        >>> holds((0, 0, 10, 10), 10, 5)
        True
    """
    return r[0] - TOL <= px <= r[0] + r[2] + TOL and r[1] - TOL <= py <= r[1] + r[3] + TOL


def span(a0: float, a1: float, b0: float, b1: float) -> float:
    """Return the length that two intervals share.

    Example:
        >>> span(0, 10, 5, 20)
        5
    """
    return max(0, min(a1, b1) - max(a0, b0))


def facing(a: Rect, b: Rect) -> list[tuple[str, float]]:
    """Return each side of a that faces b, with the gap between them.

    Example:
        >>> facing((0, 0, 100, 100), (140, 0, 50, 100))
        [('east', 40)]
    """
    out = []
    if span(a[1], a[1] + a[3], b[1], b[1] + b[3]) >= FACING:
        if b[0] >= a[0] + a[2] - TOL:
            out.append(("east", b[0] - (a[0] + a[2])))
        if b[0] + b[2] <= a[0] + TOL:
            out.append(("west", a[0] - (b[0] + b[2])))
    if span(a[0], a[0] + a[2], b[0], b[0] + b[2]) >= FACING:
        if b[1] >= a[1] + a[3] - TOL:
            out.append(("south", b[1] - (a[1] + a[3])))
        if b[1] + b[3] <= a[1] + TOL:
            out.append(("north", a[1] - (b[1] + b[3])))
    return out


def centre(r: Rect) -> tuple[float, float]:
    """Return the centre of a box.

    Example:
        >>> centre((0, 0, 10, 20))
        (5.0, 10.0)
    """
    return (r[0] + r[2] / 2, r[1] + r[3] / 2)


# ---------------------------------------------------------------- reading


def _style(style: str) -> dict[str, str]:
    """Split a draw.io style string into its keys.

    Example:
        >>> _style("shape=x;rotation=90;html=1;")["rotation"]
        '90'
    """
    return dict(kv.split("=", 1) for kv in style.split(";") if "=" in kv)


def _text(label: str) -> str:
    """Return the first line of an HTML label as plain text.

    Example:
        >>> _text("<b>Bed</b><br>140 × 200")
        'Bed'
    """
    first = re.split(r"<br\s*/?>", html.unescape(label or ""), maxsplit=1)[0]
    return re.sub(r"<[^>]+>", "", first).strip()


def model_xml(text: str) -> str:
    """Return the first diagram's mxGraphModel from a .drawio file or an editable SVG.

    A compressed diagram (deflate, then base64) is expanded.

    Example:
        >>> model_xml('<mxfile><diagram id="a"><mxGraphModel/></diagram></mxfile>')
        '<mxGraphModel/>'
    """
    head = text[: text.find(">", text.find("<svg")) + 1] if "<svg" in text[:4096] else ""
    if head:
        found = re.search(r'content="([^"]*)"', head)
        if not found:
            raise ValueError("the SVG has no embedded model: export it with -e")
        text = html.unescape(found.group(1))
    if text.lstrip().startswith("<mxGraphModel"):
        return text.strip()
    found = re.search(r"<diagram[^>]*>(.*?)</diagram>", text, re.DOTALL)
    if not found:
        raise ValueError("no draw.io diagram found")
    inner = found.group(1).strip()
    if inner.startswith("<mxGraphModel"):
        return inner
    raw = zlib.decompress(base64.b64decode(inner), -15).decode("utf-8")
    return urllib.parse.unquote(raw)


def _cells(root: ET.Element) -> list[tuple[str, str, ET.Element]]:
    """Return (id, label, mxCell) for every cell, unwrapping UserObject wrappers.

    Example:
        >>> _cells(ET.fromstring('<root><mxCell id="2" value="a"/></root>'))[0][:2]
        ('2', 'a')
    """
    out = []
    for el in root.iter():
        if el.tag in ("UserObject", "object") and el.find("mxCell") is not None:
            out.append((el.get("id", ""), el.get("label", ""), el.find("mxCell")))
        elif el.tag == "mxCell" and el.get("id"):
            out.append((el.get("id", ""), el.get("value", ""), el))
    return out


def _furniture_type(shape: str, label: str, w: float, h: float) -> str:
    """Return the catalogue entry that a stencil or a labelled box draws.

    Example:
        >>> _furniture_type("bed_double", "", 180, 200)
        'Bed king'
    """
    matches = [k for k, (s, _, _) in fp.STENCILS.items() if shape and s == shape]
    for key in matches:
        _, cw, cd = fp.STENCILS[key]
        if {round(cw), round(cd)} == {round(w), round(h)}:
            return key
    if matches:
        return matches[0]
    return _text(label) or shape or "Furniture"


def _door(cid: str, rect: Rect, st: dict[str, str], wall: float) -> Item:
    """Build a door from its leaf stencil, with the band of wall it fills.

    The stencil's band is north of its square when it is not turned, and the
    leaf of doorRight hangs from the east end (see DOOR_STENCIL).

    Example:
        >>> _door("n:D", (0, 0, 80, 80), {"shape": "mxgraph.floorplan.doorRight"}, 10).band
        (0, -10, 80, 10)
    """
    x, y, s, _ = rect
    rot = int(float(st.get("rotation", "0"))) % 360
    side = turn("north", rot)
    hinge = turn("east" if st["shape"].endswith("doorRight") else "west", rot)
    band = {
        "north": (x, y - wall, s, wall),
        "south": (x, y + s, s, wall),
        "east": (x + s, y, wall, s),
        "west": (x - wall, y, wall, s),
    }[side]
    named = cid.startswith("n:")
    return Item("door", cid[2:] if named else "Door", *rect, named=named, band=band, side=side, hinge=hinge)


def _widen(band: Rect, jambs: list[Rect]) -> Rect:
    """Extend a door band over the jambs that sit at its two ends.

    Example:
        >>> _widen((4, 0, 82, 10), [(0, 0, 4, 10), (86, 0, 4, 10)])
        (0, 0, 90, 10)
    """
    x, y, w, h = band
    for jx, jy, jw, jh in jambs:
        if w >= h and span(y, y + h, jy, jy + jh) > TOL:
            if abs(jx + jw - x) <= TOL:
                x, w = jx, w + jw
            elif abs(jx - (x + w)) <= TOL:
                w += jw
        elif h > w and span(x, x + w, jx, jx + jw) > TOL:
            if abs(jy + jh - y) <= TOL:
                y, h = jy, h + jh
            elif abs(jy - (y + h)) <= TOL:
                h += jh
    return (x, y, w, h)


def parse(model: str, origin: tuple[float, float], scale: int = 25, wall: float = 10.0) -> list[Item]:
    """Turn draw.io cells into plan items, in centimetres from `origin`.

    `model` is an mxGraphModel or a run of mxCell elements. Group offsets are
    added, and a cell turned by 90 or 270 degrees has its box turned too.

    Example:
        >>> s = fp.new_sheet()
        >>> _ = fp.wall(s, 0, 0, 100, 10)
        >>> parse("".join(s.cells), s.origin)[0].rect
        (0.0, 0.0, 100.0, 10.0)
    """
    root = ET.fromstring(model if model.startswith("<mxGraphModel") else f"<root>{model}</root>")
    cells = _cells(root)
    geo = {}
    parent = {}
    for cid, _, cell in cells:
        g = cell.find("mxGeometry")
        if g is not None and cell.get("vertex") == "1":
            geo[cid] = (float(g.get("x", 0)), float(g.get("y", 0)), float(g.get("width", 0)), float(g.get("height", 0)))
        parent[cid] = cell.get("parent", "1")

    def offset(cid: str) -> tuple[float, float]:
        p = parent.get(cid, "1")
        if p in ("0", "1") or p not in geo:
            return (0.0, 0.0)
        ox, oy = offset(p)
        return (ox + geo[p][0], oy + geo[p][1])

    per_cm = fp.u(fp.Sheet(scale=scale), 1)
    items: list[Item] = []
    jambs: list[Rect] = []
    panels: list[Rect] = []
    for cid, label, cell in cells:
        if cid not in geo:
            continue
        st = _style(cell.get("style", ""))
        gx, gy, gw, gh = geo[cid]
        ox, oy = offset(cid)
        if round(float(st.get("rotation", "0"))) % 180 == 90:
            cx, cy = gx + gw / 2, gy + gh / 2
            gx, gy, gw, gh = cx - gh / 2, cy - gw / 2, gh, gw
        rect = (
            round((gx + ox - origin[0]) / per_cm, 2),
            round((gy + oy - origin[1]) / per_cm, 2),
            round(gw / per_cm, 2),
            round(gh / per_cm, 2),
        )
        named = cid.startswith("n:")
        shape = st.get("shape", "").removeprefix("mxgraph.floorplan.") if "floorplan" in st.get("shape", "") else ""
        fill = st.get("fillColor", "").upper()
        if st.get("room") == "1":
            items.append(Item("room", cid[2:] if named else _text(label), *rect, named=named, use=st.get("use", "")))
        elif fill == "#595959":
            items.append(Item("wall", cid[2:] if named else "Wall", *rect, named=named))
        elif shape in ("doorRight", "doorLeft"):
            items.append(_door(cid, rect, st, wall))
        elif shape in ("window", "doorSlidingGlass"):
            kind = "window" if shape == "window" else "slider"
            items.append(Item(kind, cid[2:] if named else kind.title(), *rect, named=named, band=rect))
        elif st.get("fillStyle") == "hatch":
            jambs.append(rect)
        elif fill in ("#A6A6A6", "#D9D9D9"):
            panels.append(rect)
        elif shape or (fill == "#F2F2F2" and "text" not in st):
            kind = _furniture_type(shape, label, rect[2], rect[3])
            items.append(Item("furniture", cid[2:] if named else kind, *rect, named=named, type=kind))
    items = [replace(i, band=_widen(i.band, jambs)) if i.kind == "door" and i.band else i for i in items]
    return _join_panels(items, panels)


def _join_panels(items: list[Item], panels: list[Rect]) -> list[Item]:
    """Grow each wardrobe carcass over the sliding panels that touch it.

    Example:
        >>> carcass = Item("furniture", "W", 0, 0, 100, 51.5)
        >>> _join_panels([carcass], [(0, 51.5, 55, 4.25)])[0].rect
        (0, 0, 100, 55.75)
    """
    out = list(items)
    for p in panels:
        for k, it in enumerate(out):
            grown = (p[0] - 1, p[1] - 1, p[2] + 2, p[3] + 2)
            if it.kind == "furniture" and overlap(grown, it.rect):
                x0, y0 = min(it.x, p[0]), min(it.y, p[1])
                x1, y1 = max(it.x + it.w, p[0] + p[2]), max(it.y + it.h, p[1] + p[3])
                out[k] = replace(it, x=x0, y=y0, w=round(x1 - x0, 2), h=round(y1 - y0, 2))
                break
    return out


def items(sheet: fp.Sheet) -> list[Item]:
    """Read the plan items of a sheet that is still in memory.

    Example:
        >>> items(fp.new_sheet())
        []
    """
    return parse("".join(sheet.cells), sheet.origin, sheet.scale, sheet.wall)


def read(path: str, scale: int = 25, wall: float = 10.0, origin: tuple[float, float] = (105.0, 315.0)) -> list[Item]:
    """Read the plan items of a .drawio file or an editable SVG.

    The default origin is the Sheet default, so a single-room sheet reads back
    in the generator's own centimetres.

    Example:
        >>> read  # doctest: +ELLIPSIS
        <function read at ...>
    """
    with open(path, encoding="utf-8") as fh:
        return parse(model_xml(fh.read()), origin, scale, wall)


# ---------------------------------------------------------------- checks


def finding(code: str, element: str, message: str, fix: str, elements: list[str] | None = None) -> dict:
    """Build one finding.

    Example:
        >>> finding("W_X", "Bed", "m", "f")["elements"]
        ['Bed']
    """
    return {"code": code, "element": element, "elements": elements or [element], "message": message, "fix": fix}


def _of(plan: list[Item], *kinds: str) -> list[Item]:
    """Return the items of the given kinds.

    Example:
        >>> _of([Item("wall", "w", 0, 0, 1, 1)], "room")
        []
    """
    return [i for i in plan if i.kind in kinds]


def _room_at(rooms: list[Item], px: float, py: float) -> Item | None:
    """Return the room that holds a point, if any.

    Example:
        >>> _room_at([Item("room", "A", 0, 0, 10, 10)], 5, 5).name
        'A'
    """
    return next((r for r in rooms if holds(r.rect, px, py)), None)


def links(plan: list[Item]) -> tuple[set[frozenset[str]], set[str]]:
    """Return the pairs of rooms that open into each other, and the entrance rooms.

    A door or a slider joins the rooms on its two sides. Two rooms that touch
    along 20 cm or more, with no wall between, are one open space. A door with no
    room on one side is an entrance.

    Example:
        >>> links([Item("room", "A", 0, 0, 10, 100), Item("room", "B", 10, 0, 10, 100)])[0] == {frozenset("AB")}
        True
    """
    rooms = _of(plan, "room")
    pairs: set[frozenset[str]] = set()
    entrances: set[str] = set()
    for o in _of(plan, "door", "slider"):
        bx, by, bw, bh = o.band
        if bw >= bh:
            ends = [(bx + bw / 2, by - 1), (bx + bw / 2, by + bh + 1)]
        else:
            ends = [(bx - 1, by + bh / 2), (bx + bw + 1, by + bh / 2)]
        a, b = (_room_at(rooms, *p) for p in ends)
        if a and b and a.name != b.name:
            pairs.add(frozenset((a.name, b.name)))
        elif a or b:
            entrances.add((a or b).name)
    for i, a in enumerate(rooms):
        for b in rooms[i + 1 :]:
            side = abs(a.x + a.w - b.x) <= TOL or abs(b.x + b.w - a.x) <= TOL
            top = abs(a.y + a.h - b.y) <= TOL or abs(b.y + b.h - a.y) <= TOL
            if (side and span(a.y, a.y + a.h, b.y, b.y + b.h) >= FACING) or (
                top and span(a.x, a.x + a.w, b.x, b.x + b.w) >= FACING
            ):
                pairs.add(frozenset((a.name, b.name)))
    return pairs, entrances


def windows_of(plan: list[Item], room: Item) -> list[Item]:
    """Return the windows and sliders in the walls of a room.

    Example:
        >>> r = Item("room", "A", 0, 0, 100, 100)
        >>> w = Item("window", "W", 20, -10, 50, 10, band=(20, -10, 50, 10))
        >>> [i.name for i in windows_of([r, w], r)]
        ['W']
    """
    out = []
    for o in _of(plan, "window", "slider"):
        bx, by, bw, bh = o.band
        on_x = abs(by + bh - room.y) <= TOL or abs(by - (room.y + room.h)) <= TOL
        on_y = abs(bx + bw - room.x) <= TOL or abs(bx - (room.x + room.w)) <= TOL
        if (on_x and span(bx, bx + bw, room.x, room.x + room.w) > TOL) or (
            on_y and span(by, by + bh, room.y, room.y + room.h) > TOL
        ):
            out.append(o)
    return out


def _hosting(o: Item, walls: list[Item]) -> list[dict]:
    """Check that a wall meets both ends of an opening, and give the exact fix.

    Example:
        >>> w = Item("window", "W", 0, 0, 50, 10, band=(0, 0, 50, 10))
        >>> [f["code"] for f in _hosting(w, [])]
        ['E_OPENING_OFF_WALL', 'E_OPENING_OFF_WALL']
    """
    bx, by, bw, bh = o.band
    out = []
    if bw >= bh:
        mid = by + bh / 2
        ends = [("west", bx, -1), ("east", bx + bw, 1)]
        line = [w for w in walls if w.y - TOL <= mid <= w.y + w.h + TOL]
        faces = {"west": [w.x + w.w for w in line], "east": [w.x for w in line]}
        probe = [(e, (pos + 1 * d, mid)) for e, pos, d in ends]
        axis = "x"
    else:
        mid = bx + bw / 2
        ends = [("north", by, -1), ("south", by + bh, 1)]
        line = [w for w in walls if w.x - TOL <= mid <= w.x + w.w + TOL]
        faces = {"north": [w.y + w.h for w in line], "south": [w.y for w in line]}
        probe = [(e, (mid, pos + 1 * d)) for e, pos, d in ends]
        axis = "y"
    for (end, pos, d), (_, point) in zip(ends, probe):
        if any(holds(w.rect, *point) for w in walls):
            continue
        near = [f for f in faces[end] if (f - pos) * d >= -TOL]
        best = min(near, key=lambda f: abs(f - pos)) if near else None
        if best is not None and abs(best - pos) <= 30:
            fix = f"Move the {end} end of {o.name} from {pos:g} cm to {best:g} cm, or extend the wall to {pos:g} cm."
        else:
            fix = f"Draw a wall that meets the {end} end of {o.name} at {axis} {pos:g} cm."
        out.append(finding("E_OPENING_OFF_WALL", o.name, f"No wall meets the {end} end of {o.name}.", fix))
    return out


def _large(i: Item) -> bool:
    """Return True for a piece that needs a clear gap around it.

    Example:
        >>> _large(Item("furniture", "Bed", 0, 0, 140, 200, type="Bed double"))
        True
    """
    return i.w * i.h >= SMALL and "chair" not in i.type.lower()


def _tucks(a: Item, b: Item) -> bool:
    """Return True when two pieces may share floor: a chair at a table, or a small piece on a big one.

    Example:
        >>> _tucks(Item("furniture", "C", 0, 0, 1, 1, type="Office chair"), Item("furniture", "D", 0, 0, 1, 1, type="Desk"))
        True
    """
    ta, tb = a.type.lower(), b.type.lower()
    seat = ("chair" in ta and ("table" in tb or "desk" in tb)) or ("chair" in tb and ("table" in ta or "desk" in ta))
    small_on = (a.w * a.h < SMALL and inside(a.rect, b.rect)) or (b.w * b.h < SMALL and inside(b.rect, a.rect))
    return seat or small_on


def piece_findings(plan: list[Item], min_pass: float = MIN_PASS) -> list[dict]:
    """Check each piece of furniture against walls, door swings, rooms and the other pieces.

    Example:
        >>> piece_findings([])
        []
    """
    out = []
    walls, rooms, doors = _of(plan, "wall"), _of(plan, "room"), _of(plan, "door")
    pieces = _of(plan, "furniture")
    for k, p in enumerate(pieces):
        for w in walls:
            if overlap(p.rect, w.rect):
                out.append(
                    finding("W_OVERLAP", p.name, f"{p.name} overlaps a wall.", "Run finish.repair() for a free place.")
                )
                break
        for d in doors:
            if overlap(p.rect, d.rect):
                out.append(
                    finding(
                        "W_OVERLAP",
                        p.name,
                        f"{p.name} sits in the swing of door {d.name}.",
                        "Run finish.repair() for a free place.",
                        [p.name, d.name],
                    )
                )
        for q in pieces[k + 1 :]:
            if overlap(p.rect, q.rect) and not _tucks(p, q):
                out.append(
                    finding(
                        "W_OVERLAP",
                        p.name,
                        f"{p.name} overlaps {q.name}.",
                        "Run finish.repair() for a free place.",
                        [p.name, q.name],
                    )
                )
        if rooms and not any(inside(p.rect, r.rect) for r in rooms):
            out.append(finding("W_OUTSIDE_ROOM", p.name, f"{p.name} is not inside one room.", "Move it into one room."))
    out += _tight_gaps(pieces, walls, min_pass)
    return out


def _tight_gaps(pieces: list[Item], walls: list[Item], min_pass: float) -> list[dict]:
    """Find the gaps that are too wide to touch and too narrow to walk through.

    Each large piece is checked against the nearest wall or large piece on each side.

    Example:
        >>> a = Item("furniture", "A", 0, 0, 100, 100, type="Bed")
        >>> b = Item("furniture", "B", 140, 0, 100, 100, type="Dresser")
        >>> [f["code"] for f in _tight_gaps([a, b], [], 60)]
        ['W_TIGHT_GAP']
    """
    out = []
    seen = set()
    big = [p for p in pieces if _large(p)]
    for p in big:
        nearest: dict[str, tuple[float, Item]] = {}
        for q in walls + [b for b in big if b is not p]:
            if overlap(p.rect, q.rect):
                continue
            for side, gap in facing(p.rect, q.rect):
                if side not in nearest or gap < nearest[side][0]:
                    nearest[side] = (gap, q)
        for side, (gap, q) in nearest.items():
            key = frozenset((id(p), id(q)))
            if not FLUSH < gap < min_pass or key in seen:
                continue
            seen.add(key)
            other = "the wall" if q.kind == "wall" else q.name
            out.append(
                finding(
                    "W_TIGHT_GAP",
                    p.name,
                    f"{gap:g} cm between {p.name} and {other}, on the {side} side of {p.name}. "
                    f"A person needs {min_pass:g} cm to pass.",
                    f"Move {p.name} {gap:g} cm {side} to close the gap, "
                    f"or {min_pass - gap:g} cm the other way to open it to {min_pass:g} cm.",
                    [p.name] + ([q.name] if q.kind == "furniture" else []),
                )
            )
    return out


def lint(plan: list[Item], min_pass: float = MIN_PASS) -> list[dict]:
    """Check a plan for faults that a person sees at once on the sheet.

    Openings must sit in walls. Door swings must not clash. Every room must be
    reachable from an entrance. Bedrooms and living rooms need a window. Each
    piece must stay clear of walls, swings and other pieces, inside one room,
    and either touch its neighbours or leave `min_pass` cm to walk through.

    Example:
        >>> lint([])
        []
    """
    out = []
    walls, rooms, doors = _of(plan, "wall"), _of(plan, "room"), _of(plan, "door")
    for o in _of(plan, "door", "window", "slider"):
        out += _hosting(o, walls)
    for k, a in enumerate(doors):
        for b in doors[k + 1 :]:
            if overlap(a.rect, b.rect):
                out.append(
                    finding(
                        "W_DOOR_CLASH",
                        a.name,
                        f"The swings of {a.name} and {b.name} overlap.",
                        "Change a hinge or a swing.",
                        [a.name, b.name],
                    )
                )
    if rooms:
        out += _reach(plan, rooms)
        for r in rooms:
            if r.use in WINDOWED and not windows_of(plan, r):
                out.append(
                    finding(
                        "W_NO_WINDOW",
                        r.name,
                        f"{r.name} ({r.use}) has no window.",
                        "Draw its window, or check the survey.",
                    )
                )
    return out + piece_findings(plan, min_pass)


def _reach(plan: list[Item], rooms: list[Item]) -> list[dict]:
    """Find the rooms that no path from an entrance reaches.

    Example:
        >>> _reach([], [Item("room", "A", 0, 0, 1, 1)])[0]["code"]
        'W_NO_ENTRANCE'
    """
    pairs, entrances = links(plan)
    if not entrances:
        return [finding("W_NO_ENTRANCE", "plan", "No door leads into the plan from outside.", "Draw the entry door.")]
    seen, queue = set(entrances), deque(entrances)
    while queue:
        here = queue.popleft()
        for pair in pairs:
            if here in pair:
                (there,) = pair - {here} or {here}
                if there not in seen:
                    seen.add(there)
                    queue.append(there)
    return [
        finding("W_UNREACHABLE", r.name, f"No door or opening leads into {r.name}.", "Draw the door that serves it.")
        for r in rooms
        if r.name not in seen
    ]


BRIEF_KEYS = {
    "width",
    "depth",
    "min_width",
    "max_width",
    "min_depth",
    "max_depth",
    "min_area_m2",
    "max_area_m2",
    "windows",
}


def area(r: Item) -> float:
    """Return a room's internal floor area in square metres.

    Example:
        >>> area(Item("room", "A", 0, 0, 300, 360))
        10.8
    """
    return round(r.w * r.h / 10000, 2)


def check_brief(plan: list[Item], brief: dict) -> list[dict]:
    """Check a plan against a brief, including the sizes it must keep.

    A brief is plain JSON. `width` and `depth` are keeps: exact internal sizes
    in cm that every edit must hold, to within `tolerance` (0.5 cm by default).
    `min_`/`max_` sizes, areas and a minimum count of `windows` are bands. At the
    top level, `count` is the number of rooms, `total_area_m2` is [min, max] and
    `connected` lists pairs of rooms that must open into each other.

    Example:
        >>> check_brief([Item("room", "A", 0, 0, 300, 300)], {"rooms": {"A": {"width": 300}}})
        []
    """
    tol = float(brief.get("tolerance", TOL))
    rooms = {r.name: r for r in _of(plan, "room")}
    out = []
    for name, spec in brief.get("rooms", {}).items():
        unknown = set(spec) - BRIEF_KEYS
        if unknown:
            raise ValueError(f"unknown brief keys for {name}: {sorted(unknown)}")
        r = rooms.get(name)
        if r is None:
            out.append(finding("E_ROOM_MISSING", name, f"The brief asks for {name}.", f"Tag the room {name}."))
            continue
        size = {"width": r.w, "depth": r.h}
        for dim, actual in size.items():
            if dim in spec and abs(actual - spec[dim]) > tol:
                keep = float(spec[dim])
                out.append(
                    finding(
                        "W_KEEP_VIOLATED",
                        name,
                        f"{name} {dim} is {actual:.1f} cm. The keep is {keep:.1f} cm. Residual {actual - keep:+.1f} cm.",
                        "Change the geometry back to the kept size. Change the keep only when the survey changed.",
                    )
                )
            low, high = spec.get(f"min_{dim}"), spec.get(f"max_{dim}")
            if (low is not None and actual < low - tol) or (high is not None and actual > high + tol):
                out.append(
                    finding(
                        "E_BRIEF_SIZE",
                        name,
                        f"{name} {dim} is {actual:g} cm. The brief allows {low or '-'} to {high or '-'} cm.",
                        "Resize the room.",
                    )
                )
        low, high = spec.get("min_area_m2"), spec.get("max_area_m2")
        if (low is not None and area(r) < low) or (high is not None and area(r) > high):
            out.append(
                finding(
                    "E_BRIEF_AREA",
                    name,
                    f"{name} is {area(r):g} m². The brief allows {low or '-'} to {high or '-'} m².",
                    "Resize the room.",
                )
            )
        count = len(windows_of(plan, r))
        if count < spec.get("windows", 0):
            out.append(
                finding(
                    "E_BRIEF_WINDOWS",
                    name,
                    f"{name} has {count} windows. The brief asks for {spec['windows']}.",
                    "Add a window.",
                )
            )
    if "count" in brief and len(rooms) != brief["count"]:
        out.append(
            finding(
                "E_BRIEF_COUNT",
                "plan",
                f"The plan has {len(rooms)} rooms. The brief asks for {brief['count']}.",
                "Add or remove a room.",
            )
        )
    if "total_area_m2" in brief:
        low, high = brief["total_area_m2"]
        total = round(sum(area(r) for r in rooms.values()), 2)
        if not low <= total <= high:
            out.append(
                finding(
                    "E_BRIEF_TOTAL_AREA",
                    "plan",
                    f"The rooms total {total:g} m². The brief allows {low:g} to {high:g} m².",
                    "Resize the rooms.",
                )
            )
    pairs, _ = links(plan)
    for a, b in brief.get("connected", []):
        if a in rooms and b in rooms and frozenset((a, b)) not in pairs:
            out.append(
                finding(
                    "W_NOT_CONNECTED",
                    a,
                    f"{a} does not open into {b}.",
                    f"Draw a door between {a} and {b}.",
                    [a, b],
                )
            )
    return out


def impact(old: list[Item], new: list[Item], lock: list[str] | tuple[str, ...] = ()) -> list[dict]:
    """Compare two versions of a plan by name, and fail when a locked element changed.

    Only named elements can be compared. Name every element that a later edit
    must not move.

    Example:
        >>> impact([Item("room", "A", 0, 0, 1, 1, named=True)], [], lock=["A"])[0]["code"]
        'E_LOCKED_ELEMENT_CHANGED'
    """
    before = {i.name: i for i in old if i.named}
    after = {i.name: i for i in new if i.named}
    out = [
        finding("E_LOCK_UNNAMED", name, f"No element is named {name}.", "Lock a name that is on the sheet.")
        for name in lock
        if name not in before
    ]
    for name in sorted(set(before) | set(after)):
        a, b = before.get(name), after.get(name)
        if a and b and all(abs(p - q) <= TOL for p, q in zip(a.rect, b.rect)):
            continue
        if b is None:
            change = "was removed"
        elif a is None:
            change = "was added"
        else:
            dx, dy, dw, dh = (round(q - p, 2) for p, q in zip(a.rect, b.rect))
            change = f"moved by ({dx:+g}, {dy:+g}) cm and resized by ({dw:+g}, {dh:+g}) cm"
        if name in lock:
            out.append(finding("E_LOCKED_ELEMENT_CHANGED", name, f"{name} {change}.", "Change the edit, not the lock."))
        else:
            out.append(finding("I_CHANGED", name, f"{name} {change}.", ""))
    return out


def schedule(plan: list[Item]) -> list[tuple[str, float, float, float]]:
    """List each room with its internal width, depth and area.

    Example:
        >>> schedule([Item("room", "A", 0, 0, 300, 360)])
        [('A', 300, 360, 10.8)]
    """
    return [(r.name, r.w, r.h, area(r)) for r in _of(plan, "room")]


# ---------------------------------------------------------------- command line


def _report(findings: list[dict], strict: bool) -> int:
    """Print findings one per line and return the exit status.

    Example:
        >>> _report([], False)
        0
    """
    for f in findings:
        print(f"{f['code']} {f['element']}: {f['message']}" + (f" Fix: {f['fix']}" if f["fix"] else ""))
    errors = [f for f in findings if f["code"].startswith("E_")]
    warnings = [f for f in findings if f["code"].startswith("W_")]
    return 2 if errors or (strict and warnings) else 0


def main(argv: list[str] | None = None) -> int:
    """Run the command line.

    Example:
        >>> main  # doctest: +ELLIPSIS
        <function main at ...>
    """
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--scale", type=int, default=25, help="drawing scale denominator")
    ap.add_argument("--wall", type=float, default=10.0, help="wall thickness in cm")
    sub = ap.add_subparsers(dest="cmd", required=True)
    lp = sub.add_parser("lint", help="check a plan, and a brief if given")
    lp.add_argument("plan")
    lp.add_argument("--brief", help="JSON brief with keeps and bands")
    lp.add_argument("--min-pass", type=float, default=MIN_PASS)
    lp.add_argument("--strict", action="store_true", help="fail on warnings too")
    ip = sub.add_parser("impact", help="compare two versions by name")
    ip.add_argument("old")
    ip.add_argument("new")
    ip.add_argument("--lock", default="", help="comma-separated names that must not change")
    sp = sub.add_parser("schedule", help="list rooms with size and area")
    sp.add_argument("plan")
    args = ap.parse_args(argv)
    try:
        if args.cmd == "lint":
            plan = read(args.plan, args.scale, args.wall)
            found = lint(plan, args.min_pass)
            if args.brief:
                with open(args.brief, encoding="utf-8") as fh:
                    found += check_brief(plan, json.load(fh))
            return _report(found, args.strict)
        if args.cmd == "impact":
            lock = [n.strip() for n in args.lock.split(",") if n.strip()]
            found = impact(read(args.old, args.scale, args.wall), read(args.new, args.scale, args.wall), lock)
            return _report(found, False)
        for name, w, d, a in schedule(read(args.plan, args.scale, args.wall)):
            print(f"{name}\t{w:g} × {d:g} cm\t{a:.2f} m²")
        return 0
    except (OSError, ValueError, ET.ParseError) as err:
        print(f"plan.py: {err}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
