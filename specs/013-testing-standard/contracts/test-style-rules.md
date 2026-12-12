# Contract: Test Style

## The rules

1. **Docstring**: every test function has a one-line Google-style docstring that says what the test shows. Helpers, fixtures, classes and the module have one too (Ruff `D`).
2. **Labels**: the body of a test has `# Arrange`, `# Act` and `# Assert`, in that order, each on its own line, separated by blank lines; around `pytest.raises` the Act and the Assert are one step, written `# Act / Assert`. A test with nothing to arrange omits `# Arrange`. Other comments say why, not what.
3. **Annotations**: `-> None` on tests; every parameter typed (`MonkeyPatch`, `Path`, `MockerFixture`, `CaptureFixture[str]`, the project's own types); `Any` only with a stated reason (Ruff `ANN`).
4. **Calls** to `aoc_framework` functions are by keyword (existing guard).
5. **BDD steps** are not test functions: docstring and annotations only; no labels.
6. **Exact values**: assert the whole result; an error is matched by its exact anchored message.
7. **Names**: `test_<callable>_<condition>_<expected>`; reviewed by a person, not by a tool.

## Enforcement

| Rule | By | Ratchet |
|------|----|---------|
| 1 (tests) | the style guard and Ruff `D102`, `D103` | legacy list per file; Ruff per-package ignore |
| 1 (helpers, fixtures, new folders) | Ruff | none: strict from creation |
| 2 | the style guard (`ast` for functions, `tokenize` for comments) | legacy list per file |
| 3 | Ruff `ANN` | per-package ignore |
| 4 | the call-site guard | none (already strict) |
| 5, 6, 7 | review | none |

## The style guard

- **Scope**: every `test_*.py` under `tests/aoc_framework`, `tests/tools`, `tests/bdd` and `tests/infrastructure`; every top-level function and method whose name starts with `test_` (sync or async); nothing else.
- **Fails** with one line per problem, naming file, function and rule ("missing docstring", "missing # Act label", "labels out of order").
- **Legacy list** (`legacy_style.toml`): see [data-model.md](../data-model.md). An unlisted violating file fails; a listed file that complies fails; an entry for a missing path fails.
- **Own tests**: one case per rule with made-up source text (compliant, no docstring, no label, wrong order, `# Act / Assert`, nested function not counted, BDD step not counted), written first.

## The Ruff ratchet

`pyproject.toml` `[tool.ruff.lint.per-file-ignores]` loses the blanket `ANN`, `D102`, `D103` of `"tests/**"` in the style-guard branch and gains one line per package; each retrofit branch removes its line. After the last one, `tests/**` keeps only `INP001`, `S101`, `S105`, `S106`, `PLR2004`, `FBT` and the BDD-step entries `ARG001`, `PLR0913`, `PLR0917` for `tests/bdd/**`.
