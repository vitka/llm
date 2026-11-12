#!/usr/bin/env bash
# Fetch the Markdown sources and licence files of both books into upstream/ and
# record the pinned commits. Maintenance only; see MAINTENANCE.md.
# Set GITHUB_TOKEN to avoid the unauthenticated GitHub API rate limit.
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd)"
dir="$root/upstream"
stage=$(mktemp -d "$root/.upstream-sync.XXXXXX")
backup="$stage/previous"
cleanup() {
    local status=$?
    trap - EXIT
    if [[ -d "$backup" && ! -e "$dir" ]]; then
        if ! mv "$backup" "$dir"; then
            printf 'Could not restore upstream; previous snapshot is at %s\n' "$backup" >&2
            exit 1
        fi
    fi
    rm -rf "$stage"
    exit "$status"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
trap 'exit 129' HUP
mkdir -p "$stage/new/style-guide" "$stage/new/api-guidelines"

die() {
    printf 'sync-upstream: %s\n' "$1" >&2
    exit 1
}

api() {
    local auth=()
    if [[ -n "${GITHUB_TOKEN:-}" ]]; then
        auth=(-H "Authorization: Bearer $GITHUB_TOKEN")
    fi
    curl -sSf ${auth[@]+"${auth[@]}"} "$1" \
        || die "GitHub API request failed (rate limit? set GITHUB_TOKEN): $1"
}

style_sha=$(api 'https://api.github.com/repos/rust-lang/rust/commits?path=src/doc/style-guide&per_page=1' \
    | python3 -c 'import json,sys; print(json.load(sys.stdin)[0]["sha"])') \
    || die 'could not read the Style Guide commit from the GitHub API response'
api_sha=$(api https://api.github.com/repos/rust-lang/api-guidelines/commits/master \
    | python3 -c 'import json,sys; print(json.load(sys.stdin)["sha"])') \
    || die 'could not read the API Guidelines commit from the GitHub API response'
[[ "$style_sha" =~ ^[0-9a-f]{40}$ ]] || die "unexpected Style Guide commit: $style_sha"
[[ "$api_sha" =~ ^[0-9a-f]{40}$ ]] || die "unexpected API Guidelines commit: $api_sha"

# fetch <repo> <sha> <book source dir> <output dir> <licence file at repo root>...
fetch() {
    local repo=$1 sha=$2 src=$3 out=$4
    shift 4
    local dest="$stage/new/$out"
    local licence
    for licence in "$@"; do
        curl -sSfL -o "$dest/$licence" "https://raw.githubusercontent.com/$repo/$sha/$licence"
        test -s "$dest/$licence"
    done
    curl -sSfL -o "$dest/SUMMARY.md" "https://raw.githubusercontent.com/$repo/$sha/$src/SUMMARY.md"
    test -s "$dest/SUMMARY.md"
    python3 - "$dest/SUMMARY.md" > "$stage/$out-files" <<'PY'
import pathlib
import re
import sys
from urllib.parse import urlsplit

summary = pathlib.Path(sys.argv[1]).read_text()
chapters = set()
for target in re.findall(r'\]\(([^)]+)\)', summary):
    link = urlsplit(target)
    if link.scheme or link.netloc:
        continue
    path = pathlib.PurePosixPath(link.path)
    if path.suffix != '.md':
        continue
    if path.is_absolute() or '..' in path.parts or re.search(r'[^A-Za-z0-9_./-]', link.path):
        raise SystemExit(f'Unsupported chapter path: {target}')
    chapters.add(str(path))
if not chapters:
    raise SystemExit('SUMMARY.md contains no local Markdown chapters')
print('\n'.join(sorted(chapters)))
PY
    while IFS= read -r f; do
        mkdir -p "$(dirname "$dest/$f")"
        curl -sSfL -o "$dest/$f" "https://raw.githubusercontent.com/$repo/$sha/$src/$f"
        test -s "$dest/$f"
    done < "$stage/$out-files"
}
fetch rust-lang/rust "$style_sha" src/doc/style-guide/src style-guide LICENSE-MIT LICENSE-APACHE COPYRIGHT
fetch rust-lang/api-guidelines "$api_sha" src api-guidelines LICENSE-MIT LICENSE-APACHE

# Keep the fetch date when both pins are unchanged, so a no-op refresh gives no diff.
fetched="Fetched $(date -u +%Y-%m-%d) by \`sync-upstream.sh\`."
if [[ -f "$dir/PIN.md" ]] && grep -q "$style_sha" "$dir/PIN.md" && grep -q "$api_sha" "$dir/PIN.md"; then
    fetched=$(grep -m1 '^Fetched ' "$dir/PIN.md" || printf '%s' "$fetched")
fi

cat > "$stage/new/PIN.md" <<PIN
# Pinned upstream sources

$fetched

- Rust Style Guide: rust-lang/rust@$style_sha, \`src/doc/style-guide/src/\`
- Rust API Guidelines: rust-lang/api-guidelines@$api_sha, \`src/\`

The files in \`style-guide/\` and \`api-guidelines/\` are unmodified copies. They are
copyright of The Rust Project Contributors and licensed under MIT or Apache-2.0,
at your option. The licence files in each directory come from the same commits.
The MIT licence at the plugin root covers only the files outside \`upstream/\`.
PIN

# Keep the previous snapshot until every download and validation has succeeded.
# The EXIT trap restores it if installing the staged snapshot fails.
changes=''
if [[ -e "$dir" ]]; then
    changes=$(cd "$stage/new" && diff -rq "$dir" . | sed "s|$dir|upstream|g") || true
    mv "$dir" "$backup"
fi
mv "$stage/new" "$dir"
if [[ -n "$changes" ]]; then
    printf 'Refreshed upstream. Changed files:\n%s\n' "$changes"
    printf 'Reconcile STYLE.md and API-CHECKLIST.md with them; see MAINTENANCE.md.\n'
else
    printf 'Refreshed upstream. No file changed.\n'
fi
