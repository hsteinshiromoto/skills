---
name: drawio-floorplan
description: Architectural floor plans, drawn to scale in draw.io. Use whenever a floor plan is created, whenever an existing plan or survey sketch is updated, refined or re-scaled, whenever several room plans are composed into one sheet, or whenever dimensions must be read out of a .drawio or .svg sheet. Covers rooms, walls, doors, windows and furniture layouts, design checks against a brief, locked edits, and export to PDF, PNG, DXF and GLB (3D).
---

# draw.io floor plans

A **survey** is a sketch carrying real measurements. It is almost never to scale: the numbers are true, the geometry is decoration. One survey routinely draws the same centimetre at three different pixel sizes. Turn it into a plan where every drawn length is its real length.

A **chain** is a run of dimensions along one side. It **closes** when its segments sum to that side's surveyed overall. A chain that closes is your proof you read the survey correctly; nothing else is. Closing the chains is the work, and everything downstream is bookkeeping.

Helpers live in `scripts/`. All of them use only the Python standard library.

- `floorplan.py` draws the sheet.
- `plan.py` reads a sheet back and checks it: design checks, the brief with its keeps, and locks.
- `finish.py` proposes furniture repairs, furnishes empty rooms and adds the sheet items that are missing.
- `export.py` writes SVG, PNG and PDF through draw.io, and writes DXF and GLB itself.

Read [`REFERENCE.md`](REFERENCE.md) for extracting an embedded model, verifying a stencil, the brief format, the finding codes and the CLI invocations.

## 1. Read the survey

Extract the model and pair every dimension label with the edge it measures. Resolve what each one spans in the drawing: a wall run, a door assembly, a window, a clearance between two objects.

Enumerate the sketch's contents before reading any of its dimensions, and enumerate without a filter. Count the shapes, the stencils and the groups, then decide what to draw. Doors are the usual casualty: they carry no dimension and often no value, and they sit inside groups, so a scan of labelled cells never sees them. A coordinate filter meant to skip a finished room will drop whatever else happens to fall inside it.

Done when every label in the file sits in a table beside the span it measures, in centimetres.

## 2. Test the scale

Divide each dimension edge's pixel length by its label. Report the spread.

Done when you can state the ratio range and therefore whether the sheet is to scale.

## 3. Close the chains

Walk each side as a chain and sum it against that side's overall. Do the same for depth. Derived quantities fall out of the arithmetic: a corridor depth nobody measured is the overall minus the part that was.

Treat a chain that closes to within a rounding difference as closed, and say what the difference is. Treat a chain that misses by more as open, and carry the gap into step 4 by name.

Done when every side either closes or has its gap stated in centimetres.

## 4. Ask about the gaps

For each open gap, work out whether two readings of it produce materially different drawings. Where they do, ask with AskUserQuestion, offering the readings as options and naming what each does to the outline. Where a convention from a neighbouring sheet settles it, propose that and say so.

Two gaps recur. A door figure is either the assembly outside-to-outside or the clear opening, and the two differ by twice the jamb. An undimensioned run can often be derived from the chain that contains it once everything else in that chain is known.

Where a sketch is not to scale, two rooms appearing to line up is a drawing accident until somebody measures it. Treat an apparent alignment as a gap and ask, however deliberate it looks.

A sheet is often only partly surveyed. Draw to scale what closes, outline the rest as not surveyed with its known sizes in a note, and end with the list of runs still to be measured. Deriving those gaps instead puts figures on the drawing that nobody can tell from measured ones once the note is forgotten.

Write a brief in `brief.json` beside the generator. Give each room its surveyed internal `width` and `depth`. These are keeps: every later edit must hold them. Add each requirement from the user as a band, for example `min_area_m2` or `windows`. REFERENCE.md gives the format.

Done when every number you are about to draw is either surveyed, derived from a chain that closes, or confirmed by the user, and the brief holds each closed overall.

## 5. Draw it

Write a generator that imports `scripts/floorplan.py` and states the geometry as named constants in centimetres, so the numbers read back against the survey. Build walls, doors, windows, joinery, furniture, dimension chains, the title block and a scale bar.

Furniture and fixtures come from the catalogue, not from rectangles you invent. `STENCILS` in `scripts/floorplan.py` maps each item to the draw.io Floorplans stencil that draws it, at its standard metric footprint, so `stencil(sheet, "Bathtub", x, y)` places a real bathtub at 170 × 75 cm. Reach for a plain rectangle only when the survey gives a size the catalogue has no entry for, and when you do, label it with that size.

`scripts/make_library.py` builds the same catalogue into a draw.io shape library, for dragging shapes onto a sheet by hand.

Hold these conventions:

- Internal faces carry the surveyed dimensions. Wall thickness is usually an assumption, so draw it outward from the internal face and the survey stays exact.
- Blue is surveyed, orange is assumed. Every orange figure earns a numbered note saying what was not measured.
- Notes also carry each conflict the survey left behind, and anything the true sizes expose, such as joinery that overruns the opening it sits beside.
- Furniture positions along a wall are usually unmeasured. Anchor them to something, dimension the anchor in orange, and note it.
- A label sits at the centre of its shape, so anything drawn on top of that shape hides it. Where a stencil sits on a labelled rectangle, as a computer does on a desk, align the label to an edge and confirm it in the render. Every size already on the sheet stays on the sheet.
- Carry the names the survey uses. Renaming a space loses the only record of what the person who measured it calls that room.
- Tag each room with `room()`, by its internal faces. Use the name from the survey. Give its `use`, for example "bedroom", because the checks and `furnish()` read it. Call `room()` before you draw the furniture, so the tag stays under it.
- Give a `name` to each door, window and piece that the user can refer to. A named element keeps the same id in every version, so a lock can hold it.

When the user asks for a furniture layout, call `finish.furnish(sheet, room, use)` for each empty room. It draws a standard set of pieces in orange, because nobody surveyed them. Add a note that says that the orange furniture is proposed. Read the list that it returns: it names each room where the pieces do not fit.

End the generator with `finish.finish(sheet, title, subtitles, notes)`. It adds the room schedule, the title block and the scale bar, but only those that the sheet does not have yet.

Done when the script runs and the render shows no element overlapping another it should not.

## 6. Verify

**Run the design checks.** Run `plan.py lint` on the saved sheet with `--brief brief.json`. It finds these faults:

- Openings that no wall meets, and door swings that clash.
- Rooms that no path from an entrance reaches, and bedrooms or living rooms with no window.
- Pieces in a wall, in a door swing, on another piece, or outside their room.
- Gaps too wide to touch and too narrow to walk through (60 cm by default).
- Rooms that break the brief. `W_KEEP_VIOLATED` gives the residual in centimetres.

Each finding gives an exact fix. For a piece of furniture, run `finish.py repair` and copy the proposed position into the generator. For a broken keep, change the geometry back. Change a keep only when the survey changed. The checks do not replace the render: they read the model, not what the stencils draw.

Call `measure()` on the exported SVG and compare it to the surveyed overall. This reads the wall poché back out of the render, so it tests the drawing rather than your intent.

**Check that everything connects.** A wall that stops short of the wall it should meet, or a door sitting clear of its opening, is invisible in the numbers and obvious to anyone looking at the sheet. Walk every junction: each wall run ends on another wall, each door and window sits inside a wall, and no room is left open on a side the survey closes. Where a run's length is computed, compute it from the thing it must meet rather than from its own extent, so the join cannot drift.

Doors are the common offender, because a stencil's leaf is not always on the edge of its box. Find the leaf by geometry once per orientation, the way the swing and hinge were established, and place the box from that rather than from where it looks right.

**Count your output against the survey's contents.** End the generator with a check that every named shape and every door in the sketch appears in what it produced, and let it fail rather than ship something incomplete. Count door assemblies, not stencil names: a hinged door is `doorRight` or `doorLeft` depending on the jamb it hangs from.

Done when the internal envelope equals the survey, the furniture footprints equal their labels, every junction closes, the coverage check passes, and `plan.py lint --brief` shows no error. Name each warning that stays, and say why you accept it.

## 7. Ship

Export one editable SVG per room with `-e`, which embeds the whole model in the file's `content` attribute. draw.io opens and edits that SVG directly and keeps the embed on save.

Ship the SVG alone. A `.drawio` beside it is a second copy of one model, and the two drift the moment someone edits only one.

Export other formats only when the user asks for them. Use `export.py`. Make PDF and PNG from the `.drawio` that the generator writes. Make DXF and GLB from the shipped SVG, so they include edits that a person made in draw.io. All of them are copies, so make them again after each change, and do not edit them.

- **PDF** for print. Check the printed scale bar with a ruler before anyone measures off the paper.
- **PNG** for a message or a document.
- **DXF** for CAD or for Blender. Units are millimetres.
- **GLB** for a 3D view, for example a Home Assistant 3D floor plan card. Give `--height` the surveyed ceiling height. If nobody measured it, ask. Do not use the 240 cm default as a fact.

Done when the SVG carries the model, and the room has exactly one file.

## 8. Compose, once several rooms exist

Two finished sheets can be joined into one. Run this only when each room already passes step 6 on its own, because a composite inherits every error in its parts and hides them behind a bigger drawing.

**Join on a feature both surveys describe, never on where the rooms look like they sit.** A door between two rooms appears on both sheets, each in its own coordinates, and matching it fixes the offset exactly. Take one room's coordinates as master and compute the other's offset from that shared feature: the x offset from the feature's position in each sheet, the y offset from the wall they share, remembering that one wall is one thickness and not two.

Draw the other room through `at(sheet, dx, dy)`, which returns a view of the master with a shifted centimetre origin. The view shares the master's cell list, so everything drawn through it lands on the one sheet, every helper takes it in that room's own coordinates, and `save()` still takes the master.

Hold these as well:

- **Each shared element is drawn once.** The wall between two rooms belongs to both surveys and goes on the sheet a single time, as does the door through it. Drawing it twice doubles the poché and corrupts any measurement taken off the render.
- **A room nobody surveyed is not drawn.** Mark the way through to it and leave it empty. A composite that invents geometry asserts something no one measured.
- **Overall dimensions only.** Each room's own sheet already carries its chains; repeating them here makes the sheet unreadable. Give each room its name, its internal size and its area.
- **Re-check the page.** A composite is a different shape from its parts and usually wants a different sheet, often the same scale turned portrait. Door swings project their own clear width beyond the wall, so add those to the extent before choosing.

A correct join predicts something nobody measured. Where an unmeasured edge of one room lands against a surveyed feature of the other, the two surveys agree independently, and that agreement is the proof the offsets are right. State the residual in centimetres.

Done when the join rests on a shared feature, every shared element appears once, and you have stated either the independent agreement the join produced or that it produced none.

## 9. Edit a plan that exists

1. Get the shipped version from git with `git show HEAD:<path>` into a temporary file.
2. List the named elements that the request does not mention. These are the locks.
3. Change the fewest constants that the request needs. Do not draw the plan again from the start.
4. Run the generator. Then run `plan.py impact OLD NEW --lock <names>`.
5. Run step 6 on the new sheet.

`E_LOCKED_ELEMENT_CHANGED` means that the edit moved something that it must not move. Change the edit, not the lock. `E_LOCK_UNNAMED` means that no element has that name. Name the element, or lock a different name. Each `I_CHANGED` line says what the edit moved. Compare those lines with the request, and tell the user about each change that the request did not ask for.

Done when no lock fails, every `I_CHANGED` line follows from the request, and step 6 passes.
