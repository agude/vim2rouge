#!/usr/bin/env python3
"""Generate a Rouge-compatible CSS theme from a Vim colorscheme file.

Parses a Vim colorscheme that uses `let s:name = [gui, cterm]` color variables
and `s:HL(group, fg, bg, ...)` highlight calls (the pattern used by Eldar and
similar schemes), then emits `.highlight .xx { ... }` CSS rules.

Usage:
    python vim2rouge.py path/to/colors/scheme.vim > eldar.css
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

# ---------------------------------------------------------------------------
# CSS color names → hex (subset that appears in Vim colorschemes)
# ---------------------------------------------------------------------------
NAMED_COLORS: dict[str, str] = {
    "white": "#ffffff",
    "black": "#000000",
    "darkgray": "#a9a9a9",
    "gray": "#808080",
    "red": "#ff0000",
    "green": "#00ff00",
    "blue": "#0000ff",
    "yellow": "#ffff00",
    "cyan": "#00ffff",
    "magenta": "#ff00ff",
}


def normalize_color(raw: str) -> str | None:
    """Return a lowercase hex string or None for NONE/bg/missing."""
    raw = raw.strip().strip("'\"")
    if raw.upper() in ("NONE", "BG", "FG", ""):
        return None
    if raw.startswith("#"):
        return raw.lower()
    if raw.lower() in NAMED_COLORS:
        return NAMED_COLORS[raw.lower()]
    return None


# ---------------------------------------------------------------------------
# Vim file parser
# ---------------------------------------------------------------------------
@dataclass
class HiGroup:
    fg: str | None = None
    bg: str | None = None
    bold: bool = False
    italic: bool = False
    underline: bool = False
    reverse: bool = False
    link_to: str | None = None


def parse_vim(path: Path) -> dict[str, HiGroup]:
    """Parse a Vim colorscheme and return {group_name: HiGroup}."""
    text = path.read_text()

    # Step 1: extract `let s:name = [gui_val, cterm_val]` color variables.
    # The GUI value is the first element (index 0).
    color_vars: dict[str, str] = {}  # "s:red" → "#EF2929"
    for m in re.finditer(
        r"let\s+(s:\w+)\s*=\s*\[([^\]]+)\]", text
    ):
        var_name = m.group(1)
        elements = m.group(2)
        # Extract the first element: could be get(g:, 'name', '#hex') or a
        # bare string like 'White'.
        get_match = re.search(r"get\(g:,\s*'[^']*',\s*'([^']*)'\)", elements)
        if get_match:
            gui_val = get_match.group(1)
        else:
            # Bare first element: take text before the first comma.
            first = elements.split(",")[0].strip().strip("'\"")
            gui_val = first
        color_vars[var_name] = gui_val

    def resolve_var(token: str) -> str | None:
        """Resolve s:varname to a hex color."""
        token = token.strip()
        if token in color_vars:
            return normalize_color(color_vars[token])
        return normalize_color(token)

    # Step 2: parse `call s:HL(...)` lines.
    groups: dict[str, HiGroup] = {}
    for m in re.finditer(
        r"call\s+s:HL\(\s*'(\w+)'\s*,\s*([^,]+),\s*([^,)]+)(?:,\s*'([^']*)')?\s*(?:,\s*'([^']*)')?\s*(?:,\s*([^)]*))?\)",
        text,
    ):
        name = m.group(1)
        fg_token = m.group(2).strip()
        bg_token = m.group(3).strip()
        gui_attr = (m.group(4) or "").upper()

        # Handle indexed access like [s:fg[0], 'NONE'] — extract the var ref.
        # Also strip Vim subscript [0]/[1] so "s:fg[0]" resolves to "s:fg".
        bracket_match = re.match(r"\[([^,\]]+)", fg_token)
        if bracket_match:
            fg_token = bracket_match.group(1).strip()
        bracket_match = re.match(r"\[([^,\]]+)", bg_token)
        if bracket_match:
            bg_token = bracket_match.group(1).strip()
        fg_token = re.sub(r"\[\d+\]$", "", fg_token)
        bg_token = re.sub(r"\[\d+\]$", "", bg_token)

        hg = HiGroup(
            fg=resolve_var(fg_token),
            bg=resolve_var(bg_token),
            bold="BOLD" in gui_attr,
            italic="ITALIC" in gui_attr,
            underline="UNDERLINE" in gui_attr,
            reverse="REVERSE" in gui_attr,
        )
        groups[name] = hg

    # Step 3: parse `highlight! link` directives.
    for m in re.finditer(r"highlight!\s+link\s+(\w+)\s+(\w+)", text):
        target, source = m.group(1), m.group(2)
        groups[target] = HiGroup(link_to=source)

    return groups


def resolve_group(
    name: str, groups: dict[str, HiGroup], seen: set[str] | None = None
) -> HiGroup:
    """Follow link chains to get the final highlight definition."""
    if seen is None:
        seen = set()
    if name in seen or name not in groups:
        return HiGroup()
    seen.add(name)
    g = groups[name]
    if g.link_to:
        return resolve_group(g.link_to, groups, seen)
    return g


# ---------------------------------------------------------------------------
# Rouge token → Vim highlight group mapping
# ---------------------------------------------------------------------------
# Each Rouge CSS class maps to the Vim syntax group whose colors it should
# inherit.  Built by cross-referencing Vim's `:help group-name` with Rouge's
# token taxonomy.

ROUGE_TO_VIM: dict[str, str] = {
    # Comments
    "c": "Comment",
    "c1": "Comment",
    "ch": "Comment",
    "cd": "Comment",
    "cm": "Comment",
    "cpf": "Comment",
    "cs": "Comment",
    "cp": "PreProc",

    # Keywords / language constructs
    "k": "Statement",
    "kd": "Statement",
    "kn": "Statement",
    "kp": "Statement",
    "kr": "Statement",
    "kv": "Statement",
    "kc": "Constant",
    "kt": "Type",

    # Operators
    "o": "Operator",
    "ow": "Operator",

    # Punctuation
    "p": "Normal",
    "pi": "Normal",

    # Numbers
    "l": "Number",
    "ld": "Number",
    "m": "Number",
    "mb": "Number",
    "mf": "Number",
    "mh": "Number",
    "mi": "Number",
    "mo": "Number",
    "mx": "Number",
    "il": "Number",

    # Strings
    "s": "String",
    "sb": "String",
    "sc": "String",
    "sd": "String",
    "s2": "String",
    "sh": "String",
    "sx": "String",
    "s1": "String",
    "ss": "String",
    "sr": "String",
    "sa": "String",
    "dl": "String",
    "se": "Special",    # String.Escape
    "si": "Special",    # String.Interpol

    # Names
    "na": "Identifier",
    "nb": "Identifier",
    "bp": "Identifier",
    "nc": "Structure",
    "nd": "Special",
    "ne": "Special",
    "nf": "Function",
    "ni": "Special",
    "nl": "Label",
    "nn": "PreProc",
    "no": "Constant",
    "nt": "Tag",
    "nv": "Identifier",
    "vc": "Identifier",
    "vg": "Identifier",
    "vi": "Identifier",

    # Whitespace
    "w": "Normal",

    # Generic
    "gd": "DiffDelete",
    "ge": "Italic",
    "gh": "Title",
    "gi": "DiffAdd",
    "go": "Normal",
    "gp": "Normal",
    "gr": "Error",
    "gs": "Bold",
    "gt": "Error",
    "gu": "Title",

    # Error
    "err": "Error",

    # Highlight line
    "hll": "Todo",
}

# Rouge class → human-readable comment (matches Pygments naming).
ROUGE_COMMENTS: dict[str, str] = {
    "hll": "Highlight Line",
    "c": "Comment",
    "ch": "Comment.Hashbang",
    "cm": "Comment.Multiline",
    "c1": "Comment.Single",
    "cp": "Comment.Preproc",
    "cpf": "Comment.PreprocFile",
    "cs": "Comment.Special",
    "cd": "Comment.Doc",
    "err": "Error",
    "k": "Keyword",
    "kc": "Keyword.Constant",
    "kd": "Keyword.Declaration",
    "kn": "Keyword.Namespace",
    "kp": "Keyword.Pseudo",
    "kr": "Keyword.Reserved",
    "kt": "Keyword.Type",
    "kv": "Keyword.Variable",
    "o": "Operator",
    "ow": "Operator.Word",
    "p": "Punctuation",
    "pi": "Punctuation.Indicator",
    "w": "Text.Whitespace",
    "l": "Literal",
    "ld": "Literal.Date",
    "m": "Literal.Number",
    "mb": "Literal.Number.Bin",
    "mf": "Literal.Number.Float",
    "mh": "Literal.Number.Hex",
    "mi": "Literal.Number.Integer",
    "mo": "Literal.Number.Oct",
    "mx": "Literal.Number.Other",
    "il": "Literal.Number.Integer.Long",
    "s": "Literal.String",
    "sa": "Literal.String.Affix",
    "sb": "Literal.String.Backtick",
    "sc": "Literal.String.Char",
    "dl": "Literal.String.Delimiter",
    "sd": "Literal.String.Doc",
    "s2": "Literal.String.Double",
    "se": "Literal.String.Escape",
    "sh": "Literal.String.Heredoc",
    "si": "Literal.String.Interpol",
    "sx": "Literal.String.Other",
    "sr": "Literal.String.Regex",
    "s1": "Literal.String.Single",
    "ss": "Literal.String.Symbol",
    "na": "Name.Attribute",
    "nb": "Name.Builtin",
    "bp": "Name.Builtin.Pseudo",
    "nc": "Name.Class",
    "nd": "Name.Decorator",
    "ne": "Name.Exception",
    "nf": "Name.Function",
    "ni": "Name.Entity",
    "nl": "Name.Label",
    "nn": "Name.Namespace",
    "no": "Name.Constant",
    "nt": "Name.Tag",
    "nv": "Name.Variable",
    "vc": "Name.Variable.Class",
    "vg": "Name.Variable.Global",
    "vi": "Name.Variable.Instance",
    "gd": "Generic.Deleted",
    "ge": "Generic.Emph",
    "gh": "Generic.Heading",
    "gi": "Generic.Inserted",
    "go": "Generic.Output",
    "gp": "Generic.Prompt",
    "gr": "Generic.Error",
    "gs": "Generic.Strong",
    "gt": "Generic.Traceback",
    "gu": "Generic.Subheading",
}


# ---------------------------------------------------------------------------
# CSS generation
# ---------------------------------------------------------------------------
def css_props(group: HiGroup) -> dict[str, str]:
    """Convert a resolved HiGroup to CSS property→value pairs."""
    props: dict[str, str] = {}
    if group.reverse:
        # Swap fg/bg for reverse video.
        fg, bg = group.bg, group.fg
    else:
        fg, bg = group.fg, group.bg
    if fg:
        props["color"] = fg
    if bg:
        props["background-color"] = bg
    if group.bold:
        props["font-weight"] = "bold"
    if group.italic:
        props["font-style"] = "italic"
    if group.underline:
        props["text-decoration"] = "underline"
    return props


def emit_css(groups: dict[str, HiGroup]) -> str:
    """Generate the full CSS output."""
    lines: list[str] = []

    # Group Rouge classes by their resolved CSS properties so we can merge
    # selectors that produce identical output (the rougify style).
    from collections import OrderedDict

    prop_to_classes: OrderedDict[tuple[tuple[str, str], ...], list[str]] = (
        OrderedDict()
    )
    for cls in ROUGE_TO_VIM:
        vim_group = ROUGE_TO_VIM[cls]
        resolved = resolve_group(vim_group, groups)
        props = css_props(resolved)
        if not props:
            continue
        key = tuple(sorted(props.items()))
        prop_to_classes.setdefault(key, []).append(cls)

    # Emit grouped rules with comments showing which Rouge tokens are covered.
    for prop_tuple, classes in prop_to_classes.items():
        comments = [ROUGE_COMMENTS.get(c, c) for c in classes]
        comment_str = ", ".join(comments)
        selector = ", ".join(f".highlight .{c}" for c in classes)
        props_str = " ".join(f"{k}: {v};" for k, v in prop_tuple)
        lines.append(f"/* {comment_str} */")
        lines.append(f"{selector} {{")
        for k, v in prop_tuple:
            lines.append(f"  {k}: {v};")
        lines.append("}")

    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> None:
    if len(sys.argv) < 2:
        print(f"Usage: {sys.argv[0]} <colorscheme.vim>", file=sys.stderr)
        sys.exit(1)

    vim_path = Path(sys.argv[1])
    if not vim_path.is_file():
        print(f"Error: {vim_path} not found", file=sys.stderr)
        sys.exit(1)

    groups = parse_vim(vim_path)
    print(emit_css(groups))


if __name__ == "__main__":
    main()
