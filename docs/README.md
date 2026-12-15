# Project documents

Working documents for this workspace. The constitution (`.specify/memory/constitution.md`) governs; `CLAUDE.md` is the short runtime guidance read at the start of every session; the documents here say more.

| Document | What it is |
|----------|------------|
| [working-agreements.md](working-agreements.md) | How work is done: plan first, then approve; how branches are created; what needs fresh approval. |
| [session-handoff.md](session-handoff.md) | What happens when a session is told to shut down: the restore snapshot written to `local/session-state/`, and what expires and must be reloaded. |
| [../PYTEST.md](../PYTEST.md) | The testing standard: layout, marks, how to write a test, BDD, behavior files. |
| [../PYTHON.md](../PYTHON.md) | The Python standard: supported versions and the per-version check, call formatting, types, docstrings, import sections, class layout, errors. |
| [../LOGGING.md](../LOGGING.md) | The logging standard for a library: logger names, levels, secrets, warnings, how an application turns the logs on. |
| [user-acceptance-testing.md](user-acceptance-testing.md) | The tests that need a person and a real Advent of Code account: detailed instructions and the record of every run. |

Feature specifications live in `specs/<NNN>-<name>/`; runtime data lives in the gitignored `aoc-data/`; machine-local scratch and session snapshots live in the gitignored `local/`.
