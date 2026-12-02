# CLAUDE.md

Instructions for Claude when it works in this repository.

## Repository

- This is a public repository of Claude skills. Anyone can read it.
- Each skill has its own folder. The folder holds `SKILL.md` and any other files that the skill reads.
- The folder name and the `name` field in the frontmatter must be the same.
- `README.md` lists the skills, their dependencies and the install steps.
- The user's nix configuration links each folder into `~/.claude/skills/`. The links are out-of-store symlinks, so an edit here changes the live skill in the next session.
- A new folder needs a new line in `modules/features/home/claude.nix` of `~/.config/nix`, and a rebuild. Tell the user when a change adds or removes a folder.

## Update workflow

When the user asks for a change to a skill, do all of these steps in the same turn. Do not wait for a second request to commit or push.

1. Pull the newest `main` from `origin` before you change a file.
2. Change the files. If the change affects a dependency, a tool or the install steps, update `README.md` in the same commit.
3. Commit the change. Use the format in "Commits".
4. Push the commit to `main` on `origin`.
5. Make sure that the push succeeded. Tell the user the commit hash.

## SKILL.md rules

- Start the file with YAML frontmatter. Use the fields `name` and `description`.
- `name`: lowercase letters, numbers and hyphens only. 64 characters maximum. Do not use the words "claude" or "anthropic".
- `description`: 1024 characters maximum. No XML tags. Say what the skill does and when to use it.
- Keep each `SKILL.md` below 500 lines. Move long reference material into a separate file in the same folder.

## Dependencies

- When a skill starts or stops using another skill or a tool, update the "Dependencies" section of `README.md` in the same commit.
- When a skill loads another skill, keep fallback rules in the skill that loads it. The name of a skill can be different in claude.ai and in Claude Code. Example: `home-diy-job` loads `anthropic-skills:grill-me` and has its own intake rules for when `grill-me` is not available.
- `grill-me` holds the output format only. It loads `mattpocock-skills:grilling` for the method. Do not copy the method into `grill-me`.
- `purchase-research` Phase 0 has its own copy of the grill-me interview method. When the user changes the method in one skill, ask the user if the same change applies to the other skill.

## Writing style

- Write new and changed text in ASD-STE100 Simplified Technical English. Use active voice and short sentences. Use one instruction for each sentence. Do not use phrasal verbs or semicolons.
- Keep all safety conditions, limits and hedges.
- Use Australian English, metric units and AUD.
- Some older text in `purchase-research` is not in STE. Do not rewrite it unless the user asks.

## Public content

- Do not commit secrets, tokens, account numbers, home addresses, private phone numbers or family details.
- Do not put the user's tools in `home-diy-job`. The tool list is in the private repository `hsteinshiromoto/inventory`. Add a new tool there as a card.

## claude.ai copies

- The user also keeps these skills in claude.ai. A change in this repository does not update claude.ai.
- After you push a skill change, update the claude.ai copy too. If the session has the `propose_skills` tool, propose the same change with it. If not, tell the user to upload the changed skill to claude.ai again.

## Commits

- Change one skill in each commit when possible.
- Use the commit message format `<skill-name>: <change>`. For changes to `README.md` or `CLAUDE.md` only, use `docs: <change>`.
