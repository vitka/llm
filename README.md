# LLM plugins

Plugins and skills for coding agents from [vitka/llm](https://github.com/vitka/llm).

## Plugins

| Plugin | Description |
| --- | --- |
| [refine-branch-history](plugins/refine-branch-history/skills/refine-branch-history/SKILL.md) | Split, regroup, or reorder local branch commits into a reviewable series. Rebase onto the freshly fetched target branch and check the result. |
| [ste-writing](plugins/ste-writing/skills/ste-writing/SKILL.md) | Write, rewrite, and review prose with Simplified Technical English rules. Includes a Python linter. |

Requirements:

- **refine-branch-history:** Git, a shell, a writable local repository with worktree support, and network access to fetch the target branch.
- **ste-writing:** Python 3.9+ and a shell for the bundled linter. A manual review checklist is available without command execution.

## Installation

Choose one installation method per skill and agent to avoid duplicate copies.

### Claude Code

Register the GitHub marketplace and install either or both plugins:

```sh
claude plugin marketplace add vitka/llm
claude plugin install refine-branch-history@llm
claude plugin install ste-writing@llm
```

### Codex

Register the GitHub marketplace and install either or both plugins.
Codex uses the catalog at [`.agents/plugins/marketplace.json`](.agents/plugins/marketplace.json):

```sh
codex plugin marketplace add vitka/llm
codex plugin add refine-branch-history@llm
codex plugin add ste-writing@llm
```

### Other agents

Use the Vercel skills CLI to install individual skills.
It reads the skill paths declared in the [Claude marketplace](.claude-plugin/marketplace.json).
For example, install both skills globally for Cursor and OpenCode:

```sh
npx skills add vitka/llm --skill refine-branch-history ste-writing -a cursor -a opencode -g
```

