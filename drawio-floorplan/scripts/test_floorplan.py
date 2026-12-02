#!/usr/bin/env python3
"""Tests for the floor plan helpers, checks, automation and exports.

Run with `uv run python -m unittest discover drawio-floorplan/scripts`.
"""

from __future__ import annotations

import base64
import html
import importlib.util
import json
import os
import struct
import sys
import tempfile
import unittest
import urllib.parse
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import export
import finish
import floorplan as fp
import plan


def build(window: bool = True, door: bool = True, hall_depth: float = 150.0) -> fp.Sheet:
    """Build a bedroom over a hall, 300 cm wide, with 10 cm walls.

    Example:
        >>> len(build().cells) > 0
        True
    """
    s = fp.new_sheet()
    south = 370 + hall_depth
    fp.room(s, "Bedroom", 0, 0, 300, 360, use="bedroom")
    fp.room(s, "Hall", 0, 370, 300, hall_depth, use="hall")
    if window:
        fp.wall(s, -10, -10, 110, 10)
        fp.window_h(s, 100, 220, -10, name="W1")
        fp.wall(s, 220, -10, 90, 10)
    else:
        fp.wall(s, -10, -10, 320, 10)
    fp.wall(s, -10, 0, 10, south)
    fp.wall(s, 300, 0, 10, south)
    if door:
        fp.wall(s, 0, 360, 20, 10)
        fp.door_h(s, 20, 110, 360, swing="north", hinge="west", name="D1")
        fp.wall(s, 110, 360, 190, 10)
    else:
        fp.wall(s, 0, 360, 300, 10)
    fp.wall(s, -10, south, 210, 10)
    fp.door_h(s, 200, 290, south, swing="north", hinge="east", name="Entry")
    fp.wall(s, 290, south, 20, 10)
    return s


def furnished() -> fp.Sheet:
    """Return the test plan with a bed and a wardrobe that leave no faults.

    Example:
        >>> len(furnished().cells) > len(build().cells)
        True
    """
    s = build()
    fp.stencil(s, "Bed double", 80, 0, name="Bed")
    fp.stencil(s, "Wardrobe 150", 150, 300, name="Wardrobe")
    return s


def codes(findings: list[dict]) -> list[str]:
    """Return the codes of a list of findings.

    Example:
        >>> codes([{"code": "W_X"}])
        ['W_X']
    """
    return [f["code"] for f in findings]


class TestDrawing(unittest.TestCase):
    """Room tags and stable names."""

    def test_room_tag_carries_name_size_and_area(self) -> None:
        cell = next(c for c in build().cells if 'id="n:Bedroom"' in c)
        self.assertIn("300 × 360", cell)
        self.assertIn("10.80 m²", cell)

    def test_duplicate_name_raises(self) -> None:
        s = build()
        with self.assertRaises(ValueError):
            fp.room(s, "Hall", 0, 0, 10, 10)


class TestRead(unittest.TestCase):
    """Reading a plan from a sheet, a .drawio file and an SVG."""

    def test_items_are_in_sheet_centimetres(self) -> None:
        bed = next(i for i in plan.items(furnished()) if i.name == "Bed")
        self.assertEqual((bed.kind, bed.x, bed.y, bed.w, bed.h), ("furniture", 80, 0, 140, 200))

    def test_door_band_lies_in_its_wall(self) -> None:
        d1 = next(i for i in plan.items(build()) if i.name == "D1")
        self.assertEqual(d1.band, (20, 360, 90, 10))

    def test_drawio_svg_and_compressed_files_read_the_same(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = fp.save(furnished(), os.path.join(tmp, "p.drawio"), "Plan")
            with open(path, encoding="utf-8") as fh:
                model = fh.read()
            svg = os.path.join(tmp, "p.svg")
            with open(svg, "w", encoding="utf-8") as fh:
                fh.write(f'<svg xmlns="http://www.w3.org/2000/svg" content="{html.escape(model)}"></svg>')
            inner = model[model.find("<mxGraphModel") : model.find("</diagram>")]
            deflate = zlib.compressobj(9, zlib.DEFLATED, -15)
            packed = deflate.compress(urllib.parse.quote(inner).encode()) + deflate.flush()
            small = os.path.join(tmp, "c.drawio")
            with open(small, "w", encoding="utf-8") as fh:
                fh.write(f'<mxfile><diagram name="P" id="P">{base64.b64encode(packed).decode()}</diagram></mxfile>')
            counts = {len(plan.read(p)) for p in (path, svg, small)}
        self.assertEqual(counts, {len(plan.items(furnished()))})


class TestLint(unittest.TestCase):
    """Design checks."""

    def test_clean_plan_has_no_findings(self) -> None:
        self.assertEqual(plan.lint(plan.items(furnished())), [])

    def test_window_off_wall_gets_exact_fix(self) -> None:
        s = fp.new_sheet()
        fp.room(s, "Box", 0, 0, 300, 200)
        fp.wall(s, -10, -10, 110, 10)
        fp.window_h(s, 100, 215, -10, name="W1")
        fp.wall(s, 220, -10, 90, 10)
        found = [f for f in plan.lint(plan.items(s)) if f["code"] == "E_OPENING_OFF_WALL"]
        self.assertEqual(len(found), 1)
        self.assertIn("215", found[0]["fix"])
        self.assertIn("220", found[0]["fix"])

    def test_room_behind_a_solid_wall_is_unreachable(self) -> None:
        found = [f for f in plan.lint(plan.items(build(door=False))) if f["code"] == "W_UNREACHABLE"]
        self.assertEqual([f["element"] for f in found], ["Bedroom"])

    def test_furniture_in_a_door_swing_is_flagged(self) -> None:
        s = furnished()
        fp.stencil(s, "Armchair", 40, 300, name="Chair")
        self.assertIn("W_OVERLAP", codes(plan.lint(plan.items(s))))

    def test_tight_gap_between_two_pieces_is_flagged(self) -> None:
        s = furnished()
        fp.stencil(s, "Dresser", 120, 240, name="Dresser")
        found = [f for f in plan.lint(plan.items(s)) if f["code"] == "W_TIGHT_GAP"]
        self.assertTrue(any("Bed" in f["message"] and "Dresser" in f["message"] for f in found))

    def test_bedroom_without_window_is_flagged(self) -> None:
        found = [f for f in plan.lint(plan.items(build(window=False))) if f["code"] == "W_NO_WINDOW"]
        self.assertEqual([f["element"] for f in found], ["Bedroom"])


class TestBrief(unittest.TestCase):
    """Brief checks and keeps."""

    def test_brief_reports_keeps_bands_and_missing_rooms(self) -> None:
        brief = {
            "rooms": {
                "Bedroom": {"width": 300, "depth": 362, "windows": 1},
                "Hall": {"min_area_m2": 5, "windows": 1},
                "Kitchen": {},
            },
            "count": 3,
            "total_area_m2": [15, 20],
            "connected": [["Bedroom", "Hall"]],
        }
        found = plan.check_brief(plan.items(build()), brief)
        self.assertEqual(
            sorted(codes(found)),
            ["E_BRIEF_AREA", "E_BRIEF_COUNT", "E_BRIEF_WINDOWS", "E_ROOM_MISSING", "W_KEEP_VIOLATED"],
        )
        keep = next(f for f in found if f["code"] == "W_KEEP_VIOLATED")
        self.assertIn("-2.0", keep["message"])

    def test_matching_brief_is_clean(self) -> None:
        brief = {"rooms": {"Bedroom": {"width": 300, "depth": 360}}, "connected": [["Bedroom", "Hall"]]}
        self.assertEqual(plan.check_brief(plan.items(build()), brief), [])


class TestImpact(unittest.TestCase):
    """Locks on named elements."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.old = fp.save(build(), os.path.join(self.tmp.name, "old.drawio"), "Plan")
        self.new = fp.save(build(hall_depth=180), os.path.join(self.tmp.name, "new.drawio"), "Plan")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_unlocked_change_is_reported_but_passes(self) -> None:
        found = plan.impact(plan.read(self.old), plan.read(self.new), lock=["Bedroom"])
        self.assertNotIn("E_LOCKED_ELEMENT_CHANGED", codes(found))
        self.assertIn("Hall", [f["element"] for f in found])

    def test_locked_change_fails(self) -> None:
        found = plan.impact(plan.read(self.old), plan.read(self.new), lock=["Hall"])
        self.assertIn("E_LOCKED_ELEMENT_CHANGED", codes(found))

    def test_lock_on_an_unknown_name_fails(self) -> None:
        found = plan.impact(plan.read(self.old), plan.read(self.new), lock=["Kitchen"])
        self.assertIn("E_LOCK_UNNAMED", codes(found))


class TestSchedule(unittest.TestCase):
    """Room schedule."""

    def test_schedule_lists_internal_sizes_and_areas(self) -> None:
        self.assertEqual(
            plan.schedule(plan.items(build())),
            [("Bedroom", 300.0, 360.0, 10.8), ("Hall", 300.0, 150.0, 4.5)],
        )


class TestAutomation(unittest.TestCase):
    """Repair, furnish and finish."""

    def test_repair_moves_a_piece_clear_of_the_swing(self) -> None:
        s = furnished()
        fp.stencil(s, "Armchair", 40, 300, name="Chair")
        moves = finish.repair(plan.items(s))
        chair = next(m for m in moves if m["name"] == "Chair")
        fixed = furnished()
        fp.stencil(fixed, "Armchair", chair["to"][0], chair["to"][1], name="Chair")
        self.assertEqual(plan.lint(plan.items(fixed)), [])

    def test_furnish_places_proposed_pieces_without_faults(self) -> None:
        s = build()
        unresolved = finish.furnish(s, "Bedroom", "bedroom")
        self.assertEqual(unresolved, [])
        names = [i.name for i in plan.items(s) if i.kind == "furniture"]
        self.assertIn("Bed double (Bedroom)", names)
        self.assertTrue(any(fp.ASSUMED in c for c in s.cells if 'id="n:Bed double (Bedroom)"' in c))
        self.assertEqual(plan.lint(plan.items(s)), [])

    def test_furnish_leaves_a_furnished_room_alone(self) -> None:
        s = furnished()
        before = len(s.cells)
        self.assertTrue(finish.furnish(s, "Bedroom", "bedroom"))
        self.assertEqual(len(s.cells), before)

    def test_finish_adds_missing_sheet_items_once(self) -> None:
        s = furnished()
        added = finish.finish(s, "PLAN", ["1:25 on A3"], ["1. Test."])
        self.assertEqual(sorted(added), ["Room schedule", "Scale bar", "Title block"])
        self.assertEqual(finish.finish(s, "PLAN", [], []), [])


class TestExport(unittest.TestCase):
    """DXF and GLB exports."""

    @unittest.skipUnless(importlib.util.find_spec("ezdxf"), "ezdxf is not installed")
    def test_dxf_has_layers_in_millimetres(self) -> None:
        import ezdxf

        with tempfile.TemporaryDirectory() as tmp:
            path = export.to_dxf(plan.items(furnished()), os.path.join(tmp, "p.dxf"))
            doc = ezdxf.readfile(path)
        layers = {e.dxf.layer for e in doc.modelspace()}
        self.assertTrue({"WALLS", "DOORS", "WINDOWS", "FURNITURE", "ROOMS"} <= layers)
        xs = [e.dxf.end.x for e in doc.modelspace().query("LINE[layer=='WALLS']")]
        self.assertAlmostEqual(max(xs), 3100.0, places=1)

    def test_glb_is_valid_and_has_wall_height(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = export.to_glb(plan.items(furnished()), os.path.join(tmp, "p.glb"), height=240)
            with open(path, "rb") as fh:
                data = fh.read()
        magic, version, length = struct.unpack("<4sII", data[:12])
        self.assertEqual((magic, version, length), (b"glTF", 2, len(data)))
        size, kind = struct.unpack("<I4s", data[12:20])
        gltf = json.loads(data[20 : 20 + size])
        self.assertEqual(kind, b"JSON")
        top = max(a["max"][1] for a in gltf["accessors"] if "max" in a)
        self.assertAlmostEqual(top, 2.4, places=3)

    @unittest.skipUnless(importlib.util.find_spec("pygltflib"), "pygltflib is not installed")
    def test_glb_loads_in_a_gltf_reader(self) -> None:
        import pygltflib

        with tempfile.TemporaryDirectory() as tmp:
            path = export.to_glb(plan.items(furnished()), os.path.join(tmp, "p.glb"))
            model = pygltflib.GLTF2().load(path)
        self.assertGreaterEqual(len(model.meshes), 3)

    def test_render_command_matches_the_reference(self) -> None:
        cmd = export.render_command("plan.drawio", "plan.svg", "svg", binary="drawio")
        self.assertEqual(
            cmd,
            [
                "drawio",
                "-x",
                "-f",
                "svg",
                "-e",
                "--embed-svg-fonts",
                "false",
                "--size",
                "page",
                "-o",
                "plan.svg",
                "plan.drawio",
            ],
        )


if __name__ == "__main__":
    unittest.main()
