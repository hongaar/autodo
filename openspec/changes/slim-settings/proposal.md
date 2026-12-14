# Slim down Settings

## Why
Settings opens on a short list that repeats choices with a better home elsewhere, and its language choice is
filed under "You" although it counts for everyone on the instance. The owner wants Settings to be the raw list
of every setting, and each everyday choice in the place it belongs (issue #339).

## What changes
- Settings is the table of every setting, straight away: no short list, no tabs. Every setting stays in it,
  also those changed elsewhere (owner's answer on #339). Its rows line up with their group's line.
- Your profile gains a Look group: night shift, text size and motion, as pills that apply at once.
- Connections' AI group gains this month's cost against the limit, with `Change the limit` (limit and currency).
  Privacy links there.
- A new Back office section, **Regional settings**, after Areas: the language (UI and AI, for everyone) and a new
  time format setting, `region.time_format` (24-hour default, or 12-hour), that every time on every screen follows.
- `you.language` is renamed `region.language` (no migration before v1.0.0).

## Constitution check
Touches P9 (spec first) only. No data leaves the machine, no new outbound host or LLM egress, no effect, money,
secret or privacy change. Violates none.

## Scenario IDs
- Added: CFG-037 (.a, .b), LNG-012 (.a, .b), CFG-038 (.a), CFG-039 (.a), CFG-017.d, CFG-017.e
- Modified: CFG-007 (.a), CFG-012, CFG-017 (.c), UIX-030 (.a, .c), LNG-001 (.a)
- Removed: CFG-016 (.a, .b, .c, .d)
