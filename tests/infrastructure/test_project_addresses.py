"""Unit tests: each group of project addresses names one address (FR-001, FR-002).

Two groups are compared inside, never with each other. The site group is the four
``[project.urls]`` entries with the README address sentence and Git install route; the
remote group is the ``Remote:`` line of ``CLAUDE.md`` with rule 1 of the GitLab skill
rules. No tracked current file may name the old project path; the historical records
(``specs/`` and the acceptance record) are excluded. The real addresses are read from
the tracked files at run time and the old path is built from the group name, so this
file holds no address of the project.
"""

# Standard libraries
import re
import tomllib
import urllib.parse
from pathlib import Path

# Third-party packages
import pytest

# Local application
# None

# Change-log and issues suffixes by host; any other host is a GitLab instance.
GITHUB_SUFFIXES = ("/blob/main/CHANGELOG.md", "/issues")
GITLAB_SUFFIXES = ("/-/blob/main/CHANGELOG.md", "/-/issues")
GITHUB_HOST = "github.com"
SUFFIXES = {GITHUB_HOST: GITHUB_SUFFIXES}
SENTENCE = "The project lives at "
UPDATE_COMMAND = "git remote set-url origin "
REMOTE_LINE = re.compile(r"^Remote: `([^`]+)`", re.MULTILINE)
# Rule 1 runs from "1. " to the next numbered rule; it may wrap over several lines.
RULE_ONE = re.compile(r"^1\. (.*?)(?=^\d+\. |\Z)", re.MULTILINE | re.DOTALL)
ADDRESS = re.compile(r"`((?:[\w.-]+@|https?://)[^`]+)`")
SSH_FORM = re.compile(r"[\w.-]+@([\w.-]+):(.+)")
EXCLUDED_PREFIXES = ("specs/",)
EXCLUDED_FILES = ("docs/user-acceptance-testing.md",)
MINIMUM_SCANNED = 448  # about 90% of the 498 tracked files that are not excluded


def parse_address(*, address: str) -> tuple[str, str] | None:
    """Return ``(host, project path)`` of an ssh or http(s) address, or ``None``."""
    ssh = SSH_FORM.fullmatch(address)
    if ssh is not None:
        host, path = ssh.groups()
    else:
        parsed = urllib.parse.urlparse(address)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            return None
        host, path = parsed.netloc, parsed.path
    path = path.strip("/").removesuffix(".git")
    return (host, path) if path else None


def site_errors(*, urls: dict[str, str], readme: str) -> list[str]:
    """Return what breaks the agreement of the site group (empty when it agrees)."""
    repository = urls.get("Repository", "")
    if parse_address(address=repository) is None:
        return [f"Repository is not an address: {repository!r}"]
    host = urllib.parse.urlparse(repository).netloc
    changelog, issues = SUFFIXES.get(host, GITLAB_SUFFIXES)
    expected = {
        "Homepage": repository,
        "Changelog": repository + changelog,
        "Issues": repository + issues,
    }
    errors = [
        f"{name} is {urls.get(name)!r}, expected {value!r}"
        for name, value in expected.items()
        if urls.get(name) != value
    ]
    if readme.count(f"{SENTENCE}{repository} ") != 1:
        errors.append("the README address sentence does not name the repository")
    if f"git+{repository}.git@v" not in readme:
        errors.append("the README Git route does not name the repository")
    return errors


def remote_address(*, claude: str) -> str:
    """Return the address on the ``Remote:`` line of ``CLAUDE.md`` (empty if none)."""
    match = REMOTE_LINE.search(claude)
    return match.group(1) if match else ""


def remote_errors(*, claude: str, rules: str) -> list[str]:
    """Return what breaks the agreement of the remote group (empty when it agrees)."""
    rule = RULE_ONE.search(rules)
    match = ADDRESS.search(rule.group(1)) if rule else None
    first = parse_address(address=remote_address(claude=claude))
    second = parse_address(address=match.group(1)) if match else None
    if first is None:
        return ["CLAUDE.md has no Remote: address"]
    if second is None:
        return ["rule 1 of the skill rules names no remote address"]
    if first != second:
        return [f"CLAUDE.md names {first}, the skill rules name {second}"]
    return []


def old_project_path(*, remote: str) -> str:
    """Return the old project path: the project was named like its group."""
    parsed = parse_address(address=remote)
    assert parsed is not None, remote
    group = parsed[1].split("/")[0]
    return f"{group}/{group}"


def is_excluded(*, name: str) -> bool:
    """Tell whether a tracked file is a historical record."""
    return name.startswith(EXCLUDED_PREFIXES) or name in EXCLUDED_FILES


def old_address_lines(*, texts: dict[str, str], old: str) -> list[str]:
    """Return ``file:line`` for every current line that names the old project path."""
    # A neighbouring word character or dash means a longer name, such as the new one.
    pattern = re.compile(r"(?<![\w-])" + re.escape(old) + r"(?![\w-])", re.IGNORECASE)
    return [
        f"{name}:{number}"
        for name, text in sorted(texts.items())
        if not is_excluded(name=name)
        for number, line in enumerate(text.splitlines(), start=1)
        if pattern.search(line)
    ]


def readme_update_errors(*, readme: str, remote: str) -> list[str]:
    """Return an error unless the README shows the remote update command."""
    if f"{UPDATE_COMMAND}{remote}" in readme:
        return []
    return [f"the README does not show `{UPDATE_COMMAND}{remote}`"]


def read_urls(*, root: Path) -> dict[str, str]:
    """Return the ``[project.urls]`` table of the project file under ``root``."""
    text = (root / "pyproject.toml").read_text(encoding="utf-8")
    return tomllib.loads(text)["project"]["urls"]


# The tree.


@pytest.mark.infrastructure
def test_the_site_group_names_one_address(
    tracked_text_files: dict[str, str], repository_root: Path
) -> None:
    """Show that the site group names one address."""
    # Arrange
    urls = read_urls(root=repository_root)

    # Act / Assert
    assert site_errors(urls=urls, readme=tracked_text_files["README.md"]) == []


@pytest.mark.infrastructure
def test_the_remote_group_names_one_address(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that the remote group names one address."""
    # Act
    errors = remote_errors(
        claude=tracked_text_files["CLAUDE.md"],
        rules=tracked_text_files[".claude/gitlab-skill-rules.md"],
    )

    # Assert
    assert errors == []


@pytest.mark.infrastructure
def test_no_current_file_names_the_old_project_path(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that no current file names the old project path."""
    # Arrange
    remote = remote_address(claude=tracked_text_files["CLAUDE.md"])
    old = old_project_path(remote=remote)

    # Act
    scanned = [n for n in tracked_text_files if not is_excluded(name=n)]

    # Assert
    assert len(scanned) >= MINIMUM_SCANNED
    assert old_address_lines(texts=tracked_text_files, old=old) == []


@pytest.mark.infrastructure
def test_the_readme_shows_the_remote_update_command(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that the readme shows the remote update command."""
    # Arrange
    remote = remote_address(claude=tracked_text_files["CLAUDE.md"])

    # Act / Assert
    assert (
        readme_update_errors(readme=tracked_text_files["README.md"], remote=remote)
        == []
    )


def host_errors(*, repository: str, remote: str) -> list[str]:
    """Return an error unless the site is on GitHub and the remote is not (feature 012).

    The project site moved to the public GitHub repository; changes are still made
    only on GitLab, so the remote group never names GitHub.
    """
    site = parse_address(address=repository)
    origin = parse_address(address=remote)
    errors = []
    if site is None or site[0] != GITHUB_HOST:
        errors.append(f"the project site is not on {GITHUB_HOST}: {repository!r}")
    if origin is None or origin[0] == GITHUB_HOST:
        errors.append(f"the remote is not a GitLab address: {remote!r}")
    return errors


@pytest.mark.infrastructure
def test_the_site_is_on_github_and_the_remote_on_gitlab(
    tracked_text_files: dict[str, str], repository_root: Path
) -> None:
    """Show that the site is on github and the remote on gitlab."""
    # Arrange
    repository = read_urls(root=repository_root)["Repository"]
    remote = remote_address(claude=tracked_text_files["CLAUDE.md"])

    # Act / Assert
    assert host_errors(repository=repository, remote=remote) == []


# The checks themselves, on made-up addresses.

REPOSITORY = "http://git.example.test/puzzles/solver"
GITHUB = "https://github.com/someone/solver"
REMOTE = "git@git.example.test:puzzles/solver.git"


def make_urls(*, repository: str, suffixes: tuple[str, str]) -> dict[str, str]:
    """Return a site group whose entries all agree with ``repository``."""
    return {
        "Homepage": repository,
        "Repository": repository,
        "Changelog": repository + suffixes[0],
        "Issues": repository + suffixes[1],
    }


def make_readme(*, repository: str) -> str:
    """Return a README text whose sentence and Git route name ``repository``."""
    return (
        f"{SENTENCE}{repository} (relative links work there).\n"
        f"Install with `uv pip install git+{repository}.git@vX.Y.Z`.\n"
    )


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    ("repository", "suffixes"),
    [(REPOSITORY, GITLAB_SUFFIXES), (GITHUB, GITHUB_SUFFIXES)],
)
def test_the_site_check_accepts_an_agreeing_group(
    repository: str, suffixes: tuple[str, str]
) -> None:
    """Show that the site check accepts an agreeing group."""
    # Arrange
    urls = make_urls(repository=repository, suffixes=suffixes)

    # Act / Assert
    assert site_errors(urls=urls, readme=make_readme(repository=repository)) == []


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    ("entry", "value", "readme_address"),
    [
        ("Homepage", REPOSITORY + "-old", REPOSITORY),
        ("Issues", REPOSITORY + GITHUB_SUFFIXES[1], REPOSITORY),
        (None, None, REPOSITORY + "-old"),
    ],
)
def test_the_site_check_reports_a_changed_member(
    entry: str | None, value: str | None, readme_address: str
) -> None:
    """Show that the site check reports a changed member."""
    # Arrange
    urls = make_urls(repository=REPOSITORY, suffixes=GITLAB_SUFFIXES)
    if entry is not None and value is not None:
        urls[entry] = value

    # Act
    errors = site_errors(urls=urls, readme=make_readme(repository=readme_address))

    # Assert
    assert errors != []


@pytest.mark.infrastructure
def test_the_site_check_reports_a_repository_that_is_no_address() -> None:
    """Show that the site check reports a repository that is no address."""
    # Arrange
    urls = make_urls(repository="not an address", suffixes=GITLAB_SUFFIXES)

    # Act / Assert
    assert site_errors(urls=urls, readme="") == [
        "Repository is not an address: 'not an address'"
    ]


def make_rules(*, address: str) -> str:
    """Return skill rules whose rule 1 names ``address``."""
    return (
        "# Rules\n\n"
        "1. Use only `git` and `glab`. The remote is `origin`\n"
        f"   (`{address}`) on the host.\n"
        "2. Approval first.\n"
    )


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    "rules_address", [REMOTE, "http://git.example.test/puzzles/solver.git"]
)
def test_the_remote_check_accepts_one_project_in_either_form(
    rules_address: str,
) -> None:
    """Show that the remote check accepts one project in either form."""
    # Arrange
    claude = f"Intro.\nRemote: `{REMOTE}`.\n"

    # Act / Assert
    assert remote_errors(claude=claude, rules=make_rules(address=rules_address)) == []


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    ("claude", "rules"),
    [
        (
            f"Remote: `{REMOTE}`.",
            make_rules(address="git@git.example.test:other/x.git"),
        ),
        (
            f"Remote: `{REMOTE}`.",
            make_rules(address="git@elsewhere.test:puzzles/solver"),
        ),
        (f"Remote: `{REMOTE}`.", f"1. The remote is `origin`.\n2. Not `{REMOTE}`.\n"),
        ("No remote line here.", make_rules(address=REMOTE)),
    ],
)
def test_the_remote_check_reports_a_disagreement_or_a_missing_address(
    claude: str, rules: str
) -> None:
    """Show that the remote check reports a disagreement or a missing address."""
    # Act / Assert
    assert remote_errors(claude=claude, rules=rules) != []


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    "texts",
    [
        {"README.md": "see git@h.test:puzzles/puzzles-solver.git\n"},
        {
            "specs/001/spec.md": "http://h.test/puzzles/puzzles\n",
            "docs/user-acceptance-testing.md": "git@h.test:puzzles/puzzles.git\n",
        },
    ],
)
def test_the_old_path_search_ignores_longer_names_and_the_records(
    texts: dict[str, str],
) -> None:
    """Show that the old path search ignores longer names and the records."""
    # Act / Assert
    assert old_address_lines(texts=texts, old="puzzles/puzzles") == []


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    "texts",
    [
        {"README.md": "intro\nlives at http://h.test/puzzles/puzzles now\n"},
        {"CLAUDE.md": "intro\nRemote: `git@h.test:puzzles/puzzles.git`.\n"},
        {
            "pyproject.toml": 'a = 1\nIssues = "http://h.test/Puzzles/Puzzles/-/issues"\n'
        },
    ],
)
def test_the_old_path_search_reports_the_line(texts: dict[str, str]) -> None:
    """Show that the old path search reports the line."""
    # Arrange
    (name,) = texts

    # Act / Assert
    assert old_address_lines(texts=texts, old="puzzles/puzzles") == [f"{name}:2"]


@pytest.mark.infrastructure
def test_the_old_path_is_the_group_twice() -> None:
    """Show that the old path is the group twice."""
    # Act / Assert
    assert old_project_path(remote=REMOTE) == "puzzles/puzzles"


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    "readme",
    [
        f"Update a clone with `{UPDATE_COMMAND}{REMOTE}`.\n",
        f"```bash\n{UPDATE_COMMAND}{REMOTE}\n```\n",
    ],
)
def test_the_update_check_accepts_the_command(readme: str) -> None:
    """Show that the update check accepts the command."""
    # Act / Assert
    assert readme_update_errors(readme=readme, remote=REMOTE) == []


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    "readme",
    [
        "No command here.\n",
        f"`{UPDATE_COMMAND}git@git.example.test:puzzles/puzzles.git`\n",
        f"`git remote set-url upstream {REMOTE}`\n",
    ],
)
def test_the_update_check_reports_a_missing_or_wrong_command(readme: str) -> None:
    """Show that the update check reports a missing or wrong command."""
    # Act / Assert
    assert readme_update_errors(readme=readme, remote=REMOTE) != []


@pytest.mark.infrastructure
@pytest.mark.parametrize("address", ["", "ftp://h.test/x", "http://h.test/", "word"])
def test_parse_address_rejects_what_is_not_a_project_address(address: str) -> None:
    """Show that parse address rejects what is not a project address."""
    # Act / Assert
    assert parse_address(address=address) is None


@pytest.mark.infrastructure
def test_the_host_check_accepts_a_github_site_and_a_gitlab_remote() -> None:
    """Show that the host check accepts a github site and a gitlab remote."""
    # Act / Assert
    assert host_errors(repository=GITHUB, remote=REMOTE) == []


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    ("repository", "remote"),
    [
        (REPOSITORY, REMOTE),
        (GITHUB, "git@github.com:someone/solver.git"),
    ],
)
def test_the_host_check_reports_a_site_off_github_or_a_github_remote(
    repository: str, remote: str
) -> None:
    """Show that the host check reports a site off github or a github remote."""
    # Act / Assert
    assert len(host_errors(repository=repository, remote=remote)) == 1
