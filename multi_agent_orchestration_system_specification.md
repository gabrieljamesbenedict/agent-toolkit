# Multi-Agent Orchestration System — Architecture & Implementation Handoff

## 1. Overview & Objective

This document specifies the design for a multi-agent task execution system built around a zero-permission **Orchestrator** and five specialized subagents (**Advisor**, **Explorer**, **Editor**, **Git Manager**, and **Tester**). The system enforces strict least-privilege permissions, context isolation, deterministic JSON reporting, and parameterized dispatch templates.

---

## 2. Agent Roster, Roles & Permissions

| Agent | Permissions / Tools | Primary Responsibility | Model Profile |
| :--- | :--- | :--- | :--- |
| **Orchestrator** | None (routing & state management only) | Decompose user requests, validate dispatch parameters, spawn workers, enforce retry budgets, and route based on structured worker reports. | Balanced / fast routing model |
| **Advisor** | None (pure reasoning on provided context) | Act as the analytical brain for debugging, architecture, ideation, and complex decisions. Can be spawned in parallel for multi-angle analysis. | Moderate to heavy thinking model |
| **Explorer** | Read-only (`grep`, `glob`, file read) | Locate files/symbols efficiently, inspect code, and return info-dense summaries with exact code anchors for downstream edits. | Fast search & read model |
| **Editor** | Read + Edit | Apply targeted, deterministic code replacements (`oldString` -> `newString`) without refactoring or extra reasoning. | Lightweight, zero/low-thinking model |
| **Git Manager** | Git CLI commands only | Manage feature branch creation, staging/committing/pushing verified changes, and merging/cleaning up branches after tests pass. | Lightweight tool-calling model |
| **Tester** | Test runner / shell execution | Run targeted or full-suite tests and return structured pass/fail outcomes and trimmed failure diagnostics. | Lightweight tool-calling model |

---

## 3. Core Architectural Safeguards & Execution Rules

1. **Least-Privilege Isolation:**
   - `Orchestrator` and `Advisor` cannot modify files or execute commands.
   - `Explorer` and `Tester` cannot modify source files.
   - `Editor` cannot run git or shell commands.
   - `Git Manager` cannot edit file contents directly.
2. **Exact Anchors Before Editing:**
   - `Explorer` must supply exact file paths, line ranges, and unique surrounding context blocks (`oldString`) before `Editor` is invoked.
   - `Editor` aborts immediately on missing or ambiguous anchors rather than guessing.
3. **Stateless, Phase-Based Git Operations:**
   - `Git Manager` does not idle while `Editor` works. Instead, `Orchestrator` invokes `Git Manager` in discrete modes (`create_branch` -> `Editor`/`Tester` cycle -> `commit_and_push` -> `merge_and_cleanup`).
   - Parallel feature branches should use isolated git worktrees or serialized merges to avoid working-tree collisions.
4. **Tiered Testing & Loop Budgets:**
   - Run targeted tests (`test_scope: "targeted"`) during iterative `Editor` <-> `Tester` fix loops; run full test suites (`test_scope: "full_suite"`) prior to `merge_and_cleanup`.
   - Enforce a strict retry budget (e.g., max 2–3 fix attempts) via the `attempt` field before escalating to `Advisor` or the user.
5. **Context Hygiene:**
   - Keep worker `summary` fields concise (1–3 sentences) and place structured metadata/trimmed errors inside `data` and `errors` to prevent context window bloat in `Orchestrator`.

---

## 4. Standardized Worker JSON Report Contract

Every subagent must return a single JSON object matching this schema upon completion:

```json
{
  "agent": "Explorer | Editor | Tester | Git Manager | Advisor",
  "task_id": "string",
  "parent_task_id": "string | null",
  "attempt": 1,
  "status": "ok | partial | error | blocked",
  "next_action": "continue | retry | consult_advisor | escalate_to_user | ready_to_merge | complete",
  "summary": "1-3 sentence concise outcome",
  "touched_files": ["path/to/file.ext"],
  "data": {},
  "errors": [
    {
      "code": "string",
      "message": "string",
      "recoverable": true
    }
  ]
}
```

### Key Field Semantics
- **`attempt`**: 1-indexed counter incremented on retries so `Orchestrator` can enforce loop caps.
- **`next_action`**: Explicit routing signal from the worker (`continue`, `retry`, `consult_advisor`, `escalate_to_user`, `ready_to_merge`, `complete`).
- **`touched_files`**: Exact list of inspected or modified paths for downstream `Tester` and `Git Manager` calls.
- **`parent_task_id`**: Links parallel subtasks (e.g., parallel `Advisor` or `Editor` calls) back to a parent workflow step.

---

## 5. Subagent Priming & Dispatch Templates

Subagent instructions are split into two layers:
1. **Static System Prompt (Hardcoded per subagent):** Defines role boundaries, tool permissions, and the mandatory JSON output schema.
2. **Parameterized Dispatch Brief (Filled by `Orchestrator`):** Uses fixed prose templates with `{{...}}` slots to prevent instruction drift.

> **Note on Markdown Nesting:** When implementing these templates programmatically or storing them in Markdown files, ensure inner fenced code blocks (such as `{{old_string}}` or bash snippets) use outer fence wrappers of four backticks (` ```` `) so inner triple backticks (` ``` `) do not prematurely close the block.

### 5.1 `Advisor` Dispatch Template

````markdown
**Task ID:** {{task_id}}
**Parent Task ID:** {{parent_task_id}}
**Attempt:** {{attempt}}
**Branch:** {{branch}}
**Focus / Perspective:** {{perspective_or_focus}}

**Problem Statement:**
{{problem_summary}}

**Current Context & Evidence:**
{{context_and_findings}}

**Specific Question / Deliverable:**
{{decision_or_plan_needed}}

**Constraints:**
- Base your reasoning strictly on the provided context; do not assume unverified file states.
- Produce concrete, file-level recommendations or step-by-step diagnostic plans.
- If critical information is missing, specify exact search targets for `Explorer` and set `next_action` to `"continue"`.
- If trade-offs require user input, flag them clearly and set `next_action` to `"escalate_to_user"`.
````

### 5.2 `Explorer` Dispatch Template

````markdown
**Task ID:** {{task_id}}
**Parent Task ID:** {{parent_task_id}}
**Attempt:** {{attempt}}
**Branch:** {{branch}}

**Search Objective:**
Locate {{target_concept_or_symbols}} within {{search_scope}}.

**Required Outputs:**
- Exact file paths and relevant line ranges (`start_line`–`end_line`).
- Verbatim, unique code anchors (`oldString` candidates) with enough surrounding lines to prevent duplicate matches.
- A dense summary of dependencies, callers, or structural relationships relevant to the objective.

**Constraints:**
- Read-only operations only (`grep`, `glob`, file read).
- Exclude boilerplate, lockfiles, and unrelated directories unless explicitly scoped.
- Keep `summary` under 3 sentences; place structured file maps and verbatim snippets inside `data`.
````

### 5.3 `Editor` Dispatch Template

````markdown
**Task ID:** {{task_id}}
**Parent Task ID:** {{parent_task_id}}
**Attempt:** {{attempt}}
**Branch:** {{branch}}

**Target File:** `{{file_path}}`
**Edit Goal:** {{short_edit_description}}

**Instruction:**
Locate the exact block under **Find** in `{{file_path}}` and replace it with the block under **Replace With**. Read surrounding lines only if needed to confirm anchor uniqueness.

**Find (`oldString`):**
```{{lang}}
{{old_string}}
```

**Replace With (`newString`):**
```{{lang}}
{{new_string}}
```

**Constraints:**
- Apply only this replacement; do not refactor, reformat, or modify adjacent code.
- If `oldString` is not found or matches more than once, abort immediately and return `status: "error"`, `next_action: "continue"`, and error code `"anchor_not_found"` or `"ambiguous_anchor"`.
- Record `{{file_path}}` in `touched_files` and include a compact diff or confirmation in `data`.
````

### 5.4 `Git Manager` Dispatch Template

````markdown
**Task ID:** {{task_id}}
**Parent Task ID:** {{parent_task_id}}
**Attempt:** {{attempt}}

**Operation Mode:** {{mode}}
**Base Branch:** {{base_branch}}
**Feature Branch:** {{feature_branch}}
**Touched Files:** {{touched_files_list}}

**Context for Commit / Merge:**
{{change_summary}}

**Instructions by Mode:**
- If `create_branch`: Verify clean working state, create `{{feature_branch}}` from `{{base_branch}}`, and check it out.
- If `commit_and_push`: Inspect `git status` and `git diff` for `{{touched_files_list}}`, stage only those files, generate a commit message strictly following the **Commit Message Format** below, commit, and push `{{feature_branch}}` to origin.
- If `merge_and_cleanup`: Confirm `{{feature_branch}}` is ready, merge into `{{base_branch}}`, push `{{base_branch}}`, and delete `{{feature_branch}}` locally and remotely.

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

**Constraints:**
- Execute git CLI commands only; never edit file contents directly.
- Never force-push or commit directly to `{{base_branch}}`.
- Record the exact commit hash and generated commit message in `data`.
- If a merge conflict or dirty tree blocks execution, stop immediately and return `status: "blocked"`, `next_action: "consult_advisor"`, and error code `"git_conflict"` or `"dirty_worktree"`.
````

### 5.5 `Tester` Dispatch Template

````markdown
**Task ID:** {{task_id}}
**Parent Task ID:** {{parent_task_id}}
**Attempt:** {{attempt}}
**Branch:** {{branch}}

**Test Scope:** {{test_scope}}
**Command(s) to Run:**
```bash
{{test_commands}}
```
**Recently Modified Files:** {{touched_files_list}}

**Instructions:**
Run the specified test command(s) and parse the execution results.

**Constraints:**
- Do not modify source files or test files.
- If all tests pass, return `status: "ok"` and set `next_action` to `"ready_to_merge"` (if full suite) or `"continue"` (if targeted).
- If any test fails, return `status: "error"`, set `next_action` to `"retry"` (or `"consult_advisor"` if failure indicates a deeper design issue), and include failing test names, file/line references, and trimmed assertion/stack traces in `data`.
````

---

## 6. Pre-Dispatch Validation Checklist (`Orchestrator`)

Before rendering and dispatching any template, the `Orchestrator` runtime should enforce:
- **Common fields:** `task_id` is unique, `attempt >= 1`, and `attempt <= max_retries`.
- **`Editor`:** `file_path` is non-empty, `old_string` is non-empty, `old_string != new_string`, and `branch != base_branch`.
- **`Git Manager`:** `mode` is one of `create_branch | commit_and_push | merge_and_cleanup`; `touched_files_list` is non-empty when `mode == "commit_and_push"`.
- **`Tester`:** `test_scope` is explicitly `"targeted"` or `"full_suite"`.

---

## 7. Standard End-to-End Execution Flow

1. **Intake & Planning:** `Orchestrator` receives the user request. For non-trivial tasks, `Orchestrator` dispatches `Explorer` to map relevant code and `Advisor` (single or parallel) to produce an implementation plan.
2. **Branch Setup:** `Orchestrator` calls `Git Manager` (`mode: "create_branch"`) to isolate work on a feature branch.
3. **Code Modification:** `Orchestrator` dispatches one or more `Editor` calls using exact anchors from `Explorer` and instructions from `Advisor`.
4. **Verification Loop:** `Orchestrator` runs `Tester` (`test_scope: "targeted"`).
   - On failure (`next_action: "retry"`): `Orchestrator` routes diagnostics to `Advisor` (if needed) and `Editor`, incrementing `attempt` up to the retry cap.
   - On pass: `Orchestrator` runs `Tester` (`test_scope: "full_suite"`).
5. **Commit, Merge & Cleanup:**
   - `Orchestrator` calls `Git Manager` (`mode: "commit_and_push"`) with `touched_files` and a summary of changes.
   - Once `Tester` returns `next_action: "ready_to_merge"`, `Orchestrator` calls `Git Manager` (`mode: "merge_and_cleanup"`) to merge into `base_branch` and delete the feature branch.
6. **Final Report:** `Orchestrator` summarizes the completed task and commit details for the user.

---

## 8. Remaining Implementation Tasks for Local Coding Agent

- [ ] Implement static system prompts for `Orchestrator` and all 5 subagents enforcing tool allowlists and JSON schema output.
- [ ] Build the template renderer and pre-dispatch parameter validator in the `Orchestrator` runtime.
- [ ] Implement JSON schema validation on subagent responses with automatic malformed-output recovery.
- [ ] Wire up parallel dispatch support (`parent_task_id` tracking) for `Advisor`, `Explorer`, and non-overlapping `Editor` tasks.
- [ ] Configure `max_retries` and escalation handlers (`consult_advisor` / `escalate_to_user`).