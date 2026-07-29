# Task runner for vim2rouge. See the project-standards skill for the verb
# contract: lint is read-only and total, format is its mutating twin, and
# check is the full gate that CI runs.
#
# Script collection: no pyproject.toml, so tools run via uvx with pinned
# versions. No type-check, test, or coverage gate.

ruff_version := "0.16.0"

# Default: list available recipes
default:
    @just --list

# All read-only static checks
lint:
    uvx ruff@{{ ruff_version }} check .
    uvx ruff@{{ ruff_version }} format --check .

# Apply formatting and safe lint fixes
format:
    uvx ruff@{{ ruff_version }} format .
    uvx ruff@{{ ruff_version }} check --fix .

# Everything CI runs
check: lint

# Install the pre-commit hook into this clone
hooks-install:
    @mkdir -p .git/hooks
    @cp bin/pre-commit.sh .git/hooks/pre-commit
    @chmod +x .git/hooks/pre-commit
    @echo "Pre-commit hook installed."
