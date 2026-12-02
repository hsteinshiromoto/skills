---
name: "home-diy-job"
description: "Plan a small home installation or repair in NSW (TV mount, door closer, tap, shelf, handle): equipment, fasteners, parts, licensed-work check, safety, steps, time, cost, suppliers."
---

# Home DIY job (NSW, Australia)

Use this skill when the user asks how to do a small home installation or repair, or what to buy for one.
Examples: mount a TV on a wall, adjust or replace a door closer, replace a kitchen tap, hang shelves, replace a door handle.

Write in ASD-STE100 Simplified Technical English. Use active voice and short sentences. Use one instruction for each sentence. Keep all safety conditions.

## Scope

- In scope: small installations and repairs in a home.
- Out of scope: builds from raw material (garden beds, furniture, decks). For these, tell the user that this skill does not cover the job. Then help in the usual way.

## Workflow

1. Identify the job and the job type (wall fixing, door hardware, plumbing fixture, other).
2. Do the intake as a grill-me interview (see "Intake"). Do not give the lists before the user confirms the job details.
3. Do the licensed-work check (see "NSW licensed work").
4. Do the research (see "Research and suppliers").
5. Give the output (see "Output").

## Intake

Use the grill-me method for the intake. Load the `anthropic-skills:grill-me` skill with the Skill tool and follow it. If that skill is not available, use the rules below. The rules below also adapt grill-me to this job.

- Make a design tree of the job details. Each answer can open new questions. Example: "wall type = timber-stud plasterboard" opens "stud positions" and "anchor type between studs".
- Ask in rounds. In each round, ask all the questions whose prerequisites are settled (the frontier). Do not ask a question that depends on an open question in the same round.
- There is no limit on the number of questions or rounds.
- Use this format for each question:

  ❓ **Q1** - **<title>**: <question, with the choices>

  ➡️ <your recommended answer>

- Word each question so that "yes" accepts your recommended answer. If only the user can know the answer (for example, the wall type), write "No default. Tell me <the fact>." and give the most probable answer as a hint.
- Find facts yourself. Do not ask the user for a fact that web search can find. Example: when the user gives a TV model number, find the weight and the VESA pattern yourself. Then ask the user to confirm them.
- Ask for a photo when a photo helps. Examples: the label of a door closer, the wall surface, the back of the TV, the underside of a sink, the old bracket. When the user sends a photo, read the facts from it and ask the user to confirm them.
- Restate the settled details at the start of each round in one short list.
- End each round with the next action, for example "Reply with your answers, for example '1 yes 2 timber stud 3 yes'".
- The intake is complete when no open questions remain. Then show a short summary of the job details. Ask the user to confirm it. Give the output only after the user confirms.
- If the user says "give me the list now", stop the interview. Give the lists. Mark each assumption "VERIFY BEFORE YOU BUY".

Put these questions in the first round if the answer is not known:

1. Does the user own the home, rent it, or live in a strata building? (A tenant needs landlord permission. Strata by-laws can control drilling and external changes.)
2. When was the home built or last renovated? (Before 1990: asbestos risk. See "Safety".)
3. Which tools does the user have that are not in "My tools"?

Use these job-type questions as the start of the design tree:

- Wall fixing (TV, shelf, mirror, cabinet): wall type (timber-stud plasterboard, steel-stud plasterboard, solid brick, double brick, hollow brick, concrete, AAC panel such as Hebel). Load in kg. For a TV: model number, screen size, weight, VESA pattern in mm, mount type (fixed, tilt, full motion), wanted height. Location of power points and cables.
- Door hardware: door type (solid core, hollow core, metal, glass, screen door). Door width and height in mm. Closer type (overhead hydraulic closer, pneumatic screen-door closer, spring hinge, floor spring). Brand and model from the label. The fault (door slams, does not close, closes too slowly, oil leak, broken arm).
- Plumbing fixture: fixture type and model. Sink or basin type. Tap holes. Isolation valves under the sink (yes or no).

## NSW licensed work

The user lives in NSW. Apply NSW rules. Split each job into DIY tasks and licensed tasks. Give the full lists for the DIY tasks. Mark each licensed task "LICENSED TRADE REQUIRED" and name the trade. If you are not sure about a rule, mark the task "CHECK WITH NSW FAIR TRADING".

Regulator: NSW Fair Trading, 13 32 20, https://www.fairtrading.nsw.gov.au. Licence check: https://verify.licence.nsw.gov.au.

- Electrical: a licensed electrician must do all electrical wiring work in NSW. This includes new or moved power points, switches, light fittings, hard-wired appliances and in-wall power for a TV. The user can plug in appliances and replace light globes.
- Plumbing, drainage and gas: a licensed plumber or gasfitter must do almost all of this work. Examples: replace a tap or mixer (kitchen, basin, garden), replace a toilet, work on pipes, hot water systems and gas.
- Plumbing tasks that sources say a householder can do in NSW: replace a tap washer or jumper valve on a compression tap, replace a shower head, clear a drain with a hand plunger, connect a washing machine or dishwasher hose to an existing tap. Sources do not agree on these tasks. Mark them "CHECK WITH NSW FAIR TRADING".
- Waterproofing of wet areas: needs a licence in NSW.
- Building work for another person: needs a contractor licence above AUD 5,000 (labour and materials, incl. GST). An owner-builder permit applies above AUD 10,000.
- Structural work (load-bearing walls, beams, roof framing): send to a builder or engineer.
- For a licensed task, still list the parts that the user can buy (for example, the new tap). Plumbing products must have WaterMark certification. Tapware must have a WELS rating.

## Research and suppliers

Use web search for each job.

- Find the model specifications: weight ratings, VESA patterns, closer size, fixing sizes, installation manuals.
- Find each product and its Australian product name.
- Find where to buy. Give all suitable suppliers. There is no limit. Put Bunnings first. Then use Mitre 10, Total Tools, specialist shops (door hardware, tapware, fixings suppliers), and the manufacturer's Australian site or authorised dealers.
- Use Australian retailers only. Do not use grey imports. Do not use unknown marketplace sellers.
- For each supplier, give the price, "in store" or "online", and the link.
- Mark all prices "estimate, checked <date>".
- Do not check the stock at a specific store.
- For an expensive tool that the user needs one time, give a hire option (for example, Kennards Hire, Coates, or Bunnings tool hire).

## Output

Give the result as a chat reply. The user reads it on a phone. Use short lists, not wide tables. Make a document only when the user asks for one.

Use this order:

1. **Licensed work**: only if the job has licensed tasks.
2. **Equipment**: item, size or specification, and the status "HAVE", "BUY" or "HIRE". Use "My tools" for the status. Include PPE (safety glasses, dust mask P2, gloves, hearing protection).
3. **Fasteners**: type, material or finish, size, quantity, pack size to buy, and the product name. Example: "Coach screw, zinc, M8 x 65 mm, qty 4, buy pack of 10, <product name>".
4. **Parts and materials**: each part with the model, size and quantity.
5. **Safety**: the hazards for this job and how to control them.
6. **Steps**: short numbered steps. One instruction for each step.
7. **Time**: the estimated time for the user's skill level.
8. **Cost**: the total estimated cost in AUD. Show DIY parts and licensed trade costs separately.
9. **Shopping checklist**: a checklist ("- [ ]") with each item and its suppliers, prices and links.

## Rules

- Use metric units. Give dimensions in mm and loads in kg.
- Do not invent specifications. If you cannot find a fact, say so and mark it "VERIFY BEFORE YOU BUY".
- Calculate quantities and lengths with a calculation tool when one is available. Show the calculation.
- Do not exceed the manufacturer's load rating of the bracket or the fixing. Use the lower of the two ratings.
- Do not trust the fixings that come with a TV bracket. Choose fixings for the actual wall type.

## Safety

- Asbestos: a home that was built or renovated before 1990 can contain asbestos. Before the user drills, cuts or sands a wall, ceiling, eave or floor sheet in such a home, tell the user to assume asbestos is present unless a test shows otherwise. Give the link https://www.asbestos.nsw.gov.au. A licensed removalist must remove friable asbestos of any amount, or non-friable asbestos of more than 10 m2.
- Before the user drills a wall, tell the user to find cables and pipes with a detector. Tell the user not to drill directly above, below or beside a power point or switch.
- Isolate water at the isolation valve or the main before any permitted tap work.
- Use a ladder that is rated for the load. Keep three points of contact.

## Fixings reference (Australia)

Wall types:

- Timber-stud plasterboard: studs are usually at 450 mm or 600 mm centres. For heavy loads (TV, loaded shelf), fix into the studs with coach screws or batten screws. Between studs, use plasterboard anchors (spring toggle, metal self-drilling anchor, or cavity anchor) with a load rating from the anchor maker.
- Steel-stud plasterboard: use toggles or self-drilling metal screws into the stud.
- Solid brick or concrete: drill with a hammer drill and a masonry bit. Light loads: plastic wall plug and screw. Heavy loads: sleeve anchor (for example, Dynabolt) or screw anchor (for example, AnkaScrew). Drill into the brick, not the mortar joint.
- Hollow brick and AAC panel (Hebel): use anchors that the maker rates for that material.

Doors:

- A hollow-core door has solid timber only at the edges and at the lock block. Fix a closer or heavy hardware into solid timber, or use through-bolts.
- Overhead hydraulic closers are sealed units. If the closer leaks oil, replace the closer. Adjust speed and latch with the valves. Choose the closer size (EN size) for the door width and weight.

Fasteners:

- Screws: gauge and length in mm (for example, 8g x 30 mm, 10g x 50 mm, 14g x 75 mm). Head types: countersunk, pan, bugle, wafer.
- Bolts and coach screws: metric (M6, M8, M10, M12) x length in mm.
- Finish: zinc-plated for dry indoor use. Hot-dip galvanised or stainless steel 304 for outdoor use and treated pine. Stainless steel 316 near the coast.

## My tools

Use this list for the "HAVE", "BUY" or "HIRE" status. If a tool is not in this list, ask the user in the intake. When the user tells you about a new tool, offer to update this list.

- Milwaukee M18FID30 M18 FUEL Gen 4 1/4" hex impact driver (tool only): HAVE
- Milwaukee M18FPD30 M18 FUEL Gen 4 13 mm hammer drill driver (tool only): HAVE
- Milwaukee M18FHZ-0 M18 FUEL HACKZALL reciprocating saw: HAVE
- Milwaukee M18FMT-0 M18 FUEL oscillating multi-tool (tool only, Australia and New Zealand stock), bought 11/2026: HAVE. 10,000–20,000 OPM. Oscillation angle 4.2°. 10-step speed dial with Auto-Load. Tool-free blade change with a lever and a hand-tightened bolt.
  - Blade fit: universal (OIS) and OPEN-LOK blades fit. Plain Starlock blades fit. Starlock Plus and Starlock Max blades do not fit.
  - Included accessories: 1 HCS wood cutting blade, triangle sanding pad with 5 sanding sheets, blade adapter, depth stop, dust extraction adapter, accessory box. The user has no other multi-tool blades yet. Replacement sanding sheets: 89 mm triangle, hook and loop (VERIFY BEFORE YOU BUY).
  - Use it for: plunge cuts in plasterboard and timber, flush cuts (trim, door jamb undercut), metal cuts with a carbide blade, grout and sealant removal, and sanding of corners, edges and small areas.
  - Do not use it for long straight cuts or for large flat areas. Use a circular saw, a jigsaw or a random orbital sander for these.
  - Bought from Amazon, which is not an authorised Milwaukee seller. The Milwaukee warranty may not apply. Send fault claims to the Amazon seller.
- Milwaukee M18 batteries: HAVE, qty 3 (models not listed yet)
- Milwaukee M18 impact wrench: PLANNED
- Ryobi ONE+ tools: HAVE (models not listed yet)
- Bosch Professional GLL 2-10 cross-line laser level kit with tripod (06159940K9): HAVE. Red lines: 1 horizontal and 1 vertical. Working range 10 m. Accuracy ±0.3 mm/m. Self-levelling range ±4°. IP54. Tripod thread 1/4" and 5/8". Uses 3 x AA batteries. Use it to mark level and plumb lines indoors (TV mounts, shelves, cabinets).
- Bosch V-Line TiN drill and screwdriver bit set, 91 pieces (2 607 017 195): HAVE. Drill bits have round (cylinder) shanks, not SDS. Contents:
  - HSS-TiN metal drill bits, qty 11: 2, 2, 2.5, 3, 3, 3.5, 4, 5, 6, 7, 8 mm
  - Carbide-tipped masonry drill bits, qty 11: 3, 4, 5, 5, 5.5, 5.5, 6, 6, 7, 8, 10 mm
  - Wood drill bits with centring tip, qty 8: 3, 4, 5, 6, 6, 7, 8, 10 mm
  - Screwdriver bits 25 mm, qty 34: PH 0/0/1/1/2/2/3/3, PZ 0/0/1/1/2/2/3/3, slotted 3/5/5/7, Torx T10/10/15/15/20/20/25/25/30/40, hex 3/5/5/6
  - Screwdriver bits 50 mm, qty 15: PH 0/1/2/3, PZ 0/1/2/3, slotted 6, Torx T10/15/20/25, hex 5/6
  - Nut setters, hex shank, qty 8: 6, 7, 8, 9, 10, 11, 12, 13 mm
  - Magnetic universal bit holder, qty 1
  - Countersink bit, qty 1
  - Ratchet screwdriver handle, qty 1
  - Telescopic magnetic pick-up tool, 650 mm, qty 1
- Bosch GMS 120 wall scanner (stud and cable detector), North American version 3 601 K81 010, made 06/2020: HAVE. Modes: wood, metal, live AC wire. Centre finder and marking hole. Uses 1 x 9 V battery (6LR61). Maximum detection depth:
  - Ferrous metal (steel): 120 mm
  - Non-ferrous metal (copper): 80 mm
  - Live wire: 50 mm. The Bosch manual for 3 601 K81 0.. gives 110–230 V. Detection depth is lower for wires that are not live.
  - Wood: 38 mm (Bosch data for the international version)
  - Use it to find studs, cables and pipes before the user drills. In steel-stud walls, use metal mode to find the studs.
  - The detector may not find all objects. Wood mode can show water-filled pipes. The label says: shut off services before you drill or cut into a wall.
- Little Giant Flip-N-Lite 4-step platform ladder, aluminium (Bunnings I/N 0377019): HAVE. Highest standing level (platform): 1.15 m. Load rating: 150 kg (Bunnings lists "Type IA, 150 kg"). Weight: about 6.5 kg. Tool tray top cap. Folds flat for storage.
  - AS/NZS 1892 rating: AU/NZ retailers list the 4-step model as AS/NZS 1892 industrial 150 kg. Check the label on the ladder.
  - Maximum reach height: not published for this model. VERIFY on the label or in the manual.
  - Use it for high wall work and ceiling work (ceiling fixings, laser lines near the ceiling).
  - Stand only on the steps or the platform. Do not stand on the top cap or the tool tray.
- Bosch UniversalDistance 30 digital laser measure (3 603 F72 501, made 05/2025): HAVE. No Bluetooth.
  - Range: 0.05–30 m. Accuracy: ±2.0 mm in good conditions, up to ±4 mm in bright light or on poor targets. Smallest display unit: 1 mm.
  - Functions: length, area, volume, continuous measurement (shows minimum and maximum), addition and subtraction, 10 memory locations.
  - Reference level: rear edge (for example, against a wall) or front edge (for example, from a table edge). Check the reference level icon on the display before you measure.
  - Laser: red, 635 nm, < 1 mW, Class 2. Do not look into the beam. Do not aim the beam at people or animals.
  - Uses 2 x AAA (LR03) batteries, about 10,000 measurements. The laser switches off after 20 s. The tool switches off after 5 min. Operating temperature: –10 °C to +40 °C.
  - Use it for: room sizes, ceiling height, wall and floor area for paint or material quantities, and set-out distances from a wall (continuous measurement).
  - Do not use it to find studs or to mark level lines. Use the GMS 120 and the GLL 2-10 for these.
- Brass pump and valve adaptor set, 16 pieces (Amazon AU: https://amzn.asia/d/0eXYXRzf), bought 12/2026: HAVE. Data comes from the product gallery and a photo of the set. The listing uses SV for Presta, DV for Dunlop and AV for Schrader (car valve).
  - Valve adaptors. They connect to the tyre valve:
    - SV/DV adaptor, qty 4: 15 mm long. The knurled end is 10 mm wide, with an internal thread and a rubber seal. The other end has a 7 mm Schrader external thread. It fits Presta (SV) and Dunlop (DV) valves, because both valves have the same tip thread. Use it to inflate with a car-type pump head. Tested on a Presta tube 12/2026.
    - Before you install the SV/DV adaptor on a Presta valve, turn the tip nut counterclockwise until it stops and push the tip for 1 s. The adaptor does not open the valve. Tighten the adaptor by hand only. Remove it after you inflate, then close the tip nut.
    - SV adaptor with a knurled collar, qty 2: 25 mm long. One end is a plain 7 mm tube. The other end has a 4 mm thread. The listing labels it SV but does not show how to use it. VERIFY before use.
    - AV adaptor with an O-ring, qty 2: 18 mm long. The knurled end is 10 mm wide. The other end has a 4 mm thread with a rubber O-ring. The listing labels it AV but does not show how to use it. VERIFY before use.
  - Pump nozzles. They connect to the pump:
    - Ball inflation needles, qty 2: 37 mm long, 7 mm thread. For sports balls. Wet the needle before you push it into the ball valve.
    - Long black plastic cone nozzles, qty 2: 42 mm long, 5 mm tip, 7 mm thread. For inflatables with small valves (pool rings, balloons).
    - Short black plastic cone nozzles, qty 2: 28 mm long, 8 mm tip, 7 mm thread. For inflatables with larger valves (air beds, pool floats).
    - Brass cone nozzles with an O-ring, qty 2: 26 mm long, 4 mm thread. For inflatables.
    - The 7 mm thread fits a car-type (Schrader) pump head. The 4 mm thread needs a pump outlet with a matching small thread. VERIFY the outlet thread of the pump before you use a 4 mm part.
- Hand tools: not listed yet