#!/usr/bin/env bash
# Fires once per session when the transcript passes a size that stands for a
# nearly full context window, and tells Claude to run the `handover` skill.
#
# It writes no handover itself. The skill owns the template, the filename and
# the procedure, so there is one format however the handover is triggered.
#
# The size of the transcript is a proxy for the context, not a measurement of
# it. The file keeps growing after a compaction while the real context resets,
# so the proxy over-counts late in a long session. The once-per-session guard
# means that costs a late fire and never a loop.
set -euo pipefail

# 3.5 MiB. At roughly four bytes per token that stands for about 90% of a
# 1,000,000 token window. Calibrated by arithmetic, not by measurement.
THRESHOLD_BYTES=3670016

INPUT=$(cat)
SESSION_ID=$(printf '%s' "$INPUT" | jq -r '.session_id // empty')
TRANSCRIPT=$(printf '%s' "$INPUT" | jq -r '.transcript_path // empty')

if [ -z "$SESSION_ID" ] || [ ! -f "$TRANSCRIPT" ]; then
  exit 0
fi

# A separate path from the old cumulative-weight state, so a stale file left by
# the previous version of this hook cannot suppress the first fire.
FIRED_FILE="/tmp/cc-handover-fired-${SESSION_ID}"
if [ -f "$FIRED_FILE" ]; then
  exit 0
fi

SIZE=$(wc -c < "$TRANSCRIPT" | tr -d ' ')
if [ "$SIZE" -lt "$THRESHOLD_BYTES" ]; then
  exit 0
fi

: > "$FIRED_FILE"

jq -n --arg mb "$(( SIZE / 1048576 ))" '{
  hookSpecificOutput: {
    hookEventName: "PostToolUse",
    additionalContext: ("The transcript has reached " + $mb + " MB, so the context window is close to full. Stop the current task and run the `handover` skill now, before a compaction takes the detail away. Then tell the user the handover is ready and give them its path.")
  }
}'
