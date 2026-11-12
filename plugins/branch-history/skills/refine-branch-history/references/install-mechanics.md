# Install mechanics

Read before preparing installation. All commands below run from the relevant worktree root. Uppercase names stand for recorded object IDs, refs, or absolute paths; substitute their values and quote paths for the active shell.

## Snapshot before reconciliation

Keep the original-tip backup and the verified new tip under uniquely named refs. A tip backup contains no uncommitted work. Keep a separate recovery directory outside both worktrees until the user releases it.

Record the symbolic branch ref, tip, index tree, and a byte-for-byte copy of the index at `git rev-parse --git-path index`, including any shared-index backing file. Save the two layers separately:

```sh
git diff --cached --binary --full-index --no-ext-diff --no-textconv ORIGINAL_TIP -- > STAGED_PATCH
git diff --binary --full-index --no-ext-diff --no-textconv -- > UNSTAGED_PATCH
```

Also save a raw filesystem snapshot of tracked and untracked files, including deletions, file types, executable bits, and symlink targets. Use NUL-delimited path inventories and content hashes, not status output or timestamps alone. Patches and Git trees can normalize bytes through filters; they do not replace this raw recovery copy. Inventory ignored paths that installation could overwrite and preserve them too. Never run `git clean` as part of installation.

Capture and compare the state again after snapshotting. If the branch, index, or files changed during capture, discard the inconsistent capture and repeat when writes have stopped. Unmerged indexes, intent-to-add entries, sparse/skip-worktree state, dirty submodules, or non-round-tripping filters need a preservation method specific to that state. Do not normalize them through the ordinary recipe below; retain the result without installing until preservation is verified.

## Rehearse both layers

If the original and new tip trees are equal, leave the index and files untouched: only the branch ref needs updating. Still snapshot and check for concurrent changes.

For different trees, create a separate detached preview worktree at `NEW_TIP`. Apply the staged patch there, skipping an empty patch:

```sh
git apply --3way --index STAGED_PATCH
git write-tree
```

Record that tree as `PREPARED_INDEX_TREE`. The preview index and files now represent the new tip plus staged work. Next apply the unstaged patch, again skipping an empty patch:

```sh
git apply --3way --index UNSTAGED_PATCH
git write-tree
```

Record this second tree as `PREPARED_WORKTREE_TREE`, then restore only the preview index:

```sh
git read-tree PREPARED_INDEX_TREE
```

The preview now has the intended staged and unstaged layers. Keep both prepared trees reachable under uniquely named recovery refs so garbage collection cannot discard them. Review `NEW_TIP` to `PREPARED_INDEX_TREE` as staged work, and `PREPARED_INDEX_TREE` to `PREPARED_WORKTREE_TREE` as unstaged work. Check both against their original patches, accounting explicitly for upstream changes. A successful three-way application alone does not prove semantic preservation. Do not stage untracked files into either tree.

If either application conflicts, stop before changing the original checkout or branch. Preserve the patches, raw snapshot, preview, and result ref. Resolve only when the intended local changes are clear and authorized, then verify both layers again; otherwise report the unresolved overlap. Check untracked and ignored paths in the original checkout for collisions with every planned write, including file/directory and symlink collisions. A collision blocks installation until the affected files have a verified preservation plan.

## Install the prepared state

The ref compare-and-swap protects only the branch pointer. Git has no transaction that also excludes arbitrary editor writes to worktree files. Require a quiet checkout with no concurrent Git operations or file writers throughout installation; if that cannot be established, leave the verified result on its separate ref and report why installation is pending.

Immediately recheck the symbolic branch, original tip, index, raw file contents, and path inventories against the snapshot. Any drift stops installation and requires reassessment. With unchanged state, update the branch using the expected old value:

```sh
git update-ref BRANCH_REF NEW_TIP ORIGINAL_TIP
```

If the compare-and-swap fails, do not touch the index or files. If tip trees are equal, installation is complete after verifying the unchanged local state. Otherwise, materialize the rehearsed tracked state, then restore its staging boundary:

```sh
git restore --source=PREPARED_WORKTREE_TREE --staged --worktree -- .
git read-tree PREPARED_INDEX_TREE
```

These operations deliberately update the checkout during installation only. Do not substitute a hard or mixed reset: a hard reset discards local tracked edits, and a mixed reset loses staging distinctions. Untracked and ignored files must remain intact.

## Verify or recover

Verify the branch points to `NEW_TIP`, the index tree equals `PREPARED_INDEX_TREE`, and the tracked working content matches the preview, including modes and symlinks. Compare untracked and affected ignored files with their raw snapshots. Finish clean when starting clean; otherwise report the verified staged and unstaged layers and any upstream-equivalent local edits that became redundant.

If an operation fails after the ref update, stop further writes. Keep all recovery artifacts and record which operations completed. Before rollback, snapshot any newly observed state and establish that no concurrent work would be overwritten. Only then reverse the branch update with `git update-ref BRANCH_REF ORIGINAL_TIP NEW_TIP` and restore the original index and raw filesystem snapshot, removing only paths proven to have been created by this installation. If the reverse compare-and-swap fails or new work cannot be distinguished, leave the state intact and report recovery as pending. Never use an unconditional reset as recovery.

Report the backup ref, verified-result ref, recovery directory, and any unfinished installation or recovery steps. Keep the backup and recovery artifacts until the user says otherwise.
