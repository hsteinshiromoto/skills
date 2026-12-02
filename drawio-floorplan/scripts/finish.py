#!/usr/bin/env python3
"""Repair furniture, furnish empty rooms and finish a sheet.

`repair()` proposes the smallest move that clears each faulty piece. It changes
nothing: copy the new positions into the generator. `furnish()` draws a standard
set of pieces into an empty room, in orange, because nobody surveyed them.
`finish()` adds the room schedule, title block and scale bar that a sheet lacks.

Usage:
    python3 finish.py repair PLAN [--min-pass 60]
"""

from __future__ import annotations

import argparse
import itertools
import sys
from dataclasses import replace

import floorplan as fp
import plan as pl

USES: dict[str, list[tuple[str, str]]] = {
    "bedroom": [("Bed double", "wall"), ("Wardrobe 150", "wall")],
    "living": [("Sofa 3 seat", "wall"), ("TV", "opposite:Sofa 3 seat"), ("Coffee table", "centre")],
    "dining": [("Dining table 4", "centre")],
    "study": [("Desk", "wall"), ("Bookcase", "wall")],
    "bathroom": [("Toilet", "wall"), ("Basin", "wall"), ("Shower", "wall")],
    "kitchen": [("Refrigerator", "wall"), ("Kitchen sink", "wall"), ("Cooktop", "wall")],
    "laundry": [("Washing machine", "wall"), ("Dryer", "wall")],
}
"""The pieces that furnish() draws for each room use, in order, with a placement rule.

"wall" puts the back of the piece to a wall. "centre" tries the middle of the
room first. "opposite:<item>" puts the piece on the wall that faces an earlier
piece, centred on it.
"""

TALL = ("Wardrobe", "Bookcase", "Refrigerator")  # never in front of a window
APPROACH = 60.0  # cm of clear floor in front of a door or a slider
BACK_TO = {"north": 0, "east": 90, "south": 180, "west": 270}  # wall side to rotation


def _zones(plan: list[pl.Item], room: pl.Item, tall: bool) -> list[pl.Rect]:
    """Return the floor in a room that a new piece must keep clear.

    That is each door's swing, the approach on the other side of each door and
    both sides of each slider, and, for a tall piece, the floor in front of each
    window.

    Example:
        >>> _zones([], pl.Item("room", "A", 0, 0, 100, 100), True)
        []
    """
    out = []
    for o in pl._of(plan, "door", "slider", "window"):
        bx, by, bw, bh = o.band
        if bw >= bh:
            sides = [(bx, by - APPROACH, bw, APPROACH), (bx, by + bh, bw, APPROACH)]
        else:
            sides = [(bx - APPROACH, by, APPROACH, bh), (bx + bw, by, APPROACH, bh)]
        if o.kind == "door":
            far = {"north": 0, "west": 0, "south": 1, "east": 1}[o.side]
            sides = [o.rect, sides[far]]
        elif o.kind == "window" and not tall:
            continue
        out += [z for z in sides if pl.overlap(z, room.rect)]
    return out


def _clean(trial: list[pl.Item], piece: pl.Item, zones: list[pl.Rect], room: pl.Item, min_pass: float) -> bool:
    """Return True when a piece sits in its room with no finding against it.

    Example:
        >>> r = pl.Item("room", "A", 0, 0, 300, 300)
        >>> p = pl.Item("furniture", "P", 0, 0, 50, 50, type="Plant")
        >>> _clean([r, p], p, [], r, 60)
        True
    """
    if not pl.inside(piece.rect, room.rect) or any(pl.overlap(piece.rect, z) for z in zones):
        return False
    if any(i.kind == "furniture" and i.name != piece.name and pl.overlap(piece.rect, i.rect) for i in trial):
        return False
    return not any(piece.name in f["elements"] for f in pl.piece_findings(trial, min_pass))


def _stops(lo: float, hi: float, size: float, edges: list[tuple[float, float]], min_pass: float) -> list[float]:
    """Return the positions along one axis where a piece meets a room edge or an obstacle.

    Example:
        >>> _stops(0, 300, 100, [], 60)
        [0, 200]
    """
    out = [lo, hi - size]
    for a, b in edges:
        out += [b, a - size, b + min_pass, a - size - min_pass]
    return [p for p in dict.fromkeys(round(v, 2) for v in out) if lo - pl.TOL <= p <= hi - size + pl.TOL]


def repair(plan: list[pl.Item], min_pass: float = pl.MIN_PASS) -> list[dict]:
    """Propose the smallest move that clears each faulty piece of furniture.

    When two pieces clash, the smaller one moves. Each answer has the piece's
    `name`, its position `from`, its new position `to` (None when no place in
    its room is free) and a `fix` sentence. Positions are in the sheet's
    centimetres; subtract the offset of an `at()` view where the piece was drawn
    through one.

    Example:
        >>> repair([])
        []
    """
    plan = list(plan)
    faulty: list[str] = []
    for f in pl.piece_findings(plan, min_pass):
        pieces = [i for i in pl._of(plan, "furniture") if i.name in f["elements"]]
        if pieces:
            mover = min(pieces, key=lambda i: i.w * i.h).name
            if mover not in faulty:
                faulty.append(mover)
    out = []
    for name in faulty:
        k = next(n for n, i in enumerate(plan) if i.kind == "furniture" and i.name == name)
        p = plan[k]
        room = next((r for r in pl._of(plan, "room") if pl.holds(r.rect, *pl.centre(p.rect))), None)
        if room is None:
            out.append({"name": name, "from": (p.x, p.y), "to": None, "fix": f"{name} is in no room. Move it by hand."})
            continue
        zones = _zones(plan, room, any(t in p.type for t in TALL))
        others = [i.rect for i in plan if i.kind in ("wall", "door", "furniture") and i is not p] + zones
        xs = _stops(room.x, room.x + room.w, p.w, [(r[0], r[0] + r[2]) for r in others], min_pass) + [p.x]
        ys = _stops(room.y, room.y + room.h, p.h, [(r[1], r[1] + r[3]) for r in others], min_pass) + [p.y]
        best = None
        for x, y in sorted(itertools.product(xs, ys), key=lambda q: abs(q[0] - p.x) + abs(q[1] - p.y)):
            moved = replace(p, x=x, y=y)
            if _clean(plan[:k] + [moved] + plan[k + 1 :], moved, zones, room, min_pass):
                best = moved
                break
        if best is None:
            fix = f"No free place in {room.name} fits {name}. Move or remove a piece by hand."
            out.append({"name": name, "from": (p.x, p.y), "to": None, "fix": fix})
            continue
        plan[k] = best
        fix = f"Move {name} from ({p.x:g}, {p.y:g}) to ({best.x:g}, {best.y:g}) cm."
        out.append({"name": name, "from": (p.x, p.y), "to": (best.x, best.y), "fix": fix})
    return out


def _spots(
    item: str, room: pl.Item, blocks: list[pl.Rect], min_pass: float, sides: list[str], align: float | None = None
) -> list[tuple[float, float, int]]:
    """Return candidate places for a catalogue piece with its back to each of the given walls.

    A bed tries the middle of each wall first, and other pieces try the corners
    first. `align` is a centre position along the wall to try before all others.

    Example:
        >>> _spots("Toilet", pl.Item("room", "A", 0, 0, 200, 300), [], 60, ["east"])[0]
        (130.0, 0, 90)
    """
    _, w0, d0 = fp.STENCILS[item]
    out = []
    for side in sides:
        rot = BACK_TO[side]
        w, d = (d0, w0) if rot % 180 else (w0, d0)
        if side in ("north", "south"):
            lo, length, size, edges = room.x, room.w, w, [(b[0], b[0] + b[2]) for b in blocks]
        else:
            lo, length, size, edges = room.y, room.h, d, [(b[1], b[1] + b[3]) for b in blocks]
        mid = lo + (length - size) / 2
        stops = _stops(lo, lo + length, size, edges, min_pass)
        along = [mid] + stops if item.startswith("Bed") else stops + [mid]
        if align is not None:
            along = [align - size / 2] + along
        along = [a for a in along if lo - pl.TOL <= a <= lo + length - size + pl.TOL]
        if side in ("north", "south"):
            y = room.y if side == "north" else room.y + room.h - d
            out += [(a, y, rot) for a in along]
        else:
            x = room.x if side == "west" else room.x + room.w - w
            out += [(x, a, rot) for a in along]
    return list(dict.fromkeys((round(x, 2), round(y, 2), r) for x, y, r in out))


def _candidates(
    item: str,
    rule: str,
    room: pl.Item,
    blocks: list[pl.Rect],
    min_pass: float,
    placed: list[tuple[str, float, float, int]],
) -> list[tuple[float, float, int]]:
    """Return the places to try for a piece, in order, by its placement rule.

    Example:
        >>> _candidates("Dining table 4", "centre", pl.Item("room", "A", 0, 0, 300, 300), [], 60, [])[0]
        (90.0, 110.0, 0)
    """
    walls = sorted(BACK_TO, key=lambda s: -(room.h if s in ("east", "west") else room.w))
    if rule.startswith("opposite:"):
        anchor = next((p for p in placed if p[0] == rule.split(":", 1)[1]), None)
        if anchor is None:
            return []
        back = next(side for side, rot in BACK_TO.items() if rot == anchor[3])
        _, aw, ad = fp.STENCILS[anchor[0]]
        aw, ad = (ad, aw) if anchor[3] % 180 else (aw, ad)
        facing_wall = pl.turn(back, 180)
        align = anchor[1] + aw / 2 if facing_wall in ("north", "south") else anchor[2] + ad / 2
        return _spots(item, room, blocks, min_pass, [facing_wall], align)
    if rule == "centre":
        _, w0, d0 = fp.STENCILS[item]
        cx, cy = pl.centre(room.rect)
        middle = [(round(cx - w / 2, 2), round(cy - d / 2, 2), rot) for w, d, rot in ((w0, d0, 0), (d0, w0, 90))]
        return middle + _spots(item, room, blocks, min_pass, walls)
    return _spots(item, room, blocks, min_pass, walls)


def _place(
    todo: list[tuple[str, str]],
    plan: list[pl.Item],
    room: pl.Item,
    min_pass: float,
    placed: list[tuple[str, float, float, int]] | None = None,
) -> list[tuple[str, float, float, int]] | None:
    """Place each piece in turn, and step back when a later piece does not fit.

    Example:
        >>> _place([], [], pl.Item("room", "A", 0, 0, 1, 1), 60)
        []
    """
    placed = placed or []
    if not todo:
        return []
    item, rule = todo[0]
    zones = _zones(plan, room, any(t in item for t in TALL))
    blocks = [i.rect for i in plan if i.kind in ("door", "furniture")] + zones
    _, w0, d0 = fp.STENCILS[item]
    for x, y, rot in _candidates(item, rule, room, blocks, min_pass, placed):
        w, d = (d0, w0) if rot % 180 else (w0, d0)
        piece = pl.Item("furniture", f"{item} ({room.name})", x, y, w, d, named=True, type=item)
        if not _clean(plan + [piece], piece, zones, room, min_pass):
            continue
        rest = _place(todo[1:], plan + [piece], room, min_pass, placed + [(item, x, y, rot)])
        if rest is not None:
            return [(item, x, y, rot)] + rest
    return None


def furnish(sheet: fp.Sheet, room_name: str, use: str, min_pass: float = pl.MIN_PASS) -> list[str]:
    """Draw the standard pieces for a room's use into an empty room, in orange.

    Each piece stands with its back to a wall, clear of door swings, door
    approaches and the other pieces, and either touches its neighbours or leaves
    `min_pass` cm. Tall pieces keep clear of windows. A room that already holds
    furniture is left alone. Returns what could not be done, or an empty list.

    Example:
        >>> s = fp.new_sheet()
        >>> _ = fp.room(s, "Bath", 0, 0, 250, 200)
        >>> furnish(s, "Bath", "bathroom")
        []
    """
    plan = pl.items(sheet)
    room = next((i for i in plan if i.kind == "room" and i.name == room_name), None)
    if room is None:
        raise KeyError(f"no room named {room_name!r} on the sheet")
    if use not in USES:
        raise KeyError(f"no furniture set for use {use!r}; choose from {sorted(USES)}")
    if any(pl.holds(room.rect, *pl.centre(i.rect)) for i in pl._of(plan, "furniture")):
        return [f"{room_name} already holds furniture. furnish() adds nothing."]
    placed = _place(USES[use], plan, room, min_pass)
    if placed is None:
        return [f"The {use} pieces do not fit in {room_name} with {min_pass:g} cm to pass. Place them by hand."]
    for item, x, y, rot in placed:
        fp.stencil(sheet, item, x, y, rot, name=f"{item} ({room_name})", assumed=True)
    return []


def room_schedule(sheet: fp.Sheet, x: float, y: float, w: float = 400.0) -> None:
    """Draw a table of the rooms with their internal sizes, areas and the total, in page units.

    Example:
        >>> room_schedule(fp.new_sheet(), 0, 0)
    """
    rows = pl.schedule(pl.items(sheet))
    if not rows:
        return
    head = f"{fp.TEXT}align=left;fontSize=9;fontStyle=1;"
    cell = f"{fp.TEXT}align=left;fontSize=9;fontColor=#404040;"
    fp.page_box(sheet, x, y, w, 16, head, "ROOM SCHEDULE (internal faces)", "Room schedule")
    for k, (name, rw, rd, a) in enumerate(rows, start=1):
        fp.page_box(sheet, x, y + 16 * k, w * 0.45, 16, cell, name)
        fp.page_box(sheet, x + w * 0.45, y + 16 * k, w * 0.3, 16, cell, f"{rw:g} × {rd:g} cm")
        fp.page_box(sheet, x + w * 0.75, y + 16 * k, w * 0.25, 16, cell, f"{a:.2f} m²")
    total = sum(r[3] for r in rows)
    fp.page_box(sheet, x + w * 0.45, y + 16 * (len(rows) + 1), w * 0.3, 16, head, "Total")
    fp.page_box(sheet, x + w * 0.75, y + 16 * (len(rows) + 1), w * 0.25, 16, head, f"{total:.2f} m²")


def finish(sheet: fp.Sheet, title: str, subtitles: list[str], notes: list[str]) -> list[str]:
    """Add the room schedule, title block and scale bar that the sheet lacks.

    Each goes in the bottom-right corner of the page and is added only once.
    Returns the names of the items it added. Render the sheet afterwards and
    check that nothing sits on the plan.

    Example:
        >>> finish(fp.new_sheet(), "PLAN", [], [])
        ['Title block', 'Scale bar']
    """
    have = "".join(sheet.cells)
    pw, ph = sheet.page
    x, y = pw - 820, ph - 220
    added = []
    rooms = pl.schedule(pl.items(sheet))
    if rooms and 'id="n:Room schedule"' not in have:
        room_schedule(sheet, x, y - 16 * (len(rooms) + 3))
        added.append("Room schedule")
    if 'id="n:Title block"' not in have:
        fp.title_block(sheet, x, y, 800, 200, title, subtitles, notes)
        added.append("Title block")
    if 'id="n:Scale bar"' not in have:
        fp.scale_bar(sheet, pw - 340, y + 50)
        added.append("Scale bar")
    return added


def main(argv: list[str] | None = None) -> int:
    """Run the command line.

    Example:
        >>> main  # doctest: +ELLIPSIS
        <function main at ...>
    """
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--scale", type=int, default=25)
    ap.add_argument("--wall", type=float, default=10.0)
    sub = ap.add_subparsers(dest="cmd", required=True)
    rp = sub.add_parser("repair", help="propose moves that clear faulty furniture")
    rp.add_argument("plan")
    rp.add_argument("--min-pass", type=float, default=pl.MIN_PASS)
    args = ap.parse_args(argv)
    try:
        moves = repair(pl.read(args.plan, args.scale, args.wall), args.min_pass)
    except (OSError, ValueError) as err:
        print(f"finish.py: {err}", file=sys.stderr)
        return 1
    for m in moves:
        print(m["fix"])
    return 2 if any(m["to"] is None for m in moves) else 0


if __name__ == "__main__":
    sys.exit(main())
