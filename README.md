# LLM plugins

Plugins and skills for coding agents from [vitka/llm](https://github.com/vitka/llm).

## Plugins

| Plugin | Description |
| --- | --- |
| [branch-history](plugins/branch-history/skills/refine-branch-history/SKILL.md) | Split, regroup, or reorder local branch commits into a reviewable series. Rebase onto the freshly fetched target branch and check the result. Also includes [absorb-review-fixes](plugins/branch-history/skills/absorb-review-fixes/SKILL.md): fold review fixes into the commits they correct. |
| [ste-writing](plugins/ste-writing/skills/ste-writing/SKILL.md) | Write, rewrite, and review prose with Simplified Technical English rules. Includes a Python linter. |
| [rust-guidelines](plugins/rust-guidelines/skills/rust-guidelines/SKILL.md) | Hold Rust code to the Rust Style Guide and the Rust API Guidelines. Bundles a pinned copy of both books. |

Requirements:

- **branch-history:** Git, a shell, a writable local repository with worktree support, and network access to fetch the target branch.
- **ste-writing:** Python 3.9+ and a shell for the bundled linter. A manual review checklist is available without command execution.
- **rust-guidelines:** a Rust toolchain with `cargo fmt` and `cargo clippy`, and Python 3.9+ for the bundled style scanner. The bundled books are Rust Project text under MIT or Apache-2.0; see the plugin's `NOTICE`. Maintenance with `sync-upstream.sh` needs Bash, `curl`, Python 3, and network access to GitHub.

## Installation

Choose one installation method per skill and agent to avoid duplicate copies.

### Claude Code

Register the GitHub marketplace and install any of the plugins:

```sh
claude plugin marketplace add vitka/llm
claude plugin install branch-history@llm
claude plugin install ste-writing@llm
claude plugin install rust-guidelines@llm
```

### Codex

Register the GitHub marketplace and install any of the plugins.
Codex uses the catalog at [`.agents/plugins/marketplace.json`](.agents/plugins/marketplace.json):

```sh
codex plugin marketplace add vitka/llm
codex plugin add branch-history@llm
codex plugin add ste-writing@llm
codex plugin add rust-guidelines@llm
```

### Other agents

Use the Vercel skills CLI to install individual skills.
It reads the skill paths declared in the [Claude marketplace](.claude-plugin/marketplace.json).
For example, install all skills globally for Cursor and OpenCode:

```sh
npx skills add vitka/llm --skill refine-branch-history absorb-review-fixes ste-writing rust-guidelines -a cursor -a opencode -g
```
