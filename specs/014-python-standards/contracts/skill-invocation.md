# Contract: the skills

## `python`

- Location: `.claude/skills/python/` (`SKILL.md` and `references/`).
- Use: automatic, when Python code is written, reviewed or refactored. `CLAUDE.md` carries one line asking that the skill be used; loading is the assistant's judgment, not a guarantee.
- Precedence: the project's own documents (`PYTHON.md`, `LOGGING.md`, `PYTEST.md`, the constitution) override the skill's defaults; the skill says so in its first section.
- Portability: no project name, path or rule inside; every `references/…` link resolves (checked by hand).

## `pytest`

- Location: `.claude/skills/pytest/` (`SKILL.md`, `references/`, `CHANGES.md`).
- Use: automatic, when tests are written or reviewed.
- Command: `/pytest extract-behavior <path>`
  - Input: a module or package path.
  - Output: behavior files under `behavior/`, one per source file, as reviewable tables; existing files are never deleted.
  - Automatic step: when tests are requested for a module that has no behavior file, the assistant first runs the extraction and shows the result for review.
- References: `behavior-extraction.md`, `testing-practices.md`, `bdd.md`.

## Removed

- `extract-python-behavior`: no tracked file outside the earlier specifications' history may name it; the guards and `PYTEST.md` use the new location and the command name.
