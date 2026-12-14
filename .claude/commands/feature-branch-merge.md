---
description: Commit, push, verify and merge feature branch into main
argument-hint: "[feature-branch-name]"
allowed-tools: Read, Grep, Glob, Bash(git:*)
---

Ensure that all local code changes are committed and pushed to the remote feature branch, verify that the branch is up to date, and then merge all feature branch changes into main.

User input: $ARGUMENTS

## Step 1 — Identify the current branch

1. Run `git branch --show-current`.
2. Identify the current branch.
3. If the user provided a branch name in `$ARGUMENTS`, verify that it matches the current branch.
4. If no branch name was provided, use the current branch.
5. If the current branch is `main` or `master`, stop and report:

"You are currently on the main branch. Please switch to a feature branch before running this command."

## Step 2 — Check for local changes

Run:

`git status --short`

Check for:

- Modified tracked files.
- Newly created untracked files.
- Deleted files.
- Staged changes.
- Other pending changes.

If changes exist:

1. Review the changed files.
2. Do not include sensitive files such as `.env`, credentials, API keys, private keys, or local secrets.
3. Do not include generated files, dependencies, build artifacts or unrelated files unless they are intentionally part of the feature.
4. Stage the relevant feature changes using `git add`.
5. Commit the changes with a meaningful commit message describing the work.

Example:

`git add <relevant-files>`

`git commit -m "feat: implement feature updates"`

Do not use `git add .` or `git add -A` without first reviewing all affected files.

If there are no local changes, proceed to the next step.

If changes cannot be safely classified or contain sensitive information, stop and ask the user.

## Step 3 — Fetch and synchronize the feature branch

Run:

`git fetch origin`

Check whether the remote feature branch exists.

Compare the local feature branch with its remote counterpart.

Handle the following cases:

**Case A: Local branch is ahead of remote**

Push the committed changes:

`git push origin <feature-branch-name>`

**Case B: Local branch is behind remote**

Safely fast-forward the local feature branch if possible.

If it cannot be fast-forwarded, stop and report the issue.

**Case C: Local branch and remote have diverged**

Stop and ask the user to resolve the divergence. Do not force push or overwrite remote commits.

**Case D: Local branch and remote are synchronized**

Proceed.

If the remote feature branch does not exist:

- Do not assume that it is safe to create a new remote branch.
- Ask the user for confirmation before publishing it.

## Step 4 — Verify feature branch is fully pushed

After committing and pushing:

1. Run `git fetch origin`.
2. Compare local feature branch with `origin/<feature-branch-name>`.
3. Confirm that both branches point to the same commit.
4. Confirm that no intended local changes remain uncommitted.
5. Confirm that all intended feature changes are pushed.

If any changes remain unpushed or uncommitted, stop and report the issue.

Do not proceed until the feature branch is synchronized with the remote.

## Step 5 — Identify and verify main branch

1. Check whether the repository uses `main` or `master`.
2. Use `main` if it exists; otherwise use `master`.
3. Verify that the corresponding remote branch exists.
4. Fetch the latest remote main branch.

Compare the feature branch against the latest remote main branch.

Identify:

- Commits present in feature but not main.
- Commits present in main but not feature.
- Files changed between the branches.
- Whether the feature branch has already been merged.

If all feature commits are already present in main, report:

"All commits from this feature branch are already present in main. No merge is required."

Do not merge unrelated changes automatically.

## Step 6 — Switch to main and update it

Before switching:

1. Confirm that the working tree is clean.
2. Ensure the feature branch has been pushed successfully.
3. Switch to the main branch.

Run:

`git switch main`

Update the local main branch:

`git merge --ff-only origin/main`

If the repository uses master, use master instead.

If fast-forward is not possible, stop and report the issue. Do not reset or overwrite existing work.

## Step 7 — Merge feature branch into main

Merge the feature branch:

`git merge --no-ff <feature-branch-name>`

If merge conflicts occur:

1. Do not resolve them automatically.
2. Do not discard either branch's changes.
3. Report the conflicting files.
4. Ask the user to resolve the conflicts.

If the merge succeeds, proceed to verification.

## Step 8 — Verify the merge

Run:

`git status`

`git log -1 --oneline`

Verify:

1. The merge commit exists.
2. All commits from the feature branch are reachable from main.
3. The working tree is clean.
4. The expected feature changes are present in main.

Do not claim success if any verification fails.

## Step 9 — Push main to remote

Ask the user for explicit confirmation before pushing main.

After confirmation, run:

`git push origin main`

Use master if that is the repository's main branch.

If the push fails:

- Do not force push.
- Report the error.
- Preserve the local merge commit.
- Ask the user to resolve the issue.

## Step 10 — Final output

Print the following summary:

**Merge Status: SUCCESSFUL**

- Source branch: `<feature-branch-name>`
- Target branch: `main`
- Local changes committed: Yes / No
- Feature branch changes pushed: Yes
- Feature branch synchronized: Yes
- Latest main changes fetched: Yes
- Merge conflicts: None
- Merge verification: Successful
- Main pushed to remote: Yes / No

Final confirmation:

"All code changes from the feature branch `<feature-branch-name>` have been committed, pushed to the remote feature branch, and successfully merged into the main branch."

Only report SUCCESSFUL after all local merge and verification steps have completed.

If main has not been pushed, explicitly state:

"The merge is successful locally, but the updated main branch has not yet been pushed to the remote repository."