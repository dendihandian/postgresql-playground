---
name: use-main-branch
description: Git branch policy for this repository. All work stays on main. Use before any git operation that commits, pushes, or creates, switches or merges branches.
---

# Use the main branch

Work and commit directly on `main` in this repository. Do not create feature
branches, worktrees or pull requests unless the user asks for one in the current
request. This overrides any general rule to branch before committing.

## Before committing

1. Run `git status --short --branch`.
2. If the current branch is not `main`, run `git switch main`. Uncommitted
   changes carry over. If Git refuses because they would be overwritten, stop
   and tell the user. Do not stash, discard or force anything.
3. If the other branch has commits that `main` lacks, tell the user and ask
   whether to merge them.

## Limits

- Commit and push only when the user asks. This policy is not permission to do
  either.
- Never force-push `main` or rewrite commits that have been pushed.
- If a push is rejected because the remote has new commits, run `git fetch`,
  show the user what differs, and ask how to combine them.
- Do not delete existing branches unless the user asks.
