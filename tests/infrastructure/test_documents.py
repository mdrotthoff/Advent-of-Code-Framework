"""Unit tests: the documents say what is true about the package.

Covers FR-016, FR-017 and FR-021.

They read the tracked files only. The acceptance record and the specifications are
historical and excluded. Phrases that must not appear are built by concatenation, so
this file never matches itself.
"""

# Standard libraries
import re
import shlex
import shutil
import subprocess
import tomllib
from pathlib import Path

# Third-party packages
import pytest

# Local application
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
    "PYTEST.md",
    "PYTHON.md",
    "LOGGING.md",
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


@pytest.mark.infrastructure
def test_no_document_or_test_quotes_a_statement_that_is_no_longer_true(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that no document or test quotes a statement that is no longer true."""
    # Act / Assert
    assert len(checked_files(texts=tracked_text_files)) >= 200
    assert "PYTEST.md" in checked_files(texts=tracked_text_files)
    assert problems(texts=tracked_text_files) == []


@pytest.mark.infrastructure
def test_the_readme_states_the_licence_scope_and_has_the_maintainer_sections(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that the readme states the licence scope and has the maintainer sections."""
    # Arrange
    readme = tracked_text_files["README.md"]

    # Act / Assert
    assert SCOPE_SENTENCE in readme
    for heading in README_HEADINGS:
        assert re.search(rf"^#+ .*{heading}", readme, re.MULTILINE), heading


@pytest.mark.infrastructure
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
    """Show that each stale statement is reported."""
    # Act
    found = problems(texts={"README.md": line + "\n"})

    # Assert
    assert len(found) == 1
    assert found[0].startswith("README.md:1:")


@pytest.mark.infrastructure
def test_the_current_statements_are_accepted_and_history_is_ignored() -> None:
    """Show that the current statements are accepted and history is ignored."""
    # Arrange
    texts = {
        "README.md": (
            "carries advent-of-code-framework/<version>, not from `pyproject.toml`\n"
        ),
        "docs/user-acceptance-testing.md": OLD_TEXTS[0] + "\n",
        "specs/001/spec.md": "not an " + "installable package\n",
    }

    # Act / Assert
    assert problems(texts=texts) == []


OLD_KEYWORD_RULE = "declare keyword-only " + "parameters"
SUPERSEDED_NOTE = "Superseded for the framework's own signatures by feature 006"
KEPT_CONTRACTS = re.compile(r"specs/00[1-5]-[^/]+/contracts/[^/]+\.md")
MINIMUM_KEPT_CONTRACTS = 5


@pytest.mark.infrastructure
def test_claude_md_states_the_keyword_rule_of_constitution_three(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that claude md states the keyword rule of constitution three."""
    # Arrange
    text = tracked_text_files["CLAUDE.md"]

    # Act / Assert
    assert OLD_KEYWORD_RULE not in text
    assert "every argument named" in text
    assert "positional-or-keyword" in text
    assert "Principle IX" in text
    assert "a guard test enforces it" in text
    assert "are to be positional-or-keyword" not in text


@pytest.mark.infrastructure
def test_the_working_agreements_name_principle_nine(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that the working agreements name principle nine."""
    # Arrange
    text = tracked_text_files["docs/working-agreements.md"]

    # Act / Assert
    assert "Principle IX" in text
    assert "Approval of a plan does not carry over" in text


@pytest.mark.infrastructure
def test_the_readme_says_the_project_calls_the_framework_by_keyword(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that the readme says the project calls the framework by keyword."""
    # Arrange
    readme = tracked_text_files["README.md"]

    # Act / Assert
    assert (
        "call framework functions and methods by keyword, every argument named"
        in readme
    )
    assert "accept positional arguments in the documented order" in readme


@pytest.mark.infrastructure
def test_every_kept_contract_that_says_keyword_only_is_marked_superseded(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that every kept contract that says keyword only is marked superseded."""
    # Arrange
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

    # Act / Assert
    assert len(contracts) >= MINIMUM_KEPT_CONTRACTS
    assert unmarked == []
    assert own == []


@pytest.mark.infrastructure
def test_the_readme_describes_the_explicit_settings_repair(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that the readme describes the explicit settings repair."""
    # Arrange
    readme = tracked_text_files["README.md"]

    # Act / Assert
    assert "repair_settings" in readme
    assert "dry_run=True" in readme
    assert "never called by a read" in readme
    assert "remove old backups by hand" in readme
    assert "is never repaired" not in readme


@pytest.mark.infrastructure
def test_claude_md_names_the_repair_as_explicit_and_owner_invoked(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that claude md names the repair as explicit and owner invoked."""
    # Arrange
    text = tracked_text_files["CLAUDE.md"]

    # Act / Assert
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


@pytest.mark.infrastructure
def test_the_handoff_document_names_the_script_and_how_to_run_it(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that the handoff document names the script and how to run it."""
    # Arrange
    text = tracked_text_files[HANDOFF]

    # Act / Assert
    assert "tools/session_snapshot.py" in text
    assert "uv run python tools/session_snapshot.py" in text
    assert "--notes" in text
    for section in NOTES_SECTIONS:
        assert section in text, section
    assert "the script runs the same scan" in text
    assert "ERE" in text


@pytest.mark.infrastructure
def test_the_documented_manual_check_is_a_perl_pattern_grep(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that the documented manual check is a perl pattern grep."""
    # Arrange
    text = tracked_text_files[HANDOFF]

    # Act / Assert
    assert "grep -rPl" in text
    assert "grep -rEl" not in text
    assert '(?<!hash = "sha256:)' in text


@pytest.mark.infrastructure
def test_the_documented_check_finds_tokens_and_ignores_lock_file_hashes(
    tracked_text_files: dict[str, str], tmp_path: Path
) -> None:
    """Show that the documented check finds tokens and ignores lock file hashes."""
    # Arrange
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

    # Act
    listed = sorted(Path(line).name for line in done.stdout.splitlines())

    # Assert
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


@pytest.mark.infrastructure
def test_claude_md_names_the_tools_folder_and_the_script(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that claude md names the tools folder and the script."""
    # Arrange
    text = tracked_text_files["CLAUDE.md"]

    # Act / Assert
    assert "- `tools/` " in text
    assert "tests/tools" in text
    assert "tools/session_snapshot.py" in text
    assert "docs/session-handoff.md" in text


@pytest.mark.infrastructure
def test_the_readme_has_a_line_on_the_tools_folder(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that the readme has a line on the tools folder."""
    # Arrange
    readme = tracked_text_files["README.md"]

    # Act / Assert
    assert "`tools/`" in readme
    assert "session_snapshot.py" in readme


@pytest.mark.infrastructure
def test_the_working_agreements_describe_the_change_log_and_the_release_script(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that the working agreements describe the change log and release script."""
    # Arrange
    text = tracked_text_files["docs/working-agreements.md"]

    # Act / Assert
    assert "There is no `CHANGELOG.md`" not in text
    assert "`CHANGELOG.md`" in text
    assert "tools/release.py" in text
    assert "dry run" in text
    assert "each feature is one minor release" in text.lower()
    assert "close-out merge request" in text


@pytest.mark.infrastructure
def test_the_readme_and_claude_md_name_the_release_script_and_the_change_log(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that the readme and claude md name the release script and the change log."""
    # Act / Assert
    for name in ("README.md", "CLAUDE.md"):
        text = tracked_text_files[name]

        assert "tools/release.py" in text, name
        assert "CHANGELOG.md" in text, name


@pytest.mark.infrastructure
def test_the_readme_says_the_sdist_holds_it_and_gives_the_project_address(
    tracked_text_files: dict[str, str], repository_root: Path
) -> None:
    """Show that the readme says the sdist holds it and gives the project address."""
    # Arrange
    readme = tracked_text_files["README.md"]
    project = tomllib.loads(
        (repository_root / "pyproject.toml").read_text(encoding="utf-8")
    )["project"]
    address = project["urls"]["Repository"]

    # Act / Assert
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
)
EDITED_DOCUMENTS = ("README.md", "docs/working-agreements.md", "CLAUDE.md")


def project_address(*, root: Path) -> str:
    """Return the repository address of the project file."""
    project = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    return project["project"]["urls"]["Repository"]


@pytest.mark.infrastructure
def gitlab_host(*, claude: str) -> str:
    """Return the GitLab host named on the ``Remote:`` line of ``CLAUDE.md``."""
    match = re.search(r"^Remote: `[\w.-]+@([\w.-]+):", claude, re.MULTILINE)
    assert match is not None, "CLAUDE.md has no ssh Remote: line"
    return match.group(1)


@pytest.mark.infrastructure
def test_gitlab_host_reads_the_remote_line() -> None:
    """Show that gitlab host reads the remote line."""
    # Arrange
    claude = "Intro.\nRemote: `git@git.example.test:group/name.git`.\n"

    # Act / Assert
    assert gitlab_host(claude=claude) == "git.example.test"


@pytest.mark.infrastructure
def test_the_readme_gives_the_registry_route_and_the_git_route(
    tracked_text_files: dict[str, str], repository_root: Path
) -> None:
    """Show that the readme gives the registry route and the git route."""
    # Arrange
    readme = tracked_text_files["README.md"]
    address = project_address(root=repository_root)
    # The registry stays on GitLab (plain http); the project site is on GitHub.
    host = gitlab_host(claude=tracked_text_files["CLAUDE.md"])
    base = f"http://{host}"

    # Act / Assert
    assert "### Installing" in readme
    assert "uv pip install advent-of-code-framework" in readme
    assert f"--index gitlab={base}/api/v4/projects/79/packages/pypi/simple" in readme
    assert f"--allow-insecure-host {host}" in readme
    assert "UV_INDEX_GITLAB_USERNAME" not in readme
    assert "UV_INDEX_GITLAB_PASSWORD" not in readme
    assert "can be read without credentials" in readme
    assert "the other dependencies still come from the default index" in readme
    assert f"git+{address}.git@v" in readme
    assert address.startswith("https://github.com/")
    route = flat(text=readme[readme.index("The **Git route**") :].split("\n\n")[0])
    assert "the public GitHub repository" in route
    assert "needs no credentials" in route
    assert "Because the repository is " + "private" not in readme
    assert "needs read access " + "to the repository" not in readme


@pytest.mark.infrastructure
def test_the_working_agreements_describe_the_release_flow_end_to_end(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that the working agreements describe the release flow end to end."""
    # Arrange
    text = tracked_text_files["docs/working-agreements.md"]
    section = text[text.index("## 7. Versions") :]
    missing = [phrase for phrase in WORKING_AGREEMENT_PHRASES if phrase not in section]

    # Act / Assert
    assert missing == []


@pytest.mark.infrastructure
def test_claude_md_names_the_audit_the_registry_check_and_the_publish_job(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that claude md names the audit the registry check and the publish job."""
    # Arrange
    text = tracked_text_files["CLAUDE.md"]

    # Act / Assert
    assert [phrase for phrase in CLAUDE_PHRASES if phrase not in text] == []


# Feature 012: the rules allow a GitHub mirror for the code and the tags only.
OLD_RULE_PARTS = ("Nothing " + "leaves", "are deferred " + "(TODO-0")
CLAUDE_MIRROR_PHRASES = (
    "the only place where changes are made",
    "remote `github`",
    "never forced",
    "after the history audit passed",
    "Distributions go only to the project's own GitLab package registry",
    "section 7",
)
MIRROR_HEADING = "### Mirror push to GitHub"
MIRROR_PHRASES = (
    "git fetch origin --tags",
    "git ls-remote --heads origin",
    "git ls-remote --tags origin",
    "refs/remotes/origin/main:refs/heads/main",
    "git ls-remote github refs/heads/main",
    "audited HEAD",
    "never deletes a ref",
    "`--force`",
    "`--force-with-lease`",
    "`+`",
    "`--delete`",
    "`--mirror`",
    "`--prune`",
    "`--all`",
)
DONE_PHRASE = "done by feature 012"
SKILL_RULE_PHRASES = (
    "`origin` is the only remote",
    "not a skill action",
    "its own approved action",
)
NUMBERED_RULE = re.compile(r"^\d+\. ", re.MULTILINE)


def flat(*, text: str) -> str:
    """Return ``text`` with all white space collapsed, so wrapped lines still match."""
    return " ".join(text.split())


def missing_phrases(*, text: str, phrases: tuple[str, ...]) -> list[str]:
    """Return the phrases that ``text`` does not contain."""
    joined = flat(text=text)
    return [phrase for phrase in phrases if phrase not in joined]


def old_rule_parts(*, text: str) -> list[str]:
    """Return the parts of the old rule ("nothing leaves", "deferred") still present."""
    joined = flat(text=text)
    return [part for part in OLD_RULE_PARTS if part in joined]


def claude_mirror_problems(*, text: str) -> list[str]:
    """Return what keeps ``CLAUDE.md`` from stating the mirror rule."""
    missing = missing_phrases(text=text, phrases=CLAUDE_MIRROR_PHRASES)
    return [f"missing {phrase!r}" for phrase in missing] + [
        f"old rule {part!r}" for part in old_rule_parts(text=text)
    ]


def mirror_section(*, text: str) -> str:
    """Return the mirror subsection, up to the next heading (empty when absent)."""
    start = text.find(MIRROR_HEADING)
    if start == -1:
        return ""
    end = re.search(r"\n#{1,3} ", text[start + len(MIRROR_HEADING) :])
    return (
        text[start:]
        if end is None
        else text[start : start + len(MIRROR_HEADING) + end.start()]
    )


def mirror_problems(*, text: str) -> list[str]:
    """Return what keeps the working agreements from describing the mirror push."""
    section = mirror_section(text=text)
    if not section:
        return [f"no {MIRROR_HEADING!r} section"]
    found = [
        f"missing {p!r}" for p in missing_phrases(text=section, phrases=MIRROR_PHRASES)
    ]
    if DONE_PHRASE not in flat(text=text):
        found.append(f"missing {DONE_PHRASE!r}")
    return found + [f"old rule {part!r}" for part in old_rule_parts(text=text)]


def skill_rule_problems(*, text: str) -> list[str]:
    """Return what keeps the skill rules from limiting the skills to ``origin``."""
    rules = [flat(text=rule) for rule in NUMBERED_RULE.split(text)[1:]]
    origin_rules = [rule for rule in rules if SKILL_RULE_PHRASES[0] in rule]
    found = []
    if not origin_rules:
        found.append("no rule says `origin` is the only remote")
    else:
        found += [
            f"missing {phrase!r}"
            for phrase in SKILL_RULE_PHRASES[1:]
            if phrase not in origin_rules[0]
        ]
    if len(rules) < 4 or "never force-push" not in rules[3]:
        found.append("rule 4 no longer says never force-push")
    return found


@pytest.mark.infrastructure
def test_claude_md_allows_the_github_mirror_for_code_and_tags_only(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that claude md allows the github mirror for code and tags only."""
    # Act / Assert
    assert claude_mirror_problems(text=tracked_text_files["CLAUDE.md"]) == []


@pytest.mark.infrastructure
def test_the_working_agreements_describe_the_mirror_push(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that the working agreements describe the mirror push."""
    # Arrange
    text = tracked_text_files["docs/working-agreements.md"]

    # Act / Assert
    assert mirror_problems(text=text) == []


@pytest.mark.infrastructure
def test_the_skill_rules_keep_the_skills_on_origin(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that the skill rules keep the skills on origin."""
    # Arrange
    text = tracked_text_files[".claude/gitlab-skill-rules.md"]

    # Act / Assert
    assert skill_rule_problems(text=text) == []


GOOD_CLAUDE = (
    "- GitLab is the only place where changes are made. The code also goes to\n"
    "  remote `github`, by a push that is never forced, after the history audit\n"
    "  passed (section 7). Distributions go only to the project's own GitLab\n"
    "  package registry.\n"
)
GOOD_AGREEMENTS = (
    "## 7. Versions\n\nTODO-011 was done by feature 012.\n\n"
    f"{MIRROR_HEADING}\n\n"
    + "\n".join(f"- {phrase}" for phrase in MIRROR_PHRASES)
    + "\n\n## 8. Next\n"
)
GOOD_RULES = (
    "# Rules\n\n1. One.\n2. Two.\n3. Three.\n4. Never commit; never force-push.\n"
    "9. **Only.** `origin` is the only remote. A push elsewhere is not a skill\n"
    "   action: it is its own approved action.\n"
)


@pytest.mark.infrastructure
def test_the_made_up_rule_texts_have_no_problem() -> None:
    """Show that the made up rule texts have no problem."""
    # Act / Assert
    assert claude_mirror_problems(text=GOOD_CLAUDE) == []
    assert mirror_problems(text=GOOD_AGREEMENTS) == []
    assert skill_rule_problems(text=GOOD_RULES) == []


@pytest.mark.infrastructure
@pytest.mark.parametrize("phrase", CLAUDE_MIRROR_PHRASES)
def test_a_missing_claude_md_phrase_is_reported(phrase: str) -> None:
    """Show that a missing claude md phrase is reported."""
    # Arrange
    text = flat(text=GOOD_CLAUDE).replace(phrase, "something else")

    # Act / Assert
    assert claude_mirror_problems(text=text) == [f"missing {phrase!r}"]


@pytest.mark.infrastructure
@pytest.mark.parametrize("part", OLD_RULE_PARTS)
def test_the_old_rule_is_reported_in_both_documents(part: str) -> None:
    """Show that the old rule is reported in both documents."""
    # Act / Assert
    assert f"old rule {part!r}" in claude_mirror_problems(text=GOOD_CLAUDE + part)
    assert f"old rule {part!r}" in mirror_problems(text=GOOD_AGREEMENTS + part)


@pytest.mark.infrastructure
@pytest.mark.parametrize("phrase", MIRROR_PHRASES)
def test_a_missing_mirror_phrase_is_reported(phrase: str) -> None:
    """Show that a missing mirror phrase is reported."""
    # Arrange
    text = GOOD_AGREEMENTS.replace(f"- {phrase}\n", "")

    # Act / Assert
    assert f"missing {phrase!r}" in mirror_problems(text=text)


@pytest.mark.infrastructure
def test_a_phrase_outside_the_mirror_section_does_not_count() -> None:
    """Show that a phrase outside the mirror section does not count."""
    # Arrange
    text = GOOD_AGREEMENTS.replace("- `--all`\n", "") + "- `--all`\n"

    # Act / Assert
    assert mirror_problems(text=text) == ["missing '`--all`'"]


@pytest.mark.infrastructure
def test_a_missing_mirror_section_or_done_note_is_reported() -> None:
    """Show that a missing mirror section or done note is reported."""
    # Arrange
    without_section = GOOD_AGREEMENTS.replace(MIRROR_HEADING, "### Other")
    without_note = GOOD_AGREEMENTS.replace(DONE_PHRASE, "deferred")

    # Act / Assert
    assert mirror_problems(text=without_section) == [f"no {MIRROR_HEADING!r} section"]
    assert mirror_problems(text=without_note) == [f"missing {DONE_PHRASE!r}"]


@pytest.mark.infrastructure
@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("`origin` is the only remote", "`origin` is used", "no rule says"),
        ("not a skill\n   action", "a skill action", "missing 'not a skill action'"),
        ("its own approved action", "allowed", "missing 'its own approved action'"),
        ("never force-push", "push freely", "rule 4 no longer"),
    ],
)
def test_a_changed_skill_rule_is_reported(old: str, new: str, message: str) -> None:
    """Show that a changed skill rule is reported."""
    # Arrange
    text = GOOD_RULES.replace(old, new)

    # Act / Assert
    assert any(item.startswith(message) for item in skill_rule_problems(text=text))


# Feature 012, User Story 5: the registry's files on a GitHub Release.
RELEASE_HEADING = "### GitHub release files"
CLAUDE_RELEASE_PHRASES = (
    "tools/release_files.py",
    "GitHub Release",
    "same sha256",
)
RELEASE_PHRASES = (
    "uv run python -m tools.release_files prepare",
    "uv run python -m tools.release_files verify",
    "--verify-tag",
    "`--clobber`",
    "`gh release delete`",
    "no tag is created",
    "never deletes or replaces",
)
FLOW_PHRASE = "tools.release_files"
SKILL_RELEASE_PHRASE = "GitHub release upload"
README_RELEASE_PHRASES = (
    "**Release files on GitHub**",
    "the same files as the registry",
    "needs no credentials",
)


def subsection(*, text: str, heading: str) -> str:
    """Return a ``###`` subsection up to the next heading (empty when absent)."""
    start = text.find(heading)
    if start == -1:
        return ""
    end = re.search(r"\n#{1,3} ", text[start + len(heading) :])
    stop = len(text) if end is None else start + len(heading) + end.start()
    return text[start:stop]


def release_problems(*, text: str) -> list[str]:
    """Return what keeps the working agreements from describing the release files."""
    section = subsection(text=text, heading=RELEASE_HEADING)
    if not section:
        return [f"no {RELEASE_HEADING!r} section"]
    found = [
        f"missing {p!r}" for p in missing_phrases(text=section, phrases=RELEASE_PHRASES)
    ]
    flow = subsection(text=text, heading="### Release and publishing flow")
    if FLOW_PHRASE not in flow:
        found.append("the release flow has no release-files step")
    return found


@pytest.mark.infrastructure
def test_claude_md_names_the_release_files_and_the_tool(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that claude md names the release files and the tool."""
    # Arrange
    text = tracked_text_files["CLAUDE.md"]

    # Act / Assert
    assert missing_phrases(text=text, phrases=CLAUDE_RELEASE_PHRASES) == []


@pytest.mark.infrastructure
def test_the_working_agreements_describe_the_release_files(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that the working agreements describe the release files."""
    # Arrange
    text = tracked_text_files["docs/working-agreements.md"]

    # Act / Assert
    assert release_problems(text=text) == []


@pytest.mark.infrastructure
def test_the_skill_rules_keep_the_release_upload_out_of_the_skills(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that the skill rules keep the release upload out of the skills."""
    # Arrange
    rules = [
        flat(text=rule)
        for rule in NUMBERED_RULE.split(
            tracked_text_files[".claude/gitlab-skill-rules.md"]
        )[1:]
    ]
    origin_rules = [rule for rule in rules if SKILL_RULE_PHRASES[0] in rule]

    # Act / Assert
    assert origin_rules
    assert SKILL_RELEASE_PHRASE in origin_rules[0]


@pytest.mark.infrastructure
def test_the_readme_gives_the_release_files_route(
    tracked_text_files: dict[str, str], repository_root: Path
) -> None:
    """Show that the readme gives the release files route."""
    # Arrange
    readme = tracked_text_files["README.md"]
    address = project_address(root=repository_root)

    # Act / Assert
    assert missing_phrases(text=readme, phrases=README_RELEASE_PHRASES) == []
    assert f"{address}/releases/download/v" in readme


GOOD_RELEASE_AGREEMENTS = (
    "## 7. Versions\n\n### Release and publishing flow\n\n"
    "1. Run tools.release_files.\n\n"
    f"{RELEASE_HEADING}\n\n"
    + "\n".join(f"- {phrase}" for phrase in RELEASE_PHRASES)
    + "\n\n## 8. Next\n"
)


@pytest.mark.infrastructure
def test_the_made_up_release_section_has_no_problem() -> None:
    """Show that the made up release section has no problem."""
    # Act / Assert
    assert release_problems(text=GOOD_RELEASE_AGREEMENTS) == []


@pytest.mark.infrastructure
@pytest.mark.parametrize("phrase", RELEASE_PHRASES)
def test_a_missing_release_phrase_is_reported(phrase: str) -> None:
    """Show that a missing release phrase is reported."""
    # Arrange
    text = GOOD_RELEASE_AGREEMENTS.replace(f"- {phrase}\n", "")

    # Act / Assert
    assert release_problems(text=text) == [f"missing {phrase!r}"]


@pytest.mark.infrastructure
def test_a_missing_release_section_or_flow_step_is_reported() -> None:
    """Show that a missing release section or flow step is reported."""
    # Arrange
    without_section = GOOD_RELEASE_AGREEMENTS.replace(RELEASE_HEADING, "### Other")
    without_step = GOOD_RELEASE_AGREEMENTS.replace("Run tools.release_files.", "Run.")

    # Act / Assert
    assert release_problems(text=without_section) == [f"no {RELEASE_HEADING!r} section"]
    assert release_problems(text=without_step) == [
        "the release flow has no release-files step"
    ]


@pytest.mark.infrastructure
def test_the_edited_documents_hold_no_token_like_text(
    tracked_text_files: dict[str, str],
) -> None:
    """Show that the edited documents hold no token like text."""
    # Act / Assert
    for name in EDITED_DOCUMENTS:
        assert session_snapshot.scan_text(tracked_text_files[name]) == [], name
