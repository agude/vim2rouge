# vim2rouge

Convert a Vim colorscheme file into a [Rouge](https://github.com/rouge-ruby/rouge)-compatible CSS theme.

## What it does

Parses a Vim colorscheme that uses the `let s:name = [gui, cterm]` variable
pattern and `call s:HL(group, fg, bg, ...)` highlight calls (the convention
used by [Eldar](https://github.com/agude/vim-eldar) and similar schemes), then
emits `.highlight .xx { ... }` CSS rules suitable for use with Jekyll, Kramdown,
or any site that uses Rouge for syntax highlighting.

## Usage

```sh
python vim2rouge.py path/to/colors/scheme.vim > theme.css
```

## How it works

1. Extracts `let s:var = [gui_val, cterm_val]` color variables (uses the GUI
   hex value).
2. Parses every `call s:HL(group, fg, bg[, attr])` call and resolves variable
   references to hex colors.
3. Follows `highlight! link` chains to their final definition.
4. Maps Rouge token classes to Vim highlight groups (e.g. `c` → `Comment`,
   `nf` → `Function`).
5. Groups selectors with identical CSS properties and emits merged rules with
   comments naming each token.

## Requirements

Python 3.9+. No third-party dependencies.
