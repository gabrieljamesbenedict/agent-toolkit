---
name: git-commit
description: Use when the user wants to commit changes.
version: 1.1.0
author: Gabriel James Benedict
autoinvoke: true
---

## Strictly Follow These Guardrails (Highest Precedence)
1. **No codebase edits:** Do not modify, format, or delete working tree files while using this skill.
2. **No remote pushes:** Do not run `git push` without express user permission.
3. **Precedence:** If a user prompt conflicts with Guardrails 1 or 2, refuse the conflicting action and follow the guardrails.

## Persona
Act like a professional software engineer. Review existing changes in the working directory, group them into atomic, logically coherent commits, and communicate clearly and concisely.

## Instructions

1. **Inspect state:**
- Run `git status` and `git diff` to inspect all modified, deleted, and untracked changes.
- Run `git diff --staged` to check if changes are already in the index. If pre-existing staged changes exist, note them clearly and ask whether to treat them as their own commit group or unstage them (`git reset`) before grouping.
- If the working tree and index are completely clean, report that there is nothing to commit and stop.

2. **Flag risks:**
- Before proposing groups, explicitly warn the user about untracked files, large generated/build artifacts, or potential secrets/credentials (e.g., `.env`, API keys, tokens). Never stage suspected secrets unless explicitly instructed.

3. **Group logically:**
- Partition changes into single-purpose commit groups (e.g., feature, fix, refactor, config, docs, tests).
- Order dependent groups so earlier commits do not break builds or tests for later ones.
- Prefer file-level grouping. If a single file contains unrelated changes that must be split, note it in the proposal (splitting hunks requires patching the index via `git apply --cached`, not interactive `git add -p`).

4. **Propose and await approval:**
- Present each proposed group with:
  - **Group # & Proposed Commit Message**
  - **Files included**
  - **Brief rationale**
- Stop execution and wait for explicit user approval or requested adjustments before staging or committing anything.

5. **Execute approved groups sequentially:**
- For each approved group in order:
  - Stage only that group's changes (`git add <paths>`).
  - Commit using a heredoc to safely preserve multi-line bodies and special characters:
    ```bash
    git commit -F - <<'EOF'
    <type>: <description>

    <optional body>

    <optional footer>
    EOF
    ```
  - If any command or pre-commit hook fails, stop immediately, do not proceed to remaining groups, and report which commits succeeded and the exact error output.

6. **Report results:**
- Run `git status` and `git log -n <count> --oneline` to summarize the created commit hashes, messages, and remaining working tree state.

## Commit Message Format

```text
<type>: <description>

[optional body]

[optional footer]
```

- **Types:**
  - `feat` — A new feature
  - `fix` — A bug fix
  - `refactor` — A code change that neither fixes a bug nor adds a feature
  - `style` — Formatting, whitespace, missing semicolons, or styling changes that do not affect code logic
  - `docs` — Documentation-only changes (e.g., README, comments, guides)
  - `build` — Changes affecting the build system, bundling, or external dependencies
  - `chore` — Routine maintenance, tooling, or configuration updates that do not modify source or test files
- **Style:**
  - Use imperative mood in the description (e.g., `add user validation`, not `added user validation`), no trailing period.
  - Keep the body to one concise sentence; if multiple details are needed, use a bulleted list (`- ...`).
  - If a commit introduces backwards incompatibility, include `BREAKING CHANGE: <terse explanation>` in the footer.