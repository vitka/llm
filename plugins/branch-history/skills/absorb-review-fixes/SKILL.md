---
name: absorb-review-fixes
compatibility: Requires Git 2.32+, a shell, and a writable local repository with worktree support. Git 2.44+ runs autosquash without an interactive todo editor.
description: Fold review fixes into the branch commits that introduced the changed lines, so the series reads as if it was right the first time. Use when the user asks to absorb, fixup, or autosquash review fixes, to put fixes "into the right commits", or to clean up "address review" commits on a branch. The input is fix commits on the branch or uncommitted changes. Placing fixes is in scope; writing them is not.
---

# Absorb Review Fixes

Move each review fix into the commit that introduced the code it changes. Only commit boundaries change: the final tree equals the branch tip after all fixes are committed. If the series itself needs a new grouping, use the `refine-branch-history` skill instead.

## Establish the boundary

1. Read repository instructions. The subject is the branch checked out now. On detached HEAD, ask which branch.
2. Find the base: the merge base with the target branch. Resolve the target from the user's request, repository instructions, refs, and history. Do not fetch or rebase onto a newer target. The original base lets reviewers compare old and new series with `git range-diff`. Rebase onto a new base only on request, as a separate step after verification.
3. Identify the fixes. They come from one or more of these sources:
   - commits on the branch that the user names, or that are clearly review responses ("address review", "fix nits", existing `fixup!` commits);
   - staged changes;
   - unstaged changes to tracked files.
   Ask when it is unclear which commits or local changes are fixes. Untracked files are never fixes unless the user names them.
4. Inspect merge commits in the range. If a merge is present, stop and report: autosquash flattens it. Continue only on explicit request.
5. Record: branch ref, original tip, upstream tip if any, base, and the fix commits. Pin all of them by object ID.

Authorization: a request to absorb or autosquash fixes authorizes local commits and the local rewrite. A request for a plan or a review leaves refs untouched. Remote refs are never touched. Force-push is the user's decision; give the command, do not run it.

## Two modes

- **squash** (default): fold the fixes into their targets and update the branch.
- **mark**: leave `fixup!` commits on top of the branch and stop. Use this when the user asks for it, or when repository instructions or the review platform want fixups kept visible until approval. A later squash run uses these commits as input.

## Assign each hunk a target

Split every fix into hunks and assign each hunk independently. A fix commit can feed several targets.

1. Extract each committed fix against its own parent, including renames, modes and binaries. Use that parent as `SOURCE_PARENT`; for uncommitted fixes use the original tip. For a hunk that changes or deletes lines, blame its old-side lines in that source revision:

   ```sh
   git blame -s -L START,END BASE..SOURCE_PARENT -- PATH
   ```

   Boundary lines (prefix `^`) come from the base, not from the branch. If blame points to another fix commit, trace that fix back through its parent, mapping line numbers and paths at each step, until a retained commit owns the concern. Never target a fix commit that will be removed. Resolve existing `fixup!`, `squash!`, and `amend!` targets first; reuse an unambiguous intended target after checking its diff.
2. For a hunk that only adds lines, blame the adjacent lines and the enclosing function or block, then confirm the choice by reading the target commit's diff.
3. Blame is a draft. Confirm every assignment by meaning:
   - The target commit must contain the code the fix refers to. A fix that uses a symbol, test fixture, or setting introduced later belongs to that later commit, or to the earliest commit where it is valid.
   - When one hunk touches lines from several commits, split it by line if the parts are independent. Otherwise assign it to the latest of those commits.
   - A fix to a test goes with the behavior commit that the test verifies.
   - A fix to a commit message is a `--fixup=reword:` target and no content change.
4. Keep a hunk as a standalone commit when its lines come from the base, when no commit in the range owns the concern, or when it is a new change, not a correction. Give that commit a real subject. Report each one.
5. Address every fixup by full hash: `fixup! TARGET_FULL_HASH`. Autosquash matches `fixup! SUBJECT` to the first commit with that subject, so a repeated subject sends the fix to the wrong commit. The only exception: in mark mode, when the target subject is unique in the range, use `git commit --fixup=TARGET_HASH` so reviewers can read the subject.

Show the assignment table (hunk, target commit, reason) before you make commits when any assignment needed judgment. Proceed without waiting unless a product decision outside the request is needed.

## Commit uncommitted fixes

Do this step only if fixes are uncommitted. It makes every fix a commit, so the rewrite never changes the tree and the index and working files stay valid.

1. If the index contains staged changes that are not fixes, stop. Ask the user to commit or unstage them. If it contains only staged fixes, unstage them with `git restore --staged -- PATHS`; working files do not change.
2. In the user's checkout, for each target, stage only the hunks assigned to it and commit:

   ```sh
   git diff --binary --full-index --no-ext-diff --no-textconv HEAD -- PATHS > ALL_FIXES_PATCH
   # Build TARGET_PATCH from the hunks assigned to this target, with context.
   git apply --cached TARGET_PATCH
   git commit -m "fixup! TARGET_FULL_HASH"
   ```

   Standalone hunks get their own commit with a real subject. Before each commit, check that `git diff --cached` contains exactly the assigned hunks.
3. After the last commit, the staged diff is empty and the unstaged diff contains only the user's remaining non-fix work.

In mark mode with no other fix commits to convert, stop here and go to the handoff.

## Construct the rewrite

Record the branch tip now as `FIXED_TIP`. Create a uniquely named backup ref at it. Refuse to overwrite an existing ref. Report its name at handoff.

Work in a detached worktree. Do not reset, stash, or check out in the user's checkout. Uppercase names below stand for recorded IDs or paths; substitute and quote them for the active shell.

1. Turn every fix commit that is not already `fixup! TARGET_FULL_HASH` into per-target fixups. Apply each fix commit's complete delta exactly once, split by the assignment table, in source order. The pieces for one fix commit must end at that commit's tree. A fix commit that also contains unrelated changes keeps them as a separate ordinary commit. Keep message-only corrections as `--fixup=reword:`.
   - **Fixes on top** (common case): all fix commits come after the last retained commit `LAST_RETAINED`. Start the worktree at `LAST_RETAINED` and create the fixups there. Retained commits keep their IDs.
   - **Fixes in between**: start the worktree at `BASE`. Replay each retained commit with `git cherry-pick --ff` and record its new ID. Put the fixups in place of each fix commit. Address fixups to the new IDs. Do not replay the original fix commit as well.
2. Record the tip as `FIXUP_TIP`. Require `git diff --exit-code FIXED_TIP FIXUP_TIP`. On mismatch, repair construction. In mark mode, set `NEW_TIP` to `FIXUP_TIP` and go to verification.
3. Squash in place onto the recorded base. Disable updates to other branches, including when `rebase.updateRefs=true`:

   ```sh
   git -c rebase.updateRefs=false rebase --autosquash --onto BASE BASE
   ```

   The configuration override works on Git versions without `--no-update-refs`. On Git older than 2.44, add `--interactive` and set `GIT_SEQUENCE_EDITOR=:` to accept the generated todo list. Record the tip as `NEW_TIP`.
4. A conflict can indicate dependencies, changed context, a rename, or interacting fixes. Abort and inspect the source and target before changing an assignment. Rebuild from step 1 after correcting the cause; do not append a second copy of the fixups. Do not invent content to resolve a conflict. If no valid placement is found, keep the result and report the blocker.

Preserve author metadata and trailers of the target commits. A fixup adds no co-author unless the user asks. Follow repository signing requirements.

## Verify the result

Tree equality is the main invariant:

```sh
git diff --exit-code FIXED_TIP NEW_TIP
```

Squash mode also checks:

- `git range-diff BASE..FIXED_TIP BASE..NEW_TIP`: every changed commit changes only by its assigned hunks. No commit disappears unless all its content was a fix.
- No `fixup!`, `squash!`, or `amend!` subject remains in `BASE..NEW_TIP`.
- Each changed intermediate commit is coherent: run project tests or syntax checks on the commits that received fixes, and on the commits after them that the fix could break. State which revisions were tested. A green tip validates only the tip.

Mark mode checks instead that the autosquash command from construction step 3 succeeds without conflicts in a separate throwaway worktree at `NEW_TIP`.

On failure, repair the series before updating the branch. Keep the backup until the user releases it.

## Update the branch

Because the trees are equal, the user's index and working files stay valid; only the branch ref moves. Confirm the checkout is still on the recorded branch, then update it with its expected old value:

```sh
git update-ref BRANCH_REF NEW_TIP FIXED_TIP
```

If this fails, the branch moved during the work. Leave everything untouched, keep `NEW_TIP` under a unique ref, and report. Remove the temporary worktrees.

## Handoff

Report:

- The assignment table: hunk, target commit, reason. Mark standalone commits and why.
- Original tip, fixed tip, new tip, base, and backup ref.
- Tree check result, range-diff summary, and the revisions tested.
- Remaining uncommitted work, if any.
- The force-push command, if the branch has an upstream, using the recorded upstream tip as the lease: `git push --force-with-lease=BRANCH:UPSTREAM_TIP REMOTE BRANCH`. Do not run it.
