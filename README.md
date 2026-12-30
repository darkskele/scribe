# scribe

Takes a module from idea to published design, tracks the work the design turns into, presents the system as a site, and sets up each coding chat with exactly the context one milestone needs. One tool for every repo, nothing copied into each.

## Setup

Needs conda or micromamba.

```bash
./setup.sh
```

Builds the `scribe` environment, installs scribe into it, editable, with the dependencies `pyproject.toml` pins, and links `scribe` into `~/.local/bin`.

The Claude Code plugin, once per user, from this directory:

```bash
claude plugin marketplace add "$PWD" && claude plugin install scribe@scribe
```

## Commands

In Claude Code, in a repo that holds a `scribe.toml`:

| Command | Does |
|---|---|
| `/scribe:design <module or idea>` | talks a module through from idea to published design, or changes a published one with a decision |
| `/scribe:adopt [module]` | documents code that already exists, the repo first and then a module at a time |
| `/scribe:code <module> [milestone]` | sets the chat up to code one milestone |

In a shell, from the repo's root:

| Command | Does |
|---|---|
| `scribe check` | refuses docs that do not match scribe's schema, each finding at its file and line |
| `scribe build` | the site, into `build/site`, refused while `scribe check` finds anything |
| `scribe serve` | builds the site, serves it on `http://127.0.0.1:8000/`, rebuilds it on every change |
| `scribe todo` | writes `TODO.md` from the milestones and the code's `@todo`s. The pre-commit hook runs it. |
| `scribe context <module> [milestone]` | prints what a chat needs to code it, as `/scribe:code` loads |

## Tests

```bash
~/miniconda3/envs/scribe/bin/python -m pytest
```
