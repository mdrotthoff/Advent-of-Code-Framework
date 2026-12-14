# Tooling and packaging

## uv workflow

| Task | Command |
|---|---|
| New project / package | `uv init` / `uv init --package name` |
| Add / remove dependency | `uv add pkg` / `uv remove pkg` |
| Dev-only dependency | `uv add --group dev pkg` |
| Install everything | `uv sync` (`--all-groups`, `--group test`) |
| Run in the environment | `uv run pytest`, `uv run python -m pkg` |
| One-off extra package | `uv run --with rich python script.py` |
| Install Python versions | `uv python install 3.12 3.13` |
| Build | `uv build` (wheel and sdist in `dist/`) |
| Publish | `uv publish` (to the chosen index) |

- Let `uv add` edit `pyproject.toml`; do not hand-edit dependency lists.
- Never activate virtual environments by hand; use `uv run`.
- Commit `uv.lock`; update it deliberately (`uv lock --upgrade-package x`).
- Use `[dependency-groups]` (PEP 735) for dev, test and docs tools, not
  `[project.optional-dependencies]` (which is for user-facing extras).
- Replace `requirements.txt` by `pyproject.toml` for projects and PEP 723 for scripts.

## pyproject.toml

```toml
[project]
name = "example"
version = "0.1.0"
description = "One line."
readme = "README.md"
requires-python = ">=3.12"
dependencies = ["httpx>=0.27"]
classifiers = ["Programming Language :: Python :: 3"]

[project.scripts]
example = "example.cli:main"

[dependency-groups]
dev = [{ include-group = "lint" }, { include-group = "test" }]
lint = ["ruff", "ty"]
test = ["pytest", "pytest-cov"]

[build-system]
requires = ["uv_build>=0.8"]          # or hatchling, setuptools, flit-core
build-backend = "uv_build"
```

- Set `requires-python` to the oldest version you test; test every supported
  version in CI.
- Lower-bound dependencies (`>=`); pin exact versions only in the lock file or applications.
- Single source of truth for the version (`pyproject.toml` or one module); keep a CHANGELOG.
- Use the `src/` layout and one top-level package per distribution.
- Include data files deliberately (`[tool.<backend>]` package-data); check the
  wheel contents (`unzip -l dist/*.whl`).

## Build backends

| Backend | Use |
|---|---|
| uv_build | simplest for pure-Python projects using uv |
| hatchling | flexible, plugins, VCS versions |
| setuptools | legacy or C extensions |
| flit-core | minimal pure-Python |
| maturin | Rust extensions |

## Quality gates

```bash
uv run ruff check .
uv run ruff format --check .
uv run <type-checker> check          # ty, pyrefly, mypy or pyright
uv run pytest --cov --cov-fail-under=80
```

Run the same commands locally, in pre-commit (pre-commit or prek), and in CI.
Add `pip-audit` for dependency vulnerabilities, a secret scanner for committed
credentials, and automated dependency updates (Dependabot or Renovate).

## Scripts with dependencies (PEP 723)

```python
# /// script
# requires-python = ">=3.12"
# dependencies = ["httpx", "rich"]
# ///
import httpx
```

Run with `uv run script.py`; uv builds a cached environment from the header.

## Releasing

1. Update version and CHANGELOG.
2. `uv build`; inspect the artifacts.
3. Install the wheel in a clean environment and run a smoke test.
4. Tag the commit; publish with a token from the environment (never in the repo).
5. Verify the published version installs.

## Python versions

Support the versions still receiving security fixes; drop old ones in a minor
release and say so in the CHANGELOG. Avoid syntax newer than the oldest
supported version; use `from __future__ import annotations` or quoted
annotations where a newer typing feature is needed at runtime on older versions.
