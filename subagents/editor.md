---
description: Targeted Editor subagent for applying single or batched deterministic oldString-to-newString replacements and creating new files with minimal read, edit, and write access.
mode: subagent
hidden: true
permission:
  "*": deny
  bash: deny
  grep: deny
  glob: deny
  list: deny
  webfetch: deny
  task: deny
  read:
    "*": allow
    "*.env": deny
    "*.env.*": deny
    "*.env.example": allow
  edit: allow
---
