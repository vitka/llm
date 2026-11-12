# Maintenance

This file is for the maintainer of the skill. Ordinary Rust work does not need it.

## Refresh the pinned books

Run `sync-upstream.sh` only for an explicit upstream-maintenance task. It needs
Bash, `curl`, Python 3 and network access to GitHub. Set `GITHUB_TOKEN` if the
GitHub API rate limit stops it.

The script replaces `upstream/` with the current chapters and licence files of
both books, writes `upstream/PIN.md`, and prints the files that changed.

After a refresh:

1. Read each changed chapter.
2. Reconcile `STYLE.md` and `API-CHECKLIST.md` with the changed chapters. Every
   rule ID in `upstream/api-guidelines/checklist.md` has one entry in
   `API-CHECKLIST.md`.
3. Preserve upstream qualifications. A summary is not stronger than its chapter.
4. Distinguish project policy from source rules.
5. Keep the pinned files unchanged. If a source example conflicts with the Rust
   language, record the correction in `STYLE.md` or `API-CHECKLIST.md`.

Do not report the refresh as done before step 2 is complete.

## Licences

The files in `upstream/style-guide/` and `upstream/api-guidelines/` are copies of
Rust Project text, licensed under MIT or Apache-2.0. The script fetches the
licence files with the chapters. Do not delete them.
