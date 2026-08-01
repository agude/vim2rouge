# AGENTS.md

`CLAUDE.md` and `GEMINI.md` are symlinks to this file.

## Project Overview

`vim2rouge.py` converts a Vim colorscheme into a Rouge CSS stylesheet, so
syntax highlighting on a Jekyll site matches the editor.

It reads `let s:name = [gui, cterm]` colour variables and `hi` group
definitions out of a `.vim` file, resolves `hi link` chains to their final
definitions, maps Rouge's token classes onto Vim highlight groups via
`ROUGE_TO_VIM`, then groups classes that produce identical CSS into a single
rule — the same shape `rougify` emits.

```bash
uv run vim2rouge.py path/to/colorscheme.vim > _sass/syntax.css
```

## Shape

Script collection: a single script with no dependencies beyond the standard
library. No `pyproject.toml`, no test suite, no type-check, no coverage
gate — those belong to packages, not scripts.

Ruff config lives in `ruff.toml`. The ruff version is pinned in the
justfile variable `ruff_version` and invoked via `uvx`.

## Tooling

| What | Command |
|---|---|
| Lint (read-only) | `just lint` |
| Format (mutating) | `just format` |
| Full gate | `just check` (= `lint`) |
| Install hook | `just hooks-install` |

CI runs `just lint` on every push and pull request via GitHub Actions.
