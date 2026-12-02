# draw.io mechanics

The parts of draw.io that bite when a drawing has to be dimensionally exact. Conventions and style strings live in `scripts/floorplan.py`; this file covers what the script cannot encode.

## Getting the model out of a file

A `.drawio` is the model already. An SVG exported with `-e` carries the same model, HTML-escaped, in the root `<svg>` tag's `content` attribute:

```python
import html, re
s = open(path, encoding="utf-8").read()
tag = s[s.find("<svg"):s.find(">", s.find("<svg")) + 1]
model = html.unescape(re.search(r'content="([^"]*)"', tag).group(1))
```

An editable SVG and its `.drawio` can disagree. Check both before trusting either, and check `git log` too: a person editing in the draw.io app changes the SVG alone.

## The export is ground truth, not the model

Coordinates in the model are relative to a cell's parent, so anything inside a group is offset by that group, and groups nest. Rotation is worse: draw.io emits the untransformed geometry and a sibling `transform="rotate(deg,cx,cy)"`, so a rotated wall's `width` and `height` describe the shape before it was turned.

Export to SVG and read that instead. Apply any `rotate()` you find before using a rectangle's numbers:

```python
rot = re.search(r"rotate\(([-\d.]+)", attrs)
if rot and abs(abs(float(rot.group(1))) - 90) < 1:
    cx, cy = x + w / 2, y + h / 2
    x, y, w, h = cx - h / 2, cy - w / 2, h, w
```

`measure()` in `scripts/floorplan.py` already does this for wall poché.

## Verifying a stencil before relying on it

`flipH` and `flipV` are ignored by the `mxgraph.floorplan.door*` stencils. `rotation` works. Assume nothing else about any stencil: when you need an orientation that is not already in `DOOR_STENCIL`, build a probe sheet holding each candidate, export it, and find the hinge by geometry.

A door path is `M A C … B L C`. The straight tail is the open leaf, and the hinge is the endpoint equidistant from both arc ends. Transform the three points first, then compare against the cell's own box to read which jamb the hinge landed on.

## Scale

One draw.io unit is 1/96 inch at 100%, so `2.54 / 96` cm. At 1:N, one real centimetre is `1 / (N * 2.54 / 96)` units. At 1:25 that is 1.511811, which is what `u()` computes.

1:25 on A3 suits a single room. Check that the plan plus its dimension chains plus every door swing fits the page before committing to a scale: a swing projects its own clear width beyond the wall, which is what usually overflows the sheet.

## Labels

With `html=1`, a `\n` in a label renders as a space. Use `<br>`. For a block of text set `whiteSpace=wrap` as well, or long lines run past the shape and off the page.

Rotated text rotates about the shape's centre, so position the unrotated box centred where the final text should sit.

## CLI

```sh
# editable SVG for shipping: embeds the model, skips ~520 KB of base64 fonts
drawio -x -f svg -e --embed-svg-fonts false --size page -o out.svg in.drawio

# PNG for looking at while iterating
drawio -x -f png -s 2 --size page -o out.png in.drawio

# PDF for print
drawio -x -f pdf --size page -o out.pdf in.drawio
```

`scripts/export.py` runs the same three commands: `export.py svg|png|pdf in.drawio out`. It finds the binary in `DRAWIO_BIN`, then on the `PATH`, then in `/Applications/draw.io.app/Contents/MacOS/draw.io`. On macOS, call the binary inside the app bundle. A copy or a link outside the bundle fails with "Unable to find helper app".

The other scripts:

```sh
python3 scripts/plan.py lint plan.svg --brief brief.json   # add --strict to fail on warnings
python3 scripts/plan.py impact old.svg new.svg --lock "Bedroom,Hall"
python3 scripts/plan.py schedule plan.svg
python3 scripts/finish.py repair plan.svg
python3 scripts/export.py dxf plan.svg plan.dxf
python3 scripts/export.py glb plan.svg plan.glb --height 270
```

Each script reads a `.drawio` file or an editable SVG. Give `--scale` and `--wall` when the sheet is not 1:25 with 10 cm walls. The exit status is 0 when the result is clean, 2 when there is an error (or any warning with `--strict`), and 1 when a file cannot be read.

`plan.read()` uses the default sheet origin. A sheet drawn from that origin reads back in the generator's own centimetres. A sheet with another origin reads back shifted by a constant. The checks do not change, but `repair()` positions change by the same shift.

## Room tags and names

`room()` draws a cell with the style key `room=1`, and `use=<use>` when a use is given. The cell has no fill and no outline. Only its label shows: the name, the internal size and the area.

A named element has the cell id `n:<name>`. Every other cell has a counted id (`c1`, `c2`, …), and that id changes when a cell is added before it. So `plan.impact()` compares named elements only. A name must be unique on the sheet. A second use of a name raises `ValueError`.

## Brief format

The brief is plain JSON beside the generator:

```json
{
  "rooms": {
    "Bedroom 1": {"width": 300, "depth": 360, "windows": 1},
    "Hall": {"min_area_m2": 4.0}
  },
  "count": 5,
  "total_area_m2": [55, 70],
  "connected": [["Hall", "Bedroom 1"]],
  "tolerance": 0.5
}
```

| Key | Meaning |
|---|---|
| `width`, `depth` | Keeps. The exact internal size in cm, along x and along y. |
| `min_width`, `max_width`, `min_depth`, `max_depth` | Size bands in cm. |
| `min_area_m2`, `max_area_m2` | Area band of the internal floor. |
| `windows` | The minimum number of windows and sliders in the room's walls. |
| `count` | The number of rooms. Give it only when the brief lists every room. |
| `total_area_m2` | `[min, max]` for the sum of the room areas. |
| `connected` | Pairs of rooms that must open into each other. |
| `tolerance` | The allowed difference for a keep, in cm. The default is 0.5. |

An unknown key in a room raises `ValueError`, so a typing error does not pass in silence.

## Finding codes

| Code | Meaning |
|---|---|
| `E_OPENING_OFF_WALL` | No wall meets one end of a door, window or slider. The fix gives the nearest wall face. |
| `W_DOOR_CLASH` | Two door swings overlap. |
| `W_NO_ENTRANCE` | No door has a room on one side only. |
| `W_UNREACHABLE` | No path from an entrance reaches the room. |
| `W_NO_WINDOW` | A room with use `bedroom` or `living` has no window or slider. |
| `W_OVERLAP` | A piece is in a wall, in a door swing, or on another piece. |
| `W_OUTSIDE_ROOM` | A piece is not inside one room. |
| `W_TIGHT_GAP` | A gap of more than 5 cm and less than the pass width (60 cm). |
| `W_KEEP_VIOLATED` | A room is not at its kept size. The message gives the signed residual. |
| `E_ROOM_MISSING`, `E_BRIEF_SIZE`, `E_BRIEF_AREA`, `E_BRIEF_WINDOWS`, `E_BRIEF_COUNT`, `E_BRIEF_TOTAL_AREA` | The plan breaks the brief. |
| `W_NOT_CONNECTED` | Two rooms that the brief connects do not open into each other. |
| `E_LOCKED_ELEMENT_CHANGED` | An edit moved, resized or removed a locked element. |
| `E_LOCK_UNNAMED` | No element has the locked name. |
| `I_CHANGED` | An unlocked named element changed. This is information only. |

How the checks decide:

- A door or a slider joins the rooms on the two sides of its band. Two rooms that touch along 20 cm or more, with no wall between them, are one open space. A door with a room on one side only is an entrance.
- A chair can sit at a table or a desk. A piece smaller than 0.2 m² can sit on a bigger piece, for example a laptop on a desk.
- The gap check skips chairs and pieces smaller than 0.2 m². It checks each piece against the nearest wall or piece on each side.

## Furnish rules

`finish.USES` lists the pieces for each use: bedroom, living, dining, study, bathroom, kitchen and laundry. Each piece has a placement rule:

- `wall`: the back of the piece is against a wall. A bed tries the middle of each wall first. Other pieces try the corners first.
- `centre`: the piece tries the middle of the room first.
- `opposite:<item>`: the piece goes on the wall that faces an earlier piece, centred on it. The TV faces the sofa.

Every piece stays clear of door swings, a 60 cm approach on the other side of each door, and both sides of each slider. A wardrobe, a bookcase and a refrigerator also stay 60 cm clear of each window. When a later piece does not fit, `furnish()` moves the earlier pieces and tries again.

## DXF and GLB

The DXF is AutoCAD R12, in millimetres, with y up. The sheet's y increases downwards, so the DXF inverts it. The layers are WALLS, DOORS, WINDOWS, FURNITURE and ROOMS. A door is its open leaf and a 90° arc. Text is ASCII, so the area shows as "m2".

The GLB is in metres with y up. The sheet's y becomes the model's z, so north is away from the viewer. These are the parts:

- Walls run the full ceiling height.
- A door or a slider leaves the wall open up to the head (210 cm). A window leaves it open from the sill (90 cm) to the head, with a glass pane.
- Each room gets a 2 cm floor slab.
- Each piece is a box with a typical height from `HEIGHTS` in `export.py`. A piece that sits fully on another piece stands on top of it.

Neither format is a construction drawing. Both show the plan as the sheet draws it.

`--size page` exports the sheet; omit it and the export crops to content, which silently drops a door swing that overhangs the page edge.

Rendering is the only way to confirm a sheet reads. Render it and look at it after every structural change.
