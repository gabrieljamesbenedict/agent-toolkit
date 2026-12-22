# Simplified Git Flow (`main` + `dev`)

Standardize Git branching, pull requests, releases, hotfixes, and parallel subagent work using the two-branch model (`main` for production, `dev` for integration/staging).

## Core Branching Model

- **`main`** (long-lived, protected): Production record. Every commit reflects a stable, released state (tag releases, e.g., `v1.2.0`). Never commit directly to `main`.
- **`dev`** (long-lived, protected): Integration and staging branch. Default target for completed features. Never force-push or delete.
- **`feature/*`** (short-lived): Branched from `dev`, merged back into `dev` via Pull Request (PR), deleted after merge.
- **`hotfix/*`** (short-lived, urgent production fixes only): Branched from `main`, merged into **`main` AND back into `dev`**, deleted after merge.
- *(Optional escalation)* **`release/*`**: Only when formal QA freezes or multi-version support are needed; cut from `dev`, stabilize, merge into both `main` and `dev`.

## Standard Workflows

### 1. Feature Development
1. Sync `dev`: `git switch dev && git pull origin dev`
2. Create branch: `git switch -c feature/<short-description>`
3. Commit iteratively and push: `git push -u origin feature/<short-description>`
4. Open a PR targeting `dev` (not `main`).
5. Keep branch synced with `dev` (private branches only): `git fetch origin && git rebase origin/dev`
6. Merge via **Squash and merge** (default for clean single-commit feature history) or `--no-ff` merge commit if preserving individual commits matters. Delete the feature branch on merge.

### 2. Promoting `dev` to `main` (Release)
1. Ensure CI checks pass on `dev`.
2. Open a PR from `dev` targeting `main`.
3. Merge using a merge commit (preserves release boundary) or squash if consistently preferred by the repo.
4. Tag the release on `main`: `git tag -a vX.Y.Z -m "Release vX.Y.Z" && git push origin vX.Y.Z`

### 3. Hotfix (Urgent Production Bug)
1. Branch from `main`: `git switch main && git pull origin main && git switch -c hotfix/<short-description>`
2. Fix, test, and open a PR targeting `main`.
3. Merge into `main` and tag a patch release.
4. **Prevent branch drift:** Immediately merge or cherry-pick the hotfix back into `dev`.

### 4. Parallel Subagents on Separate Branches
- When delegating multiple independent features to subagents simultaneously, give each editing subagent an isolated workspace (`Workspace: "share"` or `"branch"`) and its own `feature/<short-description>` branch cut from `dev` so concurrent edits and commits never collide.
- Integrate each verified branch back into `dev` (squash or `--no-ff`).

## Agent Constraints & Do-Not-Do Rules

- Do not commit or push directly to `main` or `dev`.
- Do not rebase shared branches (`main`, `dev`).
- Do not leave `hotfix/*` changes exclusively on `main` — always propagate back to `dev`.
- Default new PR targets to `dev` unless explicitly performing a release (`dev` → `main`) or hotfix (`hotfix/*` → `main`).
- Enforce branch protection guardrails where a remote is configured (require PRs, passing CI checks, review approval where applicable, block force-pushes and deletions on `main` and `dev`).
