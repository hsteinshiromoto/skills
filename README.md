# Skills

Claude skills for home DIY jobs and purchase research. Each folder holds one skill. Each skill is one `SKILL.md` file.

## Skills

| Skill | Use it for | Main dependencies |
|---|---|---|
| [`home-diy-job`](home-diy-job/SKILL.md) | Plan a small home installation or repair in NSW: equipment, fasteners, parts, licensed-work check, safety, steps, time, cost and suppliers. | `grill-me` skill, web search |
| [`purchase-research`](purchase-research/SKILL.md) | Decide which product to buy: requirements interview, evidence-based research, shortlist, buy links, timing and a YouTube watch list. | AskUserQuestion tool, web search, web fetch |

## Dependencies

### The grill-me skill

`home-diy-job` loads the `grill-me` skill for its intake interview. `grill-me` is not in this repository. Install `grill-me` before you use `home-diy-job`.

- `grill-me` asks each question in an AskUserQuestion dialog with three options and a free-text answer.
- If `grill-me` is not available, `home-diy-job` uses its own fallback rules. The intake still works, but the questions show as plain text.
- `home-diy-job` names the skill `anthropic-skills:grill-me`. That is the name in claude.ai. In Claude Code, a personal skill has no prefix, so the name is `grill-me`. If Claude cannot find the skill by its name, it uses the fallback rules.

`purchase-research` does not load `grill-me`. Its Phase 0 has its own copy of the same interview method. When you change the method in one skill, check the other skill.

### home-diy-job

Required:

- The `grill-me` skill, loaded with the Skill tool. The skill has fallback rules.
- Web search and web fetch: product specifications, installation manuals, NSW rules and supplier prices.

Optional:

- Image input: photos of labels, walls, brackets and the underside of a sink.
- Code execution: calculations of quantities and lengths.

### purchase-research

Required:

- Web search and web fetch: 5–8 retrievals for a quick pass, 15–30 for a deep dive, and one fetch to check each buy link.
- The AskUserQuestion tool for the Phase 0 interview. Without it, the questions show as numbered plain text.
- File write: a deep dive with a shortlist gives a Markdown dossier file.

Optional:

- Sub-agents (the Agent tool): fact look-ups during Phase 0 that run in parallel with the interview.
- Memory: at the end, the skill offers to save the shortlist and criteria under `/areas/`.

## Personal content

Both skills contain content for one user. Change this content before another person uses the skills.

- `home-diy-job`: NSW rules and suppliers, and the "My tools" list of the tools that the user owns.
- `purchase-research`: the "Who this is for" section, Australian retailers, AUD and Australian English.

## Install

### Claude Code

1. Clone this repository.
2. Copy the skill folders into `~/.claude/skills/`.
3. Copy `grill-me` into the same folder.
4. Start a new Claude Code session.

```sh
git clone https://github.com/hsteinshiromoto/skills.git
mkdir -p ~/.claude/skills
cp -R skills/home-diy-job skills/purchase-research ~/.claude/skills/
```

### claude.ai

1. Make a ZIP file of each skill folder.
2. Upload each ZIP file in the Skills section of the claude.ai settings.
3. Upload `grill-me` too.

A change in this repository does not update claude.ai. Upload the changed skill again after each change.
