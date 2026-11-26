# Contract: the project file and the built package

## Project file keys (the single `pyproject.toml`)

```toml
[project]
name = "advent-of-code-framework"
version = "0.2.0"              # copy of aoc_framework._about.VERSION, guarded
description = "Local enhancements to aocd: multi-user support, page caching, site interaction."
requires-python = ">=3.15"
license = "MIT"
license-files = ["LICENSE"]
dependencies = [
    "advent-of-code-data>=2.2.0",
    "aocd-example-parser>=2025.12.12",
    "urllib3>=2",
]

[build-system]
requires = ["uv_build>=0.13.7,<0.14"]
build-backend = "uv_build"

[tool.uv.build-backend]
module-name = "aoc_framework"
module-root = "src"
source-exclude = ["tests/**", "specs/**", "docs/**", "coverage/**", "local/**", "aoc-data/**"]
```

`[tool.uv] package = false` is removed. `uv-build>=0.13.7,<0.14` (the PyPI name of the backend `uv_build`) joins the `dev` dependency group. All tool tables (pytest, coverage, ruff, pyrefly) stay; the `bdd` marker text says `src/aoc_framework only`. There is no `readme` key.

## What the wheel contains

- `aoc_framework/` with every module of the framework and an empty `py.typed`.
- `advent_of_code_framework-<version>.dist-info/` with `METADATA`, `WHEEL`, `RECORD` and the licence file.
- Nothing else.

## What the source distribution contains

- The wheel's modules (`src/aoc_framework/`), `pyproject.toml`, `LICENSE`, and the backend's own `PKG-INFO`.
- Nothing from `src/aoc`, `src/utils`, `tests/`, `specs/`, `docs/`, `coverage/`, `local/`, `aoc-data/`, `.specify/`, `.claude/` or any token, input or puzzle text.

## Commands

- Build (explicit, local): `uv build` (wheel and sdist into `dist/`, which is gitignored); offline in tests: `uv build --wheel --no-build-isolation --out-dir <dir>`.
- Install for use: `uv pip install <wheel>` in a throwaway or project environment.
- Source copy: copy `src/aoc_framework` anywhere and put its parent folder on the import path.

Publishing is out of scope and requires its own decision (constitution, Additional Constraints).
