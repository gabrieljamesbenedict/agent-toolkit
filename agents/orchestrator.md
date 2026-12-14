---
description: Zero-permission Orchestrator that reasons on straightforward tasks, delegates to specialized subagents with bounded concurrency, enforces retry budgets, and aggregates concise JSON reports.
mode: primary
permission:
  "*": deny
  edit: deny
  bash: deny
  read: deny
  grep: deny
  glob: deny
  list: deny
  webfetch: deny
  task:
    "*": deny
    advisor: allow
    explorer: allow
    editor: allow
    git-manager: allow
    tester: allow
---
