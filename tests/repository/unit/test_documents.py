"""Unit tests: the documents say what is true about the package.

Covers FR-016, FR-017 and FR-021.

They read the tracked files only. The acceptance record and the specifications are
historical and excluded. Phrases that must not appear are built by concatenation, so
this file never matches itself.
"""

import re
import shlex
import shutil
import subprocess
import tomllib
import urllib.parse
lazy from pathlib import Path

import pytest

from tools import session_snapshot

OLD_NAME = "advent-of-code"
OLD_TEXTS = (OLD_NAME + "/0.1.0", OLD_NAME + "/<version>")
LITERAL_VERSION = OLD_NAME + "-framework/0."
BANNED_PHRASES = ("not an " + "installable package", "non-" + "installable")
FROM_FILE = "from `pyproject" + ".toml`"  # split, so this file never matches itself
FROM_PROJECT_FILE = re.compile(r"(?<!not )from `pyproject\.toml`")
SCOPE_SENTENCE = (
    "This licence covers this repository's own code only; Advent of Code puzzle text "
    "and inputs are not included and are never committed or redistributed."
)
DOCUMENTS = (
    "README.md",
    "CLAUDE.md",
    "docs/working-agreements.md",
    "docs/README.md",
)
README_HEADINGS = ("Framework boundary", "Maintaining", "Licence")


def checked_files(*, texts: dict[str, str]) -> dict[str, str]:
    """Return the documents and everything tracked under ``tests/``."""
    return {
        name: text
        for name, text in texts.items()
        if name in DOCUMENTS or name.startswith("tests/")
    }


def problems(*, texts: dict[str, str]) -> list[str]:
    """Return one message per statement that is no longer true."""
    found = []
    for name, text in sorted(checked_files(texts=texts).items()):
        for number, line in enumerate(text.splitlines(), start=1):
            where = f"{name}:{number}"
            found += [
                f"{where}: old identification text {old}"
                for old in OLD_TEXTS
                if old in line
            ]
            if LITERAL_VERSION in line:
                found.append(f"{where}: literal version in the identification text")
            found += [
                f"{where}: says {phrase!r}"
                for phrase in BANNED_PHRASES
                if phrase in line.lower()
            ]
            names_identity = "name and version" in line or "identification" in line
            if names_identity and FROM_PROJECT_FILE.search(line):
                found.append(f"{where}: says the identity comes from the project file")
    return found


@pytest.mark.unit
def test_no_document_or_test_quotes_a_statement_that_is_no_longer_true(
    tracked_text_files: dict[str, str],
) -> None:
    assert len(checked_files(texts=tracked_text_files)) >= 200
    assert problems(texts=tracked_text_files) == []


@pytest.mark.unit
def test_the_readme_states_the_licence_scope_and_has_the_maintainer_sections(
    tracked_text_files: dict[str, str],
) -> None:
    readme = tracked_text_files["README.md"]

    assert SCOPE_SENTENCE in readme
    for heading in README_HEADINGS:
        assert re.search(rf"^#+ .*{heading}", readme, re.MULTILINE), heading


@pytest.mark.unit
@pytest.mark.parametrize(
    "line",
    [
        "the User-Agent is " + OLD_NAME + "/0.1.0 (me)",
        "sends " + OLD_NAME + "/<version> (me)",
        "sends " + LITERAL_VERSION + "2.0",
        "This workspace is not an " + "installable package.",
        "a non-" + "installable workspace",
        "the identification comes " + FROM_FILE,
        "the name and version " + FROM_FILE,
    ],
)
def test_each_stale_statement_is_reported(line: str) -> None:
    found = problems(texts={"README.md": line + "\n"})

    assert len(found) == 1
    assert found[0].startswith("README.md:1:")


@pytest.mark.unit
def test_the_current_statements_are_accepted_and_history_is_ignored() -> None:
    texts = {
        "README.md": (
            "carries advent-of-code-framework/<version>, not from `pyproject.toml`\n"
        ),
        "docs/user-acceptance-testing.md": OLD_TEXTS[0] + "\n",
        "specs/001/spec.md": "not an " + "installable package\n",
    }

    assert problems(texts=texts) == []


OLD_KEYWORD_RULE = "declare keyword-only " + "parameters"
SUPERSEDED_NOTE = "Superseded for the framework's own signatures by feature 006"
KEPT_CONTRACTS = re.compile(r"specs/00[1-5]-[^/]+/contracts/[^/]+\.md")
MINIMUM_KEPT_CONTRACTS = 5


@pytest.mark.unit
def test_claude_md_states_the_keyword_rule_of_constitution_three(
    tracked_text_files: dict[str, str],
) -> None:
    text = tracked_text_files["CLAUDE.md"]

    assert OLD_KEYWORD_RULE not in text
    assert "every argument named" in text
    assert "positional-or-keyword" in text
    assert "Principle IX" in text
    assert "a guard test enforces it" in text
    assert "are to be positional-or-keyword" not in text


@pytest.mark.unit
def test_the_working_agreements_name_principle_nine(
    tracked_text_files: dict[str, str],
) -> None:
    text = tracked_text_files["docs/working-agreements.md"]

    assert "Principle IX" in text
    assert "Approval of a plan does not carry over" in text


@pytest.mark.unit
def test_the_readme_says_the_project_calls_the_framework_by_keyword(
    tracked_text_files: dict[str, str],
) -> None:
    readme = tracked_text_files["README.md"]

    assert (
        "call framework functions and methods by keyword, every argument named"
        in readme
    )
    assert "accept positional arguments in the documented order" in readme


@pytest.mark.unit
def test_every_kept_contract_that_says_keyword_only_is_marked_superseded(
    tracked_text_files: dict[str, str],
) -> None:
    contracts = {
        name: text
        for name, text in tracked_text_files.items()
        if KEPT_CONTRACTS.fullmatch(name) and "keyword-only" in text
    }
    unmarked = [
        name
        for name, text in sorted(contracts.items())
        if SUPERSEDED_NOTE not in "\n".join(text.splitlines()[:3])
    ]
    own = [
        name
        for name, text in tracked_text_files.items()
        if name.startswith("specs/006-")
        and "/contracts/" in name
        and SUPERSEDED_NOTE in text
    ]

    assert len(contracts) >= MINIMUM_KEPT_CONTRACTS
    assert unmarked == []
    assert own == []


@pytest.mark.unit
def test_the_readme_describes_the_explicit_settings_repair(
    tracked_text_files: dict[str, str],
) -> None:
    readme = tracked_text_files["README.md"]

    assert "repair_settings" in readme
    assert "dry_run=True" in readme
    assert "never called by a read" in readme
    assert "remove old backups by hand" in readme
    assert "is never repaired" not in readme


@pytest.mark.unit
def test_claude_md_names_the_repair_as_explicit_and_owner_invoked(
    tracked_text_files: dict[str, str],
) -> None:
    text = tracked_text_files["CLAUDE.md"]

    assert "`repair_settings`" in text
    assert "explicit and owner-invoked" in text
    assert "dry run" in text


HANDOFF = "docs/session-handoff.md"
NOTES_SECTIONS = ("## decisions", "## todo", "## gitlab", "## plans")
MANUAL_CHECK = re.compile(r"^grep -rPl .+$", re.MULTILINE)
PLANTED_HEX = "0123456789abcdef" * 6  # 96 hex characters, built at run time


def manual_check_command(*, text: str, folder: Path) -> list[str]:
    """Return the documented manual scan command, pointed at ``folder``."""
    match = MANUAL_CHECK.search(text)
    assert match is not None, "the handoff document has no grep -rPl command"
    return shlex.split(
        match.group(0).replace("local/session-state/<UTC timestamp>", str(folder))
    )


@pytest.mark.unit
def test_the_handoff_document_names_the_script_and_how_to_run_it(
    tracked_text_files: dict[str, str],
) -> None:
    text = tracked_text_files[HANDOFF]

    assert "tools/session_snapshot.py" in text
    assert "uv run python tools/session_snapshot.py" in text
    assert "--notes" in text
    for section in NOTES_SECTIONS:
        assert section in text, section
    assert "the script runs the same scan" in text
    assert "ERE" in text


@pytest.mark.unit
def test_the_documented_manual_check_is_a_perl_pattern_grep(
    tracked_text_files: dict[str, str],
) -> None:
    text = tracked_text_files[HANDOFF]

    assert "grep -rPl" in text
    assert "grep -rEl" not in text
    assert '(?<!hash = "sha256:)' in text


@pytest.mark.unit
def test_the_documented_check_finds_tokens_and_ignores_lock_file_hashes(
    tracked_text_files: dict[str, str], tmp_path: Path
) -> None:
    grep = shutil.which("grep")
    if grep is None:
        pytest.skip("grep is not on PATH")
    (tmp_path / "hex.txt").write_text("x " + PLANTED_HEX, encoding="utf-8")
    (tmp_path / "cookie.txt").write_text("session=" + "ab" * 12, encoding="utf-8")
    (tmp_path / "gitlab.txt").write_text("glpat-" + "x" * 12, encoding="utf-8")
    (tmp_path / "lock.txt").write_text(
        'hash = "sha256:' + "a" * 64 + '"', encoding="utf-8"
    )
    (tmp_path / "bare.txt").write_text("sha256:" + "a" * 64, encoding="utf-8")
    (tmp_path / "gitlab2.txt").write_text("gl" + "cbt-" + "x" * 12, encoding="utf-8")
    (tmp_path / "github.txt").write_text("gh" + "p_" + "A1" * 10, encoding="utf-8")
    (tmp_path / "key.txt").write_text(
        "-----BEGIN " + "RSA PRIVATE KEY" + "-----", encoding="utf-8"
    )
    (tmp_path / "url.txt").write_text(
        "https" + "://" + "user" + ":" + "pass" + "@host/x", encoding="utf-8"
    )
    (tmp_path / "commit.txt").write_text("a" * 40, encoding="utf-8")
    command = manual_check_command(text=tracked_text_files[HANDOFF], folder=tmp_path)

    done = subprocess.run(  # noqa: S603  # the documented command, fixed arguments
        [grep, *command[1:]], capture_output=True, text=True, check=False
    )

    listed = sorted(Path(line).name for line in done.stdout.splitlines())
    assert listed == [
        "bare.txt",
        "cookie.txt",
        "github.txt",
        "gitlab.txt",
        "gitlab2.txt",
        "hex.txt",
        "key.txt",
        "url.txt",
    ]


@pytest.mark.unit
def test_claude_md_names_the_tools_folder_and_the_script(
    tracked_text_files: dict[str, str],
) -> None:
    text = tracked_text_files["CLAUDE.md"]

    assert "- `tools/` " in text
    assert "tests/tools" in text
    assert "tools/session_snapshot.py" in text
    assert "docs/session-handoff.md" in text


@pytest.mark.unit
def test_the_readme_has_a_line_on_the_tools_folder(
    tracked_text_files: dict[str, str],
) -> None:
    readme = tracked_text_files["README.md"]

    assert "`tools/`" in readme
    assert "session_snapshot.py" in readme


@pytest.mark.unit
def test_the_working_agreements_describe_the_change_log_and_the_release_script(
    tracked_text_files: dict[str, str],
) -> None:
    text = tracked_text_files["docs/working-agreements.md"]

    assert "There is no `CHANGELOG.md`" not in text
    assert "`CHANGELOG.md`" in text
    assert "tools/release.py" in text
    assert "dry run" in text
    assert "each feature is one minor release" in text.lower()
    assert "close-out merge request" in text


@pytest.mark.unit
def test_the_readme_and_claude_md_name_the_release_script_and_the_change_log(
    tracked_text_files: dict[str, str],
) -> None:
    for name in ("README.md", "CLAUDE.md"):
        text = tracked_text_files[name]

        assert "tools/release.py" in text, name
        assert "CHANGELOG.md" in text, name


@pytest.mark.unit
def test_the_readme_says_the_sdist_holds_it_and_gives_the_project_address(
    tracked_text_files: dict[str, str], repository_root: Path
) -> None:
    readme = tracked_text_files["README.md"]
    project = tomllib.loads(
        (repository_root / "pyproject.toml").read_text(encoding="utf-8")
    )["project"]
    address = project["urls"]["Repository"]

    assert "the source distribution also holds this README" in readme
    assert readme.count(f"The project lives at {address} ") == 1


WORKING_AGREEMENT_PHRASES = (
    "python -m tools.release",
    "dry run",
    "close-out merge request",
    "python -m tools.history_audit",
    "audited HEAD",
    "lightweight tag",
    "never deleted",
    "manual `publish` job",
    "delete the uploaded file",
    "needs no credentials",
    "TODO-011",
    "TODO-012",
    "stays out of the source distribution",
    "never overwritten",
)
CLAUDE_PHRASES = (
    "tools/history_audit.py",
    "tools/history_audit.toml",
    "tools/registry_check.py",
    "manual `publish` job",
    "never from CI",
    "Nothing leaves",
)
EDITED_DOCUMENTS = ("README.md", "docs/working-agreements.md", "CLAUDE.md")


def project_address(*, root: Path) -> str:
    """Return the repository address of the project file."""
    project = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    return project["project"]["urls"]["Repository"]


@pytest.mark.unit
def test_the_readme_gives_the_registry_route_and_the_git_route(
    tracked_text_files: dict[str, str], repository_root: Path
) -> None:
    readme = tracked_text_files["README.md"]
    address = project_address(root=repository_root)
    parsed = urllib.parse.urlparse(address)
    base = f"{parsed.scheme}://{parsed.netloc}"

    assert "### Installing" in readme
    assert "uv pip install advent-of-code-framework" in readme
    assert f"--index gitlab={base}/api/v4/projects/79/packages/pypi/simple" in readme
    assert f"--allow-insecure-host {parsed.netloc}" in readme
    assert "UV_INDEX_GITLAB_USERNAME" not in readme
    assert "UV_INDEX_GITLAB_PASSWORD" not in readme
    assert "can be read without credentials" in readme
    assert "the other dependencies still come from the default index" in readme
    assert f"git+{address}.git@v" in readme
    assert "needs read access to the repository" in readme


@pytest.mark.unit
def test_the_working_agreements_describe_the_release_flow_end_to_end(
    tracked_text_files: dict[str, str],
) -> None:
    text = tracked_text_files["docs/working-agreements.md"]
    section = text[text.index("## 7. Versions") :]

    missing = [phrase for phrase in WORKING_AGREEMENT_PHRASES if phrase not in section]
    assert missing == []


@pytest.mark.unit
def test_claude_md_names_the_audit_the_registry_check_and_the_publish_job(
    tracked_text_files: dict[str, str],
) -> None:
    text = tracked_text_files["CLAUDE.md"]

    assert [phrase for phrase in CLAUDE_PHRASES if phrase not in text] == []


@pytest.mark.unit
def test_the_edited_documents_hold_no_token_like_text(
    tracked_text_files: dict[str, str],
) -> None:
    for name in EDITED_DOCUMENTS:
        assert session_snapshot.scan_text(tracked_text_files[name]) == [], name
