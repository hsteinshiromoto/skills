#!/usr/bin/env python3
"""Helpers for drawing measured architectural floor plans to scale in draw.io.

Build a sheet, add walls, doors, windows, furniture and dimension chains in
centimetres, then save it as a `.drawio` file and export an editable SVG.

Example:
    >>> sheet = new_sheet(scale=25)
    >>> _ = wall(sheet, 0, -10, 400, 10)
    >>> _ = save(sheet, "/tmp/plan.drawio", "Plan 1:25")
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass, field, replace

CM_PER_UNIT = 2.54 / 96  # one draw.io unit at 100% is 1/96 inch

SURVEYED = "#0066CC"  # measured on site
ASSUMED = "#B35A00"  # inferred, and said so on the sheet

POCHE = "rounded=0;html=1;fillColor=#595959;strokeColor=#262626;strokeWidth=1;"
HATCH = "rounded=0;html=1;fillColor=#FFFFFF;strokeColor=#262626;fillStyle=hatch;strokeWidth=1;"
GLASS = "rounded=0;html=1;fillColor=#FFFFFF;strokeColor=#262626;strokeWidth=1;"
FURN = (
    "rounded=0;html=1;fillColor=#F2F2F2;strokeColor=#808080;verticalAlign=middle;"
    "align=center;fontSize=8;fontColor=#404040;whiteSpace=wrap;"
)
PANEL_FRONT = "rounded=0;html=1;fillColor=#A6A6A6;strokeColor=#262626;strokeWidth=1;"
PANEL_BACK = "rounded=0;html=1;fillColor=#D9D9D9;strokeColor=#262626;strokeWidth=1;"
SWING = "html=1;fillColor=none;strokeColor=#262626;strokeWidth=1;"
WITNESS = "endArrow=none;dashed=1;html=1;strokeColor=#BFBFBF;strokeWidth=1;"
OPENING = "endArrow=none;dashed=1;dashPattern=8 6;html=1;strokeWidth=3;"
TEXT = "text;html=1;strokeColor=none;fillColor=none;align=center;verticalAlign=middle;"
HAIRLINE = "endArrow=none;html=1;strokeColor=#262626;strokeWidth=1;"


@dataclass
class Sheet:
    """A single drawing sheet.

    Attributes:
        scale: denominator of the drawing scale, so 25 means 1:25.
        page: page size in draw.io units; (1654, 1169) is A3 landscape.
        origin: page position of internal coordinate (0, 0).
        wall: wall thickness in centimetres.
        jamb: door jamb thickness in centimetres.
        cells: accumulated mxCell XML fragments.
    """

    scale: int = 25
    page: tuple[float, float] = (1654.0, 1169.0)
    origin: tuple[float, float] = (105.0, 315.0)
    wall: float = 10.0
    jamb: float = 4.0
    cells: list[str] = field(default_factory=list)


def new_sheet(**kwargs: object) -> Sheet:
    """Create a sheet, overriding any Sheet field by keyword.

    Example:
        >>> new_sheet(scale=50).scale
        50
    """
    return Sheet(**kwargs)  # type: ignore[arg-type]


def at(sheet: Sheet, dx: float, dy: float) -> Sheet:
    """Return a view of `sheet` whose centimetre origin is moved by (dx, dy) cm.

    Composing rooms onto one sheet: pick one room's coordinates as master, then
    draw each other room through a view, in that room's own coordinates. The view
    shares the master's cell list, so everything drawn through it lands on the one
    sheet and `save()` still takes the master.

    Example:
        >>> master = new_sheet()
        >>> view = at(master, -9.0, 304.7)
        >>> _ = wall(view, 0, 0, 100, 10)
        >>> len(master.cells)
        1
    """
    ox, oy = sheet.origin
    return replace(sheet, origin=(ox + u(sheet, dx), oy + u(sheet, dy)))


def u(sheet: Sheet, cm: float) -> float:
    """Convert centimetres to draw.io units at the sheet's scale.

    Example:
        >>> round(u(new_sheet(scale=25), 100), 4)
        151.1811
    """
    return cm / (sheet.scale * CM_PER_UNIT)


def _cid(sheet: Sheet) -> str:
    """Return the next unique cell id.

    Counted off the cell list rather than a field, so a view made by `at()` keeps
    numbering from where the master left off instead of restarting and colliding.

    Example:
        >>> _cid(new_sheet())
        'c1'
    """
    return f"c{len(sheet.cells) + 1}"


def _esc(text: object) -> str:
    """Escape a value for an XML attribute.

    Example:
        >>> _esc("a<b")
        'a&lt;b'
    """
    return html.escape(str(text), quote=True)


def page_box(sheet: Sheet, px: float, py: float, pw: float, ph: float, style: str, label: str = "") -> str:
    """Place a vertex in page units. Use `<br>` in labels; `\\n` does not break.

    Example:
        >>> _ = page_box(new_sheet(), 0, 0, 10, 10, TEXT, "hi")
    """
    i = _cid(sheet)
    sheet.cells.append(
        f'<mxCell id="{i}" value="{_esc(label)}" style="{style}" vertex="1" parent="1">'
        f'<mxGeometry x="{px:.2f}" y="{py:.2f}" width="{pw:.2f}" height="{ph:.2f}" as="geometry"/>'
        f"</mxCell>"
    )
    return i


def box(sheet: Sheet, x: float, y: float, w: float, h: float, style: str, label: str = "") -> str:
    """Place a vertex sized in centimetres, relative to internal (0, 0).

    Example:
        >>> _ = box(new_sheet(), 0, 0, 10, 10, POCHE)
    """
    ox, oy = sheet.origin
    return page_box(sheet, ox + u(sheet, x), oy + u(sheet, y), u(sheet, w), u(sheet, h), style, label)


def page_line(sheet: Sheet, x1: float, y1: float, x2: float, y2: float, style: str) -> str:
    """Draw an edge between two page-unit points.

    Example:
        >>> _ = page_line(new_sheet(), 0, 0, 10, 0, WITNESS)
    """
    i = _cid(sheet)
    sheet.cells.append(
        f'<mxCell id="{i}" style="{style}" edge="1" parent="1">'
        f'<mxGeometry relative="1" as="geometry">'
        f'<mxPoint x="{x1:.2f}" y="{y1:.2f}" as="sourcePoint"/>'
        f'<mxPoint x="{x2:.2f}" y="{y2:.2f}" as="targetPoint"/></mxGeometry></mxCell>'
    )
    return i


def line(sheet: Sheet, x1: float, y1: float, x2: float, y2: float, style: str) -> str:
    """Draw an edge between two points given in centimetres.

    Example:
        >>> _ = line(new_sheet(), 0, 0, 100, 0, HAIRLINE)
    """
    ox, oy = sheet.origin
    return page_line(
        sheet,
        ox + u(sheet, x1),
        oy + u(sheet, y1),
        ox + u(sheet, x2),
        oy + u(sheet, y2),
        style,
    )


def wall(sheet: Sheet, x: float, y: float, w: float, h: float) -> str:
    """Draw a run of wall poché in centimetres.

    Example:
        >>> _ = wall(new_sheet(), 0, -10, 400, 10)
    """
    return box(sheet, x, y, w, h, POCHE)


def furniture(sheet: Sheet, x: float, y: float, w: float, h: float, label: str) -> str:
    """Draw a furniture or joinery footprint at its true size.

    Example:
        >>> _ = furniture(new_sheet(), 0, 0, 210, 140, "Sofa<br>210 × 140")
    """
    return box(sheet, x, y, w, h, FURN, label)


DOOR_STENCIL = {
    ("north", "west"): "shape=mxgraph.floorplan.doorRight;rotation=180;",
    ("north", "east"): "shape=mxgraph.floorplan.doorLeft;rotation=180;",
    ("south", "east"): "shape=mxgraph.floorplan.doorRight;",
    ("south", "west"): "shape=mxgraph.floorplan.doorLeft;",
}
"""Swing and hinge to stencil. Verified by export; `flipH`/`flipV` are ignored here."""


def door_h(sheet: Sheet, x0: float, x1: float, y_wall: float, swing: str = "north", hinge: str = "west") -> None:
    """Draw a door in a horizontal wall, dimensioned outside-to-outside.

    `x0`/`x1` bound the whole assembly and `y_wall` is the wall's north face.
    `swing` is "north" or "south", `hinge` is "west" or "east".

    shortcut: horizontal walls only; for a door in a vertical wall, probe the
    stencil orientations first and add a `door_v` beside this.

    Example:
        >>> door_h(new_sheet(), 0, 90, 100, "north", "east")
    """
    j, t = sheet.jamb, sheet.wall
    box(sheet, x0, y_wall, j, t, HATCH)
    box(sheet, x1 - j, y_wall, j, t, HATCH)
    clear = (x1 - j) - (x0 + j)
    y0 = y_wall - clear if swing == "north" else y_wall + t
    box(sheet, x0 + j, y0, clear, clear, DOOR_STENCIL[(swing, hinge)] + SWING)


WINDOW = "shape=mxgraph.floorplan.window;html=1;fillColor=#FFFFFF;strokeColor=#262626;"
SLIDER = "shape=mxgraph.floorplan.doorSlidingGlass;html=1;fillColor=#FFFFFF;strokeColor=#262626;"


def _in_vertical_wall(sheet: Sheet, style: str, x_wall: float, y0: float, y1: float) -> str:
    """Place a wall-mounted stencil turned into a vertical wall run.

    Rotation keeps the bounding box centre, so the unrotated box is laid out with
    its width and height swapped about that same centre.

    Example:
        >>> _ = _in_vertical_wall(new_sheet(), WINDOW, 0, 0, 100)
    """
    t = sheet.wall
    length = y1 - y0
    cx, cy = x_wall + t / 2, y0 + length / 2
    return box(sheet, cx - length / 2, cy - t / 2, length, t, style + "rotation=90;")


def window_h(sheet: Sheet, x0: float, x1: float, y_wall: float) -> str:
    """Draw a window in a horizontal wall run.

    Example:
        >>> _ = window_h(new_sheet(), 0, 50, 0)
    """
    return box(sheet, x0, y_wall, x1 - x0, sheet.wall, WINDOW)


def window_v(sheet: Sheet, y0: float, y1: float, x_wall: float) -> str:
    """Draw a window in a vertical wall run.

    Example:
        >>> _ = window_v(new_sheet(), 0, 50, 0)
    """
    return _in_vertical_wall(sheet, WINDOW, x_wall, y0, y1)


def sliding_door_h(sheet: Sheet, x0: float, x1: float, y_wall: float) -> str:
    """Draw a sliding glass door in a horizontal wall run.

    Example:
        >>> _ = sliding_door_h(new_sheet(), 0, 200, 0)
    """
    return box(sheet, x0, y_wall, x1 - x0, sheet.wall, SLIDER)


def sliding_door_v(sheet: Sheet, y0: float, y1: float, x_wall: float) -> str:
    """Draw a sliding glass door in a vertical wall run.

    Example:
        >>> _ = sliding_door_v(new_sheet(), 0, 200, 0)
    """
    return _in_vertical_wall(sheet, SLIDER, x_wall, y0, y1)


def sliding_v(sheet: Sheet, x: float, y0: float, y1: float, depth: float) -> None:
    """Draw two overlapping sliding panels on a vertical face, as for a wardrobe.

    Example:
        >>> sliding_v(new_sheet(), 0, 0, 200, 8.5)
    """
    half = (y1 - y0) / 2
    box(sheet, x + depth / 2, y0, depth / 2, half + 10, PANEL_FRONT)
    box(sheet, x, y0 + half - 10, depth / 2, half + 10, PANEL_BACK)


def dim(
    sheet: Sheet,
    a: float,
    b: float,
    at: float,
    horiz: bool,
    text: str,
    wfrom: float,
    colour: str = SURVEYED,
    witness: bool = True,
) -> None:
    """Draw one dimension of a chain, between centimetre positions a and b.

    `at` is the page coordinate of the dimension line itself. `wfrom` is the
    centimetre coordinate of the face the witness lines run back to.

    Example:
        >>> dim(new_sheet(), 0, 100, 60, True, "100", wfrom=0)
    """
    ox, oy = sheet.origin
    style = f"endArrow=classic;startArrow=classic;html=1;rounded=0;strokeColor={colour};endSize=4;startSize=4;"
    if horiz:
        page_line(sheet, ox + u(sheet, a), at, ox + u(sheet, b), at, style)
        mid = (ox + u(sheet, a) + ox + u(sheet, b)) / 2
        page_box(
            sheet, mid - 30, at - 8, 60, 16, f"{TEXT}fontSize=9;fontColor={colour};labelBackgroundColor=#FFFFFF;", text
        )
        if witness:
            back = 8 if at < oy + u(sheet, wfrom) else -8
            for pos in (a, b):
                page_line(sheet, ox + u(sheet, pos), oy + u(sheet, wfrom), ox + u(sheet, pos), at + back, WITNESS)
    else:
        page_line(sheet, at, oy + u(sheet, a), at, oy + u(sheet, b), style)
        mid = (oy + u(sheet, a) + oy + u(sheet, b)) / 2
        page_box(
            sheet, at - 30, mid - 8, 60, 16, f"{TEXT}fontSize=9;fontColor={colour};labelBackgroundColor=#FFFFFF;", text
        )
        if witness:
            back = 8 if at < ox + u(sheet, wfrom) else -8
            for pos in (a, b):
                page_line(sheet, ox + u(sheet, wfrom), oy + u(sheet, pos), at + back, oy + u(sheet, pos), WITNESS)


def chain(
    sheet: Sheet,
    start: float,
    runs: list[tuple[float, str]],
    at: float,
    horiz: bool,
    wfrom: float,
    colour: str = SURVEYED,
) -> float:
    """Draw a whole dimension chain from `start`, returning where it ends.

    Compare the return value against the surveyed overall: equal means the chain
    closes.

    Example:
        >>> chain(new_sheet(), 0, [(60, "60"), (40, "40")], 60, True, wfrom=0)
        100
    """
    pos = start
    for length, text in runs:
        dim(sheet, pos, pos + length, at, horiz, text, wfrom, colour)
        pos += length
    return pos


def title_block(
    sheet: Sheet,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    subtitles: list[str],
    notes: list[str],
) -> None:
    """Draw the title block, with notes laid out in two columns.

    Example:
        >>> title_block(new_sheet(), 0, 0, 800, 200, "PLAN", ["1:25"], ["1. a", "2. b"])
    """
    page_box(sheet, x, y, w, h, "rounded=0;html=1;fillColor=none;strokeColor=#262626;")
    page_box(sheet, x + 16, y + 12, w - 32, 26, f"{TEXT}align=left;fontSize=16;fontStyle=1;", title)
    for k, sub in enumerate(subtitles):
        page_box(sheet, x + 16, y + 40 + k * 20, w - 32, 18, f"{TEXT}align=left;fontSize=10;fontColor=#595959;", sub)
    page_line(sheet, x, y + 86, x + w, y + 86, HAIRLINE)
    half = (len(notes) + 1) // 2
    cols = ["<b>NOTES</b><br>" + "<br>".join(notes[:half]), "<br>" + "<br>".join(notes[half:])]
    for k, col in enumerate(cols):
        page_box(
            sheet,
            x + 16 + k * (w / 2),
            y + 92,
            w / 2 - 32,
            h - 100,
            f"{TEXT}align=left;verticalAlign=top;fontSize=9;fontColor=#404040;whiteSpace=wrap;spacing=0;",
            col,
        )


def scale_bar(sheet: Sheet, x: float, y: float, step: float = 50.0, steps: int = 4) -> None:
    """Draw a chequered scale bar in page units, labelled in centimetres.

    Example:
        >>> scale_bar(new_sheet(), 0, 0)
    """
    page_box(sheet, x, y - 18, 300, 14, f"{TEXT}align=left;fontSize=9;fontColor=#404040;", "SCALE BAR (cm)")
    for k in range(steps):
        fill = "#262626" if k % 2 == 0 else "#FFFFFF"
        page_box(
            sheet,
            x + u(sheet, step * k),
            y,
            u(sheet, step),
            10,
            f"rounded=0;html=1;fillColor={fill};strokeColor=#262626;",
        )
    for k in range(steps + 1):
        page_box(
            sheet, x + u(sheet, step * k) - 24, y + 12, 48, 14, f"{TEXT}fontSize=9;fontColor=#404040;", f"{step * k:g}"
        )


def save(sheet: Sheet, path: str, name: str) -> str:
    """Write the sheet as a `.drawio` file and return the path.

    Example:
        >>> _ = save(new_sheet(), "/tmp/p.drawio", "Plan")
    """
    w, h = sheet.page
    xml = (
        '<mxfile host="Claude Code">'
        f'<diagram name="{_esc(name)}" id="{_esc(name)}">'
        '<mxGraphModel dx="1400" dy="900" grid="1" gridSize="10" guides="1" tooltips="1" '
        'connect="1" arrows="1" fold="1" page="1" pageScale="1" '
        f'pageWidth="{w:g}" pageHeight="{h:g}" math="0" shadow="0">'
        '<root><mxCell id="0"/><mxCell id="1" parent="0"/>'
        + "".join(sheet.cells)
        + "</root></mxGraphModel></diagram></mxfile>"
    )
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(xml)
    return path


def measure(svg_path: str, scale: int = 25, wall_cm: float = 10.0) -> tuple[float, float]:
    """Measure an exported SVG's wall poché back to internal centimetres.

    Feed this the SVG, never the `.drawio`: group offsets and rotations are only
    resolved in the export. Compare the result against the surveyed overall.

    This spans all the poché on the sheet, so on a composite of several rooms it
    returns the whole footprint less two wall thicknesses, which is nobody's room.
    Verify a composite against its single-room sheets and its overall arithmetic.

    Example:
        >>> measure  # doctest: +ELLIPSIS
        <function measure at ...>
    """
    with open(svg_path, encoding="utf-8") as fh:
        text = fh.read()
    rects = []
    for m in re.finditer(r"<rect\s([^>]*?)/>", text):
        a = dict(re.findall(r'(\w[\w-]*)="([^"]*)"', m.group(1)))
        if a.get("fill", "").lower() != "#595959":
            continue
        x, y, w, h = (float(a["x"]), float(a["y"]), float(a["width"]), float(a["height"]))
        rot = re.search(r"rotate\(([-\d.]+)", a.get("transform", ""))
        if rot and abs(abs(float(rot.group(1))) - 90) < 1:
            cx, cy = x + w / 2, y + h / 2
            x, y, w, h = cx - h / 2, cy - w / 2, h, w
        rects.append((x, y, w, h))
    if not rects:
        raise ValueError(f"no wall poché found in {svg_path}")
    per_cm = 1 / (scale * CM_PER_UNIT)
    span_x = max(r[0] + r[2] for r in rects) - min(r[0] for r in rects)
    span_y = max(r[1] + r[3] for r in rects) - min(r[1] for r in rects)
    return (span_x / per_cm - 2 * wall_cm, span_y / per_cm - 2 * wall_cm)


# Canonical furniture and fixture footprints in centimetres, each mapped to the
# draw.io Floorplans stencil that draws it. Sizes follow standard metric joinery
# and sanitaryware. A None stencil is drawn as a plain labelled rectangle.
STENCILS: dict[str, tuple[str | None, float, float]] = {
    # bedroom
    "Bed single": ("bed_single", 90.0, 200.0),
    "Bed double": ("bed_double", 140.0, 200.0),
    "Bed king": ("bed_double", 180.0, 200.0),
    "Dresser": ("dresser", 100.0, 50.0),
    "Bookcase": ("bookcase", 80.0, 30.0),
    "Wardrobe 100": (None, 100.0, 60.0),
    "Wardrobe 150": (None, 150.0, 60.0),
    # living
    "Sofa 2 seat": ("sofa", 160.0, 90.0),
    "Sofa 3 seat": ("couch", 210.0, 90.0),
    "Armchair": ("chair", 45.0, 45.0),
    "Dining table 4": ("table_4", 120.0, 80.0),
    "Dining table 6": ("table_2", 160.0, 90.0),
    "Coffee table": ("table", 90.0, 50.0),
    "TV": ("flat_tv", 120.0, 10.0),
    "Plant": ("plant", 40.0, 40.0),
    "Fireplace": ("fireplace", 120.0, 30.0),
    # study
    "Desk": (None, 140.0, 70.0),
    "Desk corner": ("desk_corner", 160.0, 160.0),
    "Office chair": ("office_chair", 60.0, 60.0),
    "Laptop": ("laptop", 35.0, 25.0),
    # bathroom
    "Toilet": ("toilet", 40.0, 70.0),
    "Basin": ("sink_1", 55.0, 45.0),
    "Basin double": ("sink_double", 120.0, 45.0),
    "Bathtub": ("bathtub", 170.0, 75.0),
    "Shower": ("shower", 90.0, 90.0),
    # kitchen and laundry
    "Refrigerator": ("refrigerator", 60.0, 65.0),
    "Cooktop": ("range_1", 60.0, 60.0),
    "Kitchen sink": ("sink_2", 80.0, 60.0),
    "Washing machine": ("washing_machine", 60.0, 60.0),
    "Dryer": ("drying_machine", 60.0, 60.0),
}


def stencil_style(name: str) -> str:
    """Return the style string for a named entry in STENCILS.

    Example:
        >>> stencil_style("Toilet").startswith("shape=mxgraph.floorplan.toilet")
        True
    """
    shape = STENCILS[name][0]
    skin = "fillColor=#F2F2F2;strokeColor=#808080;"
    if shape is None:
        return FURN
    return f"shape=mxgraph.floorplan.{shape};html=1;{skin}"


def stencil(sheet: Sheet, name: str, x: float, y: float, rotate: int = 0, label: str = "") -> str:
    """Place a catalogue item at its canonical size, in centimetres.

    `rotate` turns the footprint in 90 degree steps; its width and depth swap for
    90 and 270 so the drawn footprint stays true.

    Example:
        >>> _ = stencil(new_sheet(), "Bathtub", 0, 0)
    """
    _, w, d = STENCILS[name]
    if rotate % 180:
        w, d = d, w
    style = stencil_style(name) + (f"rotation={rotate};" if rotate else "")
    if STENCILS[name][0] is None:
        return (
            wardrobe(sheet, x, y, w, d, label or name)
            if "Wardrobe" in name
            else box(sheet, x, y, w, d, style, label or f"{name}<br>{w:g} × {d:g}")
        )
    return box(sheet, x, y, w, d, style, label)


def wardrobe(sheet: Sheet, x: float, y: float, w: float, d: float, label: str = "") -> str:
    """Draw a wardrobe as a carcass with two sliding panels on its front face.

    draw.io's Floorplans set has no wardrobe, so this is drawn from primitives.
    The front face is the south side; rotate the result to face another way.

    Example:
        >>> _ = wardrobe(new_sheet(), 0, 0, 100, 60)
    """
    door = 8.5
    carcass = box(sheet, x, y, w, d - door, FURN, label or f"Wardrobe<br>{w:g} × {d:g}")
    half = w / 2
    box(sheet, x, y + d - door, half + 5, door / 2, PANEL_BACK)
    box(sheet, x + half - 5, y + d - door / 2, half + 5, door / 2, PANEL_FRONT)
    return carcass
