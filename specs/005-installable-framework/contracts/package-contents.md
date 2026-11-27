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
classifiers = ["Operating System :: POSIX"]
dependencies = [
    "advent-of-code-data>=2.2.0,<3",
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

`[tool.uv] package = false` is removed. `uv-build>=0.13.7,<0.14` (the PyPI name of the backend `uv_build`) joins the `dev` dependency group as the fallback for a global uv newer than 0.13 (uv 0.13.7 bundles the backend). The name, version and dependencies change in C3, the other keys in C5. All tool tables (pytest, coverage, ruff, pyrefly) stay; the `bdd` marker text says `src/aoc_framework only`. There is no `readme` key.

## What the wheel contains

- `aoc_framework/` with every module of the framework and an empty `py.typed`.
- `advent_of_code_framework-<version>.dist-info/` with `METADATA`, `WHEEL`, `RECORD` and the licence file.
- Nothing else. The listing also has directory entries; assert on file entries and top-level names.

## What the source distribution contains

- The wheel's modules (`src/aoc_framework/`), `pyproject.toml` (re-serialised by the backend, comments dropped), the backend's `pyproject.toml.orig`, `LICENSE` and `PKG-INFO`; `source-exclude` is belt and braces, because the backend already includes only the module root and these files.
- Nothing from `src/aoc`, `src/utils`, `tests/`, `specs/`, `docs/`, `coverage/`, `local/`, `aoc-data/`, `.specify/`, `.claude/` or any token, input or puzzle text.

## Commands

- Before the first build `LICENSE` and `py.typed` must exist: `license-files` fails the build when the file is missing, and a missing `py.typed` is left out silently (the contents test catches it).
- Build (explicit, local): `uv build` (wheel and sdist into `dist/`, which is gitignored); offline in tests: `uv build <repository> --wheel --no-build-isolation --offline --python <python> --out-dir <dir>`.
- Install for use: `uv pip install <wheel>` in a throwaway or project environment.
- Source copy: copy `src/aoc_framework` anywhere and put its parent folder on the import path.

Publishing is out of scope and requires its own decision (constitution, Additional Constraints).
