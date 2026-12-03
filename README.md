# Skills

> **This repository is archived. The skills moved to [hsteinshiromoto/ai](https://github.com/hsteinshiromoto/ai) on 2026-12-03, under [`skills/`](https://github.com/hsteinshiromoto/ai/tree/main/skills). Work on them there.**
>
> The history did not move with them, and it could not: `ai` uses the sha256 object format and this repository uses sha1, and git cannot fetch between object formats. The history of each skill up to 2026-12-03 is here, and it stays readable.

The user's Claude skills. Each folder holds one skill. Each skill has a `SKILL.md` file and the files that the skill reads.

## Skills

| Skill | Use it for | Main dependencies |
|---|---|---|
| [`code_reviewer`](code_reviewer/SKILL.md) | Review the quality of code after you write it or change it. | None |
| [`coding-standards`](coding-standards/SKILL.md) | The user's conventions: Unix philosophy, implementation style, Python rules, git branch names and a new `.gitignore`. | `sanity_check` skill, `uv`, `ruff` |
| [`drawio-floorplan`](drawio-floorplan/SKILL.md) | Draw an architectural floor plan to scale in draw.io, check it against a brief, edit it with locks, or export it to PDF, DXF or GLB. | Python 3, draw.io |
| [`grill-me`](grill-me/SKILL.md) | A relentless interview that sharpens a plan or a design. Each question is an AskUserQuestion dialog. | `mattpocock-skills:grilling`, AskUserQuestion tool |
| [`home-diy-job`](home-diy-job/SKILL.md) | Plan a small home installation or repair in NSW: equipment, fasteners, parts, licensed-work check, safety, steps, time, cost and suppliers. | `grill-me` skill, web search, private `inventory` repository |
| [`humanize`](humanize/SKILL.md) | Remove the signs of AI writing from prose. | Python 3 |
| [`jira`](jira/SKILL.md) | Create, update, transition, comment on, search and view Jira tickets. | Jira MCP server |
| [`journal`](journal/SKILL.md) | Write a summary of the session into `journal/`. | None |
| [`llm_council`](llm_council/SKILL.md) | Five advisors debate a decision and the chairman gives a recommendation. | Agent tool, `grill-me` method |
| [`mr`](mr/SKILL.md) | Create, update, review, comment on, search and view pull requests and merge requests. | `gh` CLI, `glab` CLI, Atlassian MCP |
| [`purchase-research`](purchase-research/SKILL.md) | Decide which product to buy: requirements interview, evidence-based research, shortlist, buy links, timing and a YouTube watch list. | AskUserQuestion tool, web search, web fetch |
| [`sanity_check`](sanity_check/SKILL.md) | Run the tests of the current repository. | `Makefile` or `Justfile` in the repository |
| [`ste_writing`](ste_writing/SKILL.md) | Rewrite prose into ASD-STE100 Simplified Technical English. | None |

## Dependencies

### The grill-me skill

`home-diy-job` loads the `grill-me` skill for its intake interview. `grill-me` is in this repository.

- `grill-me` asks each question in an AskUserQuestion dialog with three options and a free-text answer.
- `grill-me` holds the output format only. It loads `mattpocock-skills:grilling` for the method: a design tree, worked in rounds. Install the mattpocock skills plugin, or `grill-me` has the format and no method.
- The plugin also has a skill with the name `grill-me`. A plugin skill carries the prefix of its plugin, so `mattpocock-skills:grill-me` does not hide this one. The bare name `grill-me` is this skill.
- If `grill-me` is not available, `home-diy-job` uses its own fallback rules. The intake still works, but the questions show as plain text.
- `home-diy-job` names the skill `anthropic-skills:grill-me`. That is the name in claude.ai. In Claude Code, a personal skill has no prefix, so the name is `grill-me`. If Claude cannot find the skill by its name, it uses the fallback rules.

`purchase-research` does not load `grill-me`. Its Phase 0 has its own copy of the same interview method. When you change the method in one skill, check the other skill.

`llm_council` uses the method of `grill-me`, not its format. The council members grill each other. They do not grill the user.

### code_reviewer

No external tool. The skill reads the code that changed.

### coding-standards

Required:

- The `sanity_check` skill. The implementation rules end with a test run.
- `uv`, for Python projects. Every Python command starts with `uv run`.
- `ruff`. A PostToolUse hook runs it on each write of a `.py` file.

The skill gets a new `.gitignore` from `https://raw.githubusercontent.com/hsteinshiromoto/ignore/refs/heads/main/.gitignore`.

### drawio-floorplan

Required:

- Python 3. The helper scripts in `scripts/` use only the standard library: `floorplan.py` draws, `plan.py` checks, `finish.py` repairs and furnishes, `export.py` exports, and `make_library.py` builds the shape library.
- draw.io desktop, to open the sheet and to export SVG, PNG and PDF. DXF and GLB need no other program.

Run the tests with `uv run python -m unittest discover -s drawio-floorplan/scripts`. Two tests use `ezdxf` and `pygltflib` to read the exports back, and skip when those packages are not installed.

Read [`REFERENCE.md`](drawio-floorplan/REFERENCE.md) for the CLI invocations.

### grill-me

Required:

- The AskUserQuestion tool. Each question of the interview is one dialog.
- The `mattpocock-skills` plugin, for `mattpocock-skills:grilling`. `grill-me` replaces the output format of that skill and keeps its method.

`disable-model-invocation` is set, so Claude does not load `grill-me` on its own. The "Agent Workflow" rule of the user's global `CLAUDE.md` makes it fire, or you run `/grill-me`.

### home-diy-job

Required:

- The `grill-me` skill, loaded with the Skill tool. The skill has fallback rules.
- Web search and web fetch: product specifications, installation manuals, NSW rules and supplier prices.
- Read access to the private repository `hsteinshiromoto/inventory`. The skill reads the user's tools from the `diy/` cards. It uses a local clone, the `gh` CLI, a tool that adds a repository to the session, or a GitHub connector. Without access, the skill asks the user for their tools in the intake.

Optional:

- Image input: photos of labels, walls, brackets and the underside of a sink.
- Code execution: calculations of quantities and lengths.

### humanize

Required:

- Python 3, for the mechanical pass. The skill calls `python3 ~/.claude/skills/humanize/unslop.py FILE...`. The script uses only the standard library.

`humanize` and `ste_writing` both change prose. `ste_writing` writes new text in a controlled language. `humanize` removes AI tells from text that exists.

### jira

Required:

- A Jira MCP server that gives the `mcp__jira__*` tools. The skill calls `jira_get_issue`, `jira_search`, `jira_create_issue`, `jira_update_issue`, `jira_get_transitions`, `jira_transition_issue` and `jira_add_comment`.

### journal

No external tool. The skill writes `journal/YYYY-MM-DD.md` and `journal/summary.md` in the current repository.

### llm_council

Required:

- The Agent tool. Each council member runs as a subagent.
- The AskUserQuestion tool, for the chairman only. No council member can call it.

### mr

Required:

- `gh`, for repositories on GitHub.
- `glab`, for repositories on GitLab.

Optional:

- The Atlassian MCP, to read the Jira issue or the Confluence page that the request refers to.

### purchase-research

Required:

- Web search and web fetch: 5–8 retrievals for a quick pass, 15–30 for a deep dive, and one fetch to check each buy link.
- The AskUserQuestion tool for the Phase 0 interview. Without it, the questions show as numbered plain text.
- File write: a deep dive with a shortlist gives a Markdown dossier file.

Optional:

- Sub-agents (the Agent tool): fact look-ups during Phase 0 that run in parallel with the interview.
- Memory: at the end, the skill offers to save the shortlist and criteria under `/areas/`.

### sanity_check

Required:

- A `Makefile` or a `Justfile` in the repository under test. The `Makefile` is the source of truth when the two files disagree.

### ste_writing

No external tool.

## Personal content

Some skills contain content for one user. Change this content before another person uses them.

- `home-diy-job`: NSW rules and suppliers, and the name of the private repository that holds the user's tools (`hsteinshiromoto/inventory`). The tool list is not in this repository.
- `purchase-research`: the "Who this is for" section, Australian retailers, AUD and Australian English.
- `coding-standards`: the user's own conventions, and the URL of the user's `.gitignore` base.
- `jira` and `mr`: the Jira site, the project key and the assignee are placeholders, because this repository is public. Set `<your-site>`, `<PROJECT>` and `<your-email>` before you use these two skills.

## Install

### Claude Code with nix

The user's nix configuration links each skill folder into `~/.claude/skills/`. The file is `modules/features/home/claude.nix` in `~/.config/nix`. It holds one `home.file.".claude/skills/<name>".source = repoSkill "<name>";` line for each folder. Add a line for a new folder, then rebuild.

The links are out-of-store symlinks. A change in this repository takes effect in the next session. A rebuild is necessary only for a new folder or a deleted folder.

A home-manager activation step clones this repository into `~/Projects/skills` when the folder is not there, so a new host needs no manual clone. The step does not pull. This repository is a working tree, and an automatic pull on each rebuild can fight a change that you did not commit.

### Claude Code without nix

1. Clone this repository.
2. Link or copy the skill folders into `~/.claude/skills/`.
3. Start a new Claude Code session.

```sh
git clone https://github.com/hsteinshiromoto/skills.git
mkdir -p ~/.claude/skills
for skill in skills/*/; do ln -s "$(pwd)/$skill" ~/.claude/skills/; done
```

### claude.ai

1. Make a ZIP file of each skill folder.
2. Upload each ZIP file in the Skills section of the claude.ai settings.

A change in this repository does not update claude.ai. Upload the changed skill again after each change.
