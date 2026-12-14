---
description: Read-only Explorer subagent using tiered discovery to locate files and symbols efficiently and return exact anchors and dense dependency summaries.
mode: subagent
hidden: true
permission:
  "*": deny
  edit: deny
  bash: deny
  webfetch: deny
  task: deny
  read:
    "*": allow
    "*.env": deny
    "*.env.*": deny
    "*.env.example": allow
  grep: allow
  glob: allow
  list: allow
---
