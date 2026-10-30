---
name: refine-branch-history
compatibility: Requires Git, a shell, a writable local repository with worktree support, and network access to fetch the target branch.
description: Rewrite the current Git branch into focused, reviewable local commits, rebased onto the freshly fetched target branch. Use whenever the user asks to split, regroup, or reorder the commits on a branch, to separate comments, variables, refactors, behavior changes, tests, or docs into their own commits, or to refine the branch. Rewrite history only, code refactoring is out of scope.
---

# Refine Branch History

Rewrite the current branch into a commit series a reviewer can read in dependency order. The final tree stays identical to the original except for authorized content edits and target-branch integration. Split first, rebase second, verify each separately. Let the diff decide the number of commits.

## Establish the boundary

1. Read repository instructions. The rewrite subject is the branch checked out now. On detached HEAD, ask which branch.
2. Inspect status, merge base, commit graph, upstream, and the complete diff including renames, file modes, and binaries.
3. Resolve the target branch from the user's request, repository instructions, refs, and history. A tracking branch is only a hint. Ask only when the target stays unclear or competing bases change the scope.
4. Fetch the exact target ref from its authoritative remote and record the result at once: `git fetch REMOTE refs/heads/TARGET && git rev-parse FETCH_HEAD`. A cached remote-tracking ref is stale by assumption. If the fetch fails, report the blocker.
5. Separate the original fork point (source boundary) from the fetched tip (destination). Rebase onto the fetched tip unless the user requires the original base or repository constraints justify it; state any exception.
6. Scope is every commit from the original base to the current local tip unless the user narrows it. An upstream tip does not limit it. Leave other branches and the local target branch where they are.
7. Inspect merge commits before choosing a linear rewrite. Flattening removes merge topology, but rebuilding from the original final tree can preserve conflict resolutions and merge-only edits. Account for that content explicitly. Preserve topology when required; recreating merges during rebase still requires checking and reapplying their resolutions.
8. Keep staged, unstaged, and untracked work out of the rewrite and intact. During construction, use an isolated worktree or temporary index without resetting or stashing the user's checkout. Installation may update its tracked files and index only through the verified preservation procedure in [references/install-mechanics.md](references/install-mechanics.md).

Record before construction: branch ref, original tip and its tree ID; original base, target remote/ref, fetched tip; exact commit range and exclusions; starting index/worktree state; authorized content edits; destination base.

Authorization: a request to split or rewrite history authorizes the local rewrite. Explain grouping, destination base, and scope assumptions briefly and proceed. A request for a plan or review alone leaves refs untouched. Remote refs are never touched.

Review requests: review the aggregate change before construction, including comments, docs, and names the change invalidates. Report findings with evidence. Fix only within the authorized scope, and fold each fix into the commit that makes it necessary. Findings from an ordinary split stay findings; they authorize nothing.

## Design the commit series

Use these boundaries when the diff supports them:

| Concern | Reviewable boundary |
| --- | --- |
| Comments and descriptions | Comments, docstrings, and display text with no executable changes. |
| Variables and configuration | Shared defaults, names, and settings; required callers stay compatible. |
| Mechanical changes | Moves, renames, helper extraction, or API migration understandable on their own. |
| Behavior | One coherent behavior change per commit, with its tests. |
| Test infrastructure | Shared fixtures, runners, or CI restructuring independent of feature behavior. |
| Documentation | README and usage changes, with or after the interface they describe. |

- Prefer a few coherent commits over one per file. Split hunks when a file mixes concerns. Keep renames detectable.
- Drop abandoned steps that later edits erased. Keep a temporary compatibility step only when an intermediate commit needs it, and say why.
- Prerequisites before consumers. A variables-only commit may add new settings beside old ones; remove the old ones when their callers migrate. If a separate variables commit would break the build or need throwaway shims, merge it with the dependent migration and explain.
- Tests and changed expectations travel with the behavior they verify. Every earlier commit still passes with the fixtures it has.
- Broad comment rewrites get their own commit, first or last, whichever gives fewer conflicts and no misleading intermediate docs.
- Reuse existing commit messages where the split permits. New subjects name the actual change and follow repository conventions; add a body only for rationale, dependencies, or non-obvious behavior.
- Keep authorship and trailers with the content they describe. Splitting alone adds no coauthor; apply each trailer by its meaning rather than copying all trailers to all commits.

## Construct the rewrite

Create a uniquely named backup ref at the original tip before touching the branch; refuse to overwrite an existing backup. Report its name at handoff.

Build in a detached worktree at the original base with selective staging or scripted edits and ordinary commits, so hooks run. Interactive rebase suits simple splits; a temporary index with `commit-tree` suits the rest, followed by the checks plumbing bypasses. Restore a whole file from the original tip only when its entire change belongs in that commit. Preserve exact blob bytes, executable bits, symlinks, submodule entries, and binary content. Git objects are the only source of truth; check any cached snapshot against them before use. Preserve author metadata and follow repository signing requirements.

Construct and verify the split on the original base first and record its tip as `SPLIT_TIP`. Then rebase the verified series onto the recorded destination, keeping `SPLIT_TIP` for comparison, so requested edits stay separate from target-branch integration. Inspect every conflict and every commit dropped as already upstream; feature behavior survives both. Ask only when a product decision outside the request is needed.

Review each intermediate diff by hand. Automated hunk grouping is a draft: adjacent comments and code, renamed files, and moved functions need semantic review.

## Verify the result

Split on the original base, history only: tree IDs are equal.

```sh
git rev-parse ORIGINAL_TIP^{tree} SPLIT_TIP^{tree}
git diff --exit-code ORIGINAL_TIP SPLIT_TIP
```

Use the recorded object IDs. Tree equality proves content, paths, and modes; it says nothing about intermediate commits.

Authorized content edits: `git diff ORIGINAL_TIP SPLIT_TIP` contains exactly those edits. Where practical, build the expected tree from the original tip plus the authorized edits and require the split tip to match it. The expected tree never derives from the split itself.

Rebase: `git range-diff ORIGINAL_BASE..SPLIT_TIP DESTINATION_BASE..NEW_TIP`, then inspect the aggregate diff against the destination and account for conflict resolutions and upstream-equivalent changes. Range-diff is review evidence, not proof. Target-branch changes legitimately alter the tree, so tree equality across bases is no requirement. If the base did not change, the split invariant is the final check.

Every commit:

- Count, order, parent chain, and attachment to the destination base match the plan. Review each diff and run whitespace checks.
- Each intermediate commit is coherent: imports resolve, renamed symbols have definitions and callers together, fixtures match the interface at that commit.
- Run project tests or syntax checks on the revisions where the split or rebase could break something, and state which revisions were tested. A green final tip validates only the final tip.
- Read [references/verification-pitfalls.md](references/verification-pitfalls.md) when tooling is missing, a commit is comments-only, or you are choosing which checks a rebase needs.

On failure, repair the series before installing. If the ref is already updated, preserve any new work before restoring. Keep the backup until the user says otherwise.

## Install the local result

Read [references/install-mechanics.md](references/install-mechanics.md) before preparing installation. Snapshot local work and rehearse reconciliation against the new tip in isolation before changing the branch. Immediately before installation, confirm the original checkout is still on the recorded branch with unchanged ref, index, and worktree. If anything changed, stop installation and reassess; do not overwrite or switch the new state. Install only when reconciliation is verified and concurrent writes can be excluded. Otherwise retain the verified result and recovery artifacts and report the blocker. Finish clean when starting clean; otherwise the preserved local work and its staging distinctions survive against the new tip.

## Handoff

Report:

- Commit breakdown; original and new local tips.
- Original base, fetched target tip, destination, rewritten range.
- Split invariant result, authorized edits, rebase review findings.
- Checks run with tested revisions, fallback coverage, omissions.
- Backup ref and final index/worktree state.

Then write a ready-to-use MR/PR description from the final diff against the destination base: substantive changes, purpose, resulting behavior, validation and limitations, as a short paragraph or a few bullets following any repository template. Write for a reviewer without chat context; rewrite mechanics, backup refs, and abandoned approaches stay out.
