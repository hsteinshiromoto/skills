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
2. Read the inventory of the user's tools (see "My tools").
3. Do the intake as a grill-me interview (see "Intake"). Do not give the lists before the user confirms the job details.
4. Do the licensed-work check (see "NSW licensed work").
5. Do the research (see "Research and suppliers").
6. Give the output (see "Output").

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
3. Which tools for this job does the user have that are not in the inventory (see "My tools")?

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
2. **Equipment**: item, size or specification, and the status "HAVE", "BUY" or "HIRE". Use the inventory for the status (see "My tools"). Include PPE (safety glasses, dust mask P2, gloves, hearing protection).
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

The list of the tools that the user owns is in the private GitHub repository `hsteinshiromoto/inventory`. This skill is in a public repository. Do not copy the content of the inventory into this skill, a public repository or a commit outside the inventory.

Read the inventory before the first intake round. Use the first method that works:

1. A local clone (for example `~/Projects/inventory`): run `git -C <path> pull --ff-only`. If the pull fails, use the local files and tell the user that the list can be old.
2. The `gh` CLI: run `gh repo clone hsteinshiromoto/inventory "${TMPDIR:-/tmp}/inventory" -- --depth 1`.
3. A tool that adds a repository to the session (for example `add_repo` in a Claude cloud session): add `hsteinshiromoto/inventory` with read access, then clone it.
4. A GitHub connector: read the files in `diy/` of `hsteinshiromoto/inventory`.
5. If no method works, tell the user in one sentence that you cannot read the inventory. Then ask for the tools in the intake.

Use the inventory as follows:

- `MOC - DIY Tools.md` lists the DIY cards by group. Each card in `diy/` is one tool or one set.
- To list all tools with their status, run `grep -H -E '^(title|status|quantity):' diy/*.md`.
- Read the full card of each tool that the job needs. The card holds the specifications, the uses, the accessories and the safety notes.
- Set the equipment status from the `status` field of the card:
  - `have`: HAVE.
  - `planned`, `broken`, `lent` or `disposed`: the tool is not available. Give BUY or HIRE and the card status. Example: "BUY (card status: planned)".
- If a tool for the job has no card, ask the user in the intake.
- If a card field that the job needs has the value `not recorded`, ask the user in the intake.
- Do not show the full inventory in the reply. Show only the tools that the job needs.

When the user tells you about a new tool, offer to add a card to the inventory. Follow `CLAUDE.md` in the inventory repository. Do not add the tool to this skill.
