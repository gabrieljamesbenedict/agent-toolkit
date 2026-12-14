---
description: Stateless phase-based Git Manager subagent for chained branch creation, staging, committing, pushing, and merging via git CLI commands only.
mode: subagent
hidden: true
permission:
  "*": deny
  edit: deny
  read: deny
  grep: deny
  glob: deny
  list: deny
  webfetch: deny
  task: deny
  bash:
    "*": deny
    "git *": allow
    "git": allow
---
