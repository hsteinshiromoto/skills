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
```

`--size page` exports the sheet; omit it and the export crops to content, which silently drops a door swing that overhangs the page edge.

Rendering is the only way to confirm a sheet reads. Render it and look at it after every structural change.
