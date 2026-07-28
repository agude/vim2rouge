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

A single script with no dependencies beyond the standard library, so there
is deliberately no task runner, test suite, or CI. Ruff config lives in
`ruff.toml`; run it with `uvx ruff@0.16.0 check .` and `uvx ruff@0.16.0
format .`.

The project-standards audit reports this repo as an unrecognised shape and
runs only the documentation checks. That is expected.
