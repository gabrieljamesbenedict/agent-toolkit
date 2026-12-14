# opencode-essentials

Contains stuff I personally use to improve my OpenCode experience.

## Setup (Global OpenCode Config)

1. **Copy agents and subagents** into your global OpenCode agents directory (`~/.config/opencode/agents/`):
   - Copy `agents/orchestrator.md`
   - Copy all files in `subagents/` (`advisor.md`, `editor.md`, `explorer.md`, `git-manager.md`, `tester.md`)
2. **Copy skills** (optional) from `skills/` into `~/.config/opencode/skills/`.
3. **Restrict subagent spawning to `orchestrator` only:**
   Subagents set `hidden: true` to stay out of the `@` autocomplete menu, and require caller-side `permission.task` rules in `~/.config/opencode/opencode.json` to block other primary agents (such as `build` and `plan`) from spawning them.

   Merge the `permission.task` block from [`opencode.example.json`](./opencode.example.json) into your `~/.config/opencode/opencode.json`:

   ```json
   {
     "permission": {
       "task": {
         "advisor": "deny",
         "explorer": "deny",
         "editor": "deny",
         "git-manager": "deny",
         "tester": "deny"
       }
     }
   }
   ```

   Because OpenCode evaluates permissions last-match-wins, `orchestrator.md` overrides these five rules back to `allow`, while `build` and `plan` remain blocked from spawning them (and keep built-in `explore` and `general`).

## Validation

Run the automated agent validation suite:

```bash
python -m unittest discover -s tests -v
```
