# Polyglot task runner (optional; all commands also work via `pnpm <script>`)

default:
    @just --list

setup:
    uv sync
    pnpm install

build:
    uv run python tools/registry_cli.py build

validate:
    uv run python tools/registry_cli.py validate

stale:
    uv run python tools/registry_cli.py stale

check:
    pnpm check

test:
    pnpm test

strip-nb path:
    uv run python tools/registry_cli.py strip-nb {{path}}

new track slug:
    uv run python tools/registry_cli.py scaffold {{track}} {{slug}}
