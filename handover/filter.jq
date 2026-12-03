# Reduce a Claude Code transcript to what a handover needs: every word that was
# said, every failure, and one line of trace per tool call. The bulk of a
# transcript is successful tool output, which is 95% of the bytes and almost
# none of the meaning.
fromjson? // empty
| select(.isMeta != true)
| select(.type == "user" or .type == "assistant")
| (if .type == "user" then "USER" else "CLAUDE" end) as $role
| .message.content as $c
| if ($c | type) == "string" then
    (if ($c | length) > 0 then "\($role): \($c)" else empty end)
  elif ($c | type) == "array" then
    ( $c[]
      | select(type == "object")
      | if .type == "text" then
          ((.text // "") as $t | if ($t | length) > 0 then "\($role): \($t)" else empty end)
        elif .type == "tool_use" then
          # The target is collapsed to one physical line on purpose. A
          # multi-line Bash command would otherwise turn one trace into
          # several, and 7 of 1429 calls did exactly that on the 15 MB
          # transcript measured on 2026-12-03.
          ( ((.input // {})
             | (.file_path // .path // .command // .pattern // .query
                // .skill // .description // .url // "")
             | tostring | gsub("\\s+"; " ")) as $target
            | "TOOL: \(.name) \($target[0:200])" )
        elif .type == "tool_result" and .is_error == true then
          (((.content // "") | tostring) as $e | "ERROR: \($e[0:1500])")
        else empty end )
  else empty end
