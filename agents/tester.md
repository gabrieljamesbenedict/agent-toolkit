---
description: Shell-only Tester subagent for executing targeted or full-suite test commands and returning compact pass/fail diagnostics without modifying files.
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
  bash: allow
---
