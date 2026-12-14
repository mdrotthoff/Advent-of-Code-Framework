# Project overrides (template)

Copy this file into the project (for example `docs/python-overrides.md`) and
fill it in. The `python` skill's defaults apply wherever a line is left blank;
a filled line wins. Keep only decisions the project has actually made.

| Topic | Project choice | Where it is enforced |
|---|---|---|
| Supported Python versions | `<oldest>` to `<newest>`; default dev version `<v>` | `<pyproject.toml, CI matrix>` |
| Line length | `<n>` | `<ruff configuration>` |
| Lint rule set | `<rules and justified ignores>` | `<ruff configuration>` |
| Formatter | `<ruff format / other>` | `<pre-commit, CI>` |
| Type checker | `<ty / pyrefly / mypy / pyright>`, strictness `<level>` | `<configuration, CI>` |
| Docstring style | `<Google / NumPy>`; which objects need one | `<lint rule>` |
| Import layout | `<groups, banners, absolute only?>` | `<lint rule or guard>` |
| Class member order | `<none / order and exemptions>` | `<guard>` |
| Call convention | `<keyword arguments required for ...?>` | `<guard>` |
| Validation library | `<pydantic / dataclasses + explicit checks>` | `<dependency policy>` |
| Logging role | `<library / application>`; logger naming; handlers allowed where | `<guard, test>` |
| Secrets handling | `<masking rule; what must never be logged>` | `<guard, review>` |
| Error taxonomy | `<base exception and where defined>` | `<module>` |
| Configuration source | `<env prefix, config file, .env policy>` | `<settings module>` |
| Dependency policy | `<who may add a dependency, allow-list>` | `<process>` |
| Packaging and release | `<build backend, index, version file, changelog>` | `<release tool or CI job>` |
| Test layout and marks | `<directory scheme, marker names>` | `<pytest configuration>` |
| Coverage gate | `<percent, branch?>` | `<CI, pre-commit>` |
| Other | | |

## How to use

- Link each row to the document or configuration that is the real source, so
  there is one place to change.
- When a project document and this skill disagree, the project document wins;
  note the reason beside the row if it is not obvious.
- Review the table whenever the toolchain or supported versions change.
