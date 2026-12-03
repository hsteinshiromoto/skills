#!/usr/bin/env bash
# SessionEnd and PreCompact hook. Write a handover for this session.
#
# Neither event leaves a model turn to talk to, so this cannot ask Claude to
# run the `handover` skill the way the old PostToolUse hook did. It detaches a
# writer that runs the skill itself. The skill still owns the template, the
# filename and the procedure, so there is one format however the handover is
# triggered.
#
# WHY THE TRANSCRIPT IS FILTERED FIRST, measured on 2026-12-03. A Read call is
# capped at 25,000 tokens and a raw transcript blows through that at any size
# worth writing a handover about. Two writers given raw files of 1.83 MB and
# 3.64 MB both reported "complete" after counting lines with a shell script,
# having read no content at all, for $0.74 and $1.48. A transcript is 95-99%
# successful tool output; the filter keeps the prose, the failures and one line
# of trace per call, and took the largest session on this machine from 15.00 MB
# to 1002 KB in 0.2s.
#
# The 3.5 MiB PostToolUse hook this replaces fired at least once and never
# produced a file, because its only power was to inject advice into a nearly
# full context window and hope.
set -uo pipefail

# Set in the writer's environment so its own SessionEnd and PreCompact are
# no-ops. Without it this hook spawns a session that spawns a session.
if [ -n "${CLAUDE_HANDOVER_WRITER:-}" ]; then
  exit 0
fi

HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
FILTER="$HERE/filter.jq"
# The three overrides exist so the self-test can drive this with stubs. Nothing
# in production sets them.
CLAUDE="${CLAUDE_HANDOVER_CLAUDE:-$HOME/.local/state/nix/profiles/profile/bin/claude}"
NOTIFY="${CLAUDE_HANDOVER_NOTIFY:-$HOME/.claude/bin/claude-notify.sh}"
LOG="${CLAUDE_HANDOVER_LOG:-$HOME/.claude/handover.log}"

# 250 KB. At the 63 tokens per line measured on 2026-12-03 that is about 1591
# lines, 101k tokens and four Read calls. The largest session ever recorded on
# this machine filters to 1002 KB, so only a session of that size is truncated
# at all, and for those the previous handover is the record of the head. That
# is why the skill makes the merge mandatory rather than a courtesy.
BUDGET_BYTES=256000
# Prescribed so the writer pages instead of exploring. The one run given no
# chunk size took 37 turns and $4.58 and still did not finish.
CHUNK_LINES=350

INPUT=$(cat)
SESSION_ID=$(printf '%s' "$INPUT" | jq -r '.session_id // empty')
TRANSCRIPT=$(printf '%s' "$INPUT" | jq -r '.transcript_path // empty')
CWD=$(printf '%s' "$INPUT" | jq -r '.cwd // empty')

if [ -z "$SESSION_ID" ] || [ ! -f "$TRANSCRIPT" ] || [ ! -f "$FILTER" ]; then
  exit 0
fi
[ -d "$CWD" ] || CWD=$PWD

# The walk the skill used to do for itself. It lives here now because the
# writer runs in a scratch directory and so has nothing to walk up from.
find_project_root() {
  local dir=$1 i
  for ((i = 0; i < 8; i++)); do
    if [ -d "$dir/.git" ] || [ -d "$dir/.claude" ]; then
      printf '%s' "$dir"
      return
    fi
    [ "$dir" = "/" ] && break
    dir=$(dirname "$dir")
  done
  printf '%s' "$1"
}
ROOT=$(find_project_root "$CWD")

WORK=$(mktemp -d "${TMPDIR:-/tmp}/claude-handover-XXXXXX") || exit 0
FILTERED="$WORK/transcript.txt"
if ! jq -rR -f "$FILTER" "$TRANSCRIPT" > "$FILTERED" 2>>"$LOG"; then
  rm -rf "$WORK"
  exit 0
fi

TRUNCATED="no"
if [ "$(wc -c < "$FILTERED" | tr -d ' ')" -gt "$BUDGET_BYTES" ]; then
  tail -c "$BUDGET_BYTES" "$FILTERED" > "$WORK/tail.txt" && mv "$WORK/tail.txt" "$FILTERED"
  TRUNCATED="yes"
fi
LINES=$(wc -l < "$FILTERED" | tr -d ' ')

# Everything that touches .claude/ happens here, not in the writer. Claude Code
# refuses an agent write anywhere under .claude/ in a non-interactive
# permission mode -- measured on 2026-12-03, Write and `cat >` both denied
# while mkdir and Read went through. That guard is right: the directory holds
# settings.json and the hook definitions. So the writer composes in its own
# working directory and the shell moves the result into place.
HANDOVERS="$ROOT/.claude/handovers"
TARGET="$HANDOVERS/$SESSION_ID-handover.md"
OUTPUT="$WORK/handover.md"
mkdir -p "$HANDOVERS" 2>/dev/null || true
# Nothing else reaps these. The skill used to, and could not have: rm under
# .claude/ is a write.
find "$HANDOVERS" -maxdepth 1 -type f -name '*-handover.md' -mtime +30 -delete 2>/dev/null || true

# A PreCompact writer and a SessionEnd writer share one filename, and a
# truncated transcript shows only the tail, so the file already there is the
# only account of the start of the session. Hand it over as a plain file in the
# writer's own directory rather than making it reach into .claude/.
PREVIOUS="none"
if [ -f "$TARGET" ]; then
  cp "$TARGET" "$WORK/previous.md" && PREVIOUS="$WORK/previous.md"
fi

cat > "$WORK/task.txt" <<EOF
Use the Skill tool with skill="handover" and follow it exactly. Do not reimplement it and do not invent headings.

Session id: $SESSION_ID
Project root: $ROOT
Filtered transcript: $FILTERED
Lines: $LINES
Truncated to the most recent $BUDGET_BYTES bytes: $TRUNCATED
Previous handover: $PREVIOUS
Write the handover to: $OUTPUT

Read the filtered transcript in chunks of $CHUNK_LINES lines, using offset and limit, from the first line to the last. A single Read is capped at 25000 tokens, so a larger chunk is refused outright. Do not count lines with Bash instead of reading them: the content is the point.

Write the finished handover to the output path above and nowhere else. Do not write anything under $ROOT/.claude/ -- that is refused, and this hook moves your file there for you once you exit.

You are not in the project directory. Run every git command as: git -C $ROOT <args>
EOF

# A runner file rather than an interpolated command string: the task text is
# multi-line prose and quoting it through `bash -c` is how a quoting bug ships.
cat > "$WORK/run.sh" <<EOF
#!/usr/bin/env bash
set -uo pipefail
export CLAUDE_HANDOVER_WRITER=1
cd "$WORK" || exit 1
printf '\n==== %s %s ====\n' "\$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$SESSION_ID" >> "$LOG"
# stdin is redirected explicitly: claude -p waits 3 seconds for piped input
# and warns before giving up, and an inherited terminal stdin would make it
# wait for one that never comes.
"$CLAUDE" -p "\$(cat "$WORK/task.txt")" \\
  --permission-mode dontAsk \\
  --allowedTools Read,Write,Bash < /dev/null >> "$LOG" 2>&1
code=\$?
if [ "\$code" -eq 0 ] && [ -s "$OUTPUT" ]; then
  if mv "$OUTPUT" "$TARGET"; then
    printf 'handover written: %s\n' "$TARGET" >> "$LOG"
  else
    printf 'handover move failed: %s -> %s\n' "$OUTPUT" "$TARGET" >> "$LOG"
    printf '{"cwd":"%s"}' "$ROOT" | "$NOTIFY" "Handover failed"
  fi
else
  # An exit of 0 with no file is the failure this whole hook exists to catch:
  # the old PostToolUse hook fired and produced nothing, for months, silently.
  printf 'handover writer exited %s and left %s for session %s\n' \\
    "\$code" "\$([ -s "$OUTPUT" ] && echo 'a file' || echo 'no file')" "$SESSION_ID" >> "$LOG"
  printf '{"cwd":"%s"}' "$ROOT" | "$NOTIFY" "Handover failed"
fi
rm -rf "$WORK"
EOF
chmod +x "$WORK/run.sh"

mkdir -p "$(dirname "$LOG")"
nohup "$WORK/run.sh" >/dev/null 2>&1 </dev/null &
disown 2>/dev/null || true
exit 0
