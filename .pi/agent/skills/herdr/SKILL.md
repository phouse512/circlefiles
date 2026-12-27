---
name: herdr
description: Delegate work to Herdr subagents from Pi. Use when asked to spawn helpers, run parallel research or reviews, or coordinate a team in Herdr.
---

# Delegate through Herdr

Check `HC_TERMINAL_ID`, `hc templates` and `hc ls --table`. If not inside a
Herdr terminal, ask the user to open Pi in Herdr instead of launching detached
workers. Use `hc --skill` for the installed version's CLI details.

Choose researcher (facts), reviewer (defects), advisor (second opinion),
planner (steps), or implementer (edits). Use only the requested number of
helpers. A role is reusable; give each live terminal a unique name (max 32
characters). Include the parent ID and a short focus, adding a suffix if taken.

```sh
hc run --bg --name "${HC_TERMINAL_ID}-auth" --cwd "$PWD" researcher 'Trace login entry points. Cite file:line.'
hc run --bg --name "${HC_TERMINAL_ID}-expiry" --cwd "$PWD" researcher 'Trace session expiry. Cite file:line.'
```

- Pass a self-contained task at launch: children do not see this conversation.
  Include constraints, scope and expected output. Never delegate recursively.
- Use absolute working directories. Children share files by default. Assign
  disjoint write scopes or separate worktrees; never run overlapping edits.
- Record returned terminal IDs. Check `first_message.sent`; if false inspect
  `hc read <id>` before retrying. Ask the user about trust or login prompts.
- Use `hc wait --children all` for the whole team or `hc wait <id>` for one.
  Run one wait per tool call; check for interruptions, blocked or failed turns.
  Do not poll. Use `hc read --lines 100 <id>` for actual results, not wait status.
- Follow up with `hc send <id> '...'` as needed. Reconcile conflicting evidence,
  verify edits and summarize results and gaps. Keep helpers available for follow-up
  unless asked to close them. Only manage terminals you launched for this task.
