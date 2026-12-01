"""The LineMapper class: runs the full mapping pipeline. Algorithm side.

Contract with the system (see docs/reference/architecture.md):

    LineMapper(old_lines, new_lines).map() -> list[tuple[int, int]]

- old_lines, new_lines: one string per line, newline removed, nothing else
  cleaned. Blank lines are "".
- Optional keyword args content="...", context="..." pick the similarity
  methods by name (see mapping/similarity.py). They default to
  config.CONTENT_METHOD / config.CONTEXT_METHOD, so the CLI never passes them.
- Returns one (old_line, new_line) pair for EVERY line of old_lines.
  Line numbers start at 1. new_line is -1 if the line was deleted.
"""
