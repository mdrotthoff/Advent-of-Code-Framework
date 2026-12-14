"""A tiny reader of ``.gitlab-ci.yml`` for the guard of the publish jobs.

The project has no YAML library and may not add one for a single test (Principle II),
so the file is read as text by indentation: the top-level keys, the lines that belong
to one key, a scalar or a list under a name. It understands only the shapes this file
uses (plain, quoted and ``[a, b]`` values, block lists with ``- ``); anything else is a
reason to extend this reader and its tests, not to guess.
"""

# Standard libraries
import re

# Third-party packages
# None

# Local application
# None

TOP_KEY = re.compile(r"^([A-Za-z_][\w.-]*):(?:\s|$)")
CREDENTIAL_KEY = re.compile(r"pass|token|secret|user", re.IGNORECASE)
ASSIGNMENT = re.compile(
    r"(?<![\w$-])([A-Za-z_][\w-]*)(?::\s+|=)(\"[^\"]*\"|'[^']*'|\S+)"
)
ALLOWED_VALUES = ("gitlab-ci-token", "$CI_JOB_TOKEN", "$REGISTRY_CHECK_TOKEN")


def top_level_keys(*, text: str) -> list[str]:
    """Return the names of the top-level keys, in file order."""
    return [m.group(1) for line in text.splitlines() if (m := TOP_KEY.match(line))]


def block(*, text: str, key: str) -> list[str]:
    """Return the lines under the top-level ``key`` (without the key line itself)."""
    lines = text.splitlines()
    start = next(
        (i for i, line in enumerate(lines) if line.startswith(f"{key}:")), None
    )
    if start is None:
        return []
    found: list[str] = []
    for line in lines[start + 1 :]:
        if line.strip() and not line.startswith((" ", "\t", "#")):
            break
        found.append(line)
    return found


def unquote(*, value: str) -> str:
    """Return ``value`` without its surrounding blanks and one pair of quotes."""
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def scalar(*, lines: list[str], name: str) -> str | None:
    """Return the value of the first ``name: value`` (or ``- name: value``) line."""
    pattern = re.compile(rf"^\s*(?:-\s+)?{re.escape(name)}:\s*(.*?)\s*$")
    for line in lines:
        match = pattern.match(line)
        if match and match.group(1):
            return unquote(value=match.group(1))
    return None


def list_items(*, lines: list[str], name: str) -> list[str]:
    """Return the items of the list under ``name:`` (inline or as ``- `` lines)."""
    head = re.compile(rf"^(\s*)(?:-\s+)?{re.escape(name)}:\s*(.*?)\s*$")
    for index, line in enumerate(lines):
        match = head.match(line)
        if not match:
            continue
        indent, rest = len(match.group(1)), match.group(2)
        if rest.startswith("["):
            inner = rest.strip("[]")
            return [unquote(value=item) for item in inner.split(",") if item.strip()]
        items: list[str] = []
        for following in lines[index + 1 :]:
            stripped = following.strip()
            if not stripped:
                continue
            if len(following) - len(following.lstrip()) <= indent:
                break
            if stripped.startswith("- "):
                items.append(unquote(value=stripped[2:]))
        return items
    return []


def matrix_entries(*, lines: list[str]) -> list[dict[str, list[str]]]:
    """Return the entries of ``parallel: matrix:`` as ``{variable: [values]}`` maps.

    An entry starts with a ``- KEY: [..]`` line, and further ``KEY: [..]`` lines at
    the deeper indent belong to it. Only inline lists are understood, which is the
    one shape this file uses; a block without ``matrix:`` gives an empty list.
    """
    start = next((i for i, line in enumerate(lines) if line.strip() == "matrix:"), None)
    if start is None:
        return []
    base = len(lines[start]) - len(lines[start].lstrip())
    entries: list[dict[str, list[str]]] = []
    for line in lines[start + 1 :]:
        stripped = line.strip()
        if not stripped:
            continue
        if len(line) - len(line.lstrip()) <= base:
            break
        if stripped.startswith("- "):
            entries.append({})
            stripped = stripped[2:]
        key, _, rest = stripped.partition(":")
        values = rest.strip().strip("[]")
        entries[-1][key.strip()] = [
            unquote(value=item) for item in values.split(",") if item.strip()
        ]
    return entries


def credential_problems(*, text: str) -> list[str]:
    """Return every credential-like assignment whose value is not an allowed one.

    A credential-like assignment is ``KEY: value`` or ``KEY=value`` whose key holds
    ``pass``, ``token``, ``secret`` or ``user``; it is allowed only when the value
    (without quotes) is ``gitlab-ci-token`` or a reference to ``$CI_JOB_TOKEN`` or
    ``$REGISTRY_CHECK_TOKEN``, never a literal.
    """
    problems: list[str] = []
    for number, line in enumerate(text.splitlines(), start=1):
        if line.lstrip().startswith("#"):
            continue
        for key, value in ASSIGNMENT.findall(line):
            if (
                CREDENTIAL_KEY.search(key)
                and unquote(value=value) not in ALLOWED_VALUES
            ):
                problems.append(f"line {number}: {key}")
    return problems
