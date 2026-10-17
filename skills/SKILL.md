---
name: git-commit
description: Use when the user wants to commit changes. Analyze unstaged or untracked changes, then commit them following conventional commit standards.
version: 1.0.0
author: Gabriel James Benedict
autoinvoke: true
---

## Instructions
1. Run `git status` and `git diff` to analyze all unstaged or untracked changes.
2. Group related changes logically.
3. Propose the commit groups and messages for user approval. Do not commit yet.
4. Once approved, run `git add <files>` followed by `git commit` for each group.
5. Present all commits in a clean and orderly fashion; don't say anything else.

## Commit Instructions
* Use this format for creating commit messages:\
  \<type\>: \<description\>\
  \[optional body\]\
  \[optional footer\]
* For commit types, use the following:\
  feat - A new feature
  fix - A bug fix
  refactor - A code change that neither fixes a bug nor adds a feature
* Feel free to use other commit types if the case fits (i.e., style, docs, build)
* Use an imperative voice for the commit message.
* Try to keep the body in one sentence; if unable, use a list format instead to detail all changes.
* If commit introduces backwards incompatiblity, add BREAKING CHANGE to the footer and detail tersely why.