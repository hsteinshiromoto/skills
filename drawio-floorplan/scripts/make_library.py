#!/usr/bin/env python3
"""Build a draw.io shape library, and a contact sheet, from the STENCILS catalogue.

The library wraps draw.io's own Floorplans stencils at true metric sizes, so a
shape dropped onto a 1:25 sheet arrives at its real footprint instead of an
arbitrary pixel size.

Usage:
    python3 make_library.py OUT.xml [CONTACT.drawio]
"""

from __future__ import annotations

import json
import sys

import floorplan as fp


def entry(sheet: fp.Sheet, name: str) -> dict[str, object]:
    """Build one library entry for a catalogue item.

    The model is emitted uncompressed; `<` and `>` are escaped when the JSON is
    placed inside the `<mxlibrary>` element, and `"` is escaped by json.dumps.

    Example:
        >>> entry(fp.new_sheet(), "Toilet")["title"]
        'Toilet'
    """
    shape, w_cm, d_cm = fp.STENCILS[name]
    w, h = fp.u(sheet, w_cm), fp.u(sheet, d_cm)
    scratch = fp.new_sheet(scale=sheet.scale, origin=(0.0, 0.0))
    fp.stencil(scratch, name, 0, 0)
    cells = "".join(scratch.cells)
    model = f'<mxGraphModel><root><mxCell id="0"/><mxCell id="1" parent="0"/>{cells}</root></mxGraphModel>'
    tags = "floorplan furniture" + ("" if shape else " custom")
    return {"xml": model, "w": round(w, 2), "h": round(h, 2), "title": f"{name} · {w_cm:g}×{d_cm:g} cm", "tags": tags}


def build_library(scale: int = 25) -> str:
    """Return the full `<mxlibrary>` document for the catalogue.

    Example:
        >>> build_library().startswith("<mxlibrary")
        True
    """
    sheet = fp.new_sheet(scale=scale)
    payload = json.dumps([entry(sheet, name) for name in fp.STENCILS], ensure_ascii=False)
    text = payload.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return f'<mxlibrary tags="floorplan furniture metric 1:{scale}">{text}</mxlibrary>'


def build_contact_sheet(scale: int = 25, cols: int = 6, pitch: float = 260.0) -> fp.Sheet:
    """Lay every catalogue item out on a grid, labelled, for visual checking.

    Example:
        >>> len(build_contact_sheet().cells) > 0
        True
    """
    sheet = fp.new_sheet(scale=scale, page=(2500.0, 2150.0), origin=(60.0, 70.0))
    for k, name in enumerate(fp.STENCILS):
        col, row = k % cols, k // cols
        x, y = col * pitch, row * pitch
        _, w_cm, d_cm = fp.STENCILS[name]
        fp.stencil(sheet, name, x + (pitch - 30 - w_cm) / 2, y)
        ox, oy = sheet.origin
        fp.page_box(
            sheet,
            ox + fp.u(sheet, x),
            oy + fp.u(sheet, y + pitch - 45),
            fp.u(sheet, pitch - 30),
            16,
            f"{fp.TEXT}fontSize=9;fontColor=#262626;fontStyle=1;",
            name,
        )
        fp.page_box(
            sheet,
            ox + fp.u(sheet, x),
            oy + fp.u(sheet, y + pitch - 45) + 14,
            fp.u(sheet, pitch - 30),
            14,
            f"{fp.TEXT}fontSize=8;fontColor=#808080;",
            f"{w_cm:g} × {d_cm:g} cm",
        )
    return sheet


def main() -> None:
    """Write the library, and the contact sheet when a second path is given.

    Example:
        >>> callable(main)
        True
    """
    out = sys.argv[1]
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(build_library())
    print(f"{out}: {len(fp.STENCILS)} shapes")
    if len(sys.argv) > 2:
        fp.save(build_contact_sheet(), sys.argv[2], "Furniture 1:25")
        print(f"{sys.argv[2]}: contact sheet")


if __name__ == "__main__":
    main()
