"""Unit tests: matching of accepted entries, the report lines and the exit status.

Private terms and tokens are made up or built at run time.
"""

lazy from pathlib import Path

import pytest

from tools import history_audit as audit

TERMS = ("acme-secret-host", "jqexample")
COOKIE = "session=" + "ab" * 10


def finding(
    commit: str, kind: str, path: str | None, *, where: str = "path"
) -> audit.Finding:
    """Return a finding (a small helper that keeps the tests short)."""
    return audit.Finding(commit=commit, kind=kind, path=path, where=where)


def entry(kind: str, path: str, *, maximum: int | None = None) -> audit.Entry:
    """Return an accepted entry with a fixed reason."""
    return audit.Entry(kind=kind, path=path, reason="r", max_occurrences=maximum)


def render(
    result: audit.Result,
    *,
    commits: int = 3,
    allow_stale: bool = False,
    reveal: bool = False,
) -> tuple[list[str], int]:
    """Return the report lines and the exit status for ``result``."""
    return audit.render_report(
        result=result,
        commits=commits,
        head="abc123abc123",
        terms=TERMS,
        allow_stale=allow_stale,
        reveal=reveal,
    )


@pytest.mark.unit
def test_an_exact_entry_accepts_its_path_and_counts_the_occurrences() -> None:
    found = [
        finding("a", audit.PUZZLE, "src/aoc/y2025/day_01.py"),
        finding("b", audit.PUZZLE, "src/aoc/y2025/day_01.py"),
        finding("a", audit.PUZZLE, "src/aoc/y2025/day_02.py"),
    ]
    entries = [entry(audit.PUZZLE, "src/aoc/y2025/day_01.py", maximum=5)]

    result = audit.apply_entries(findings=found, entries=entries)

    assert result.unaccepted == [found[2]]
    assert result.coverage == [(entries[0], 2)]
    assert result.over == []
    assert result.stale == []


@pytest.mark.unit
def test_a_private_term_pattern_accepts_every_path_under_it() -> None:
    found = [
        finding("a", audit.PRIVATE, "docs/a.md"),
        finding("a", audit.PRIVATE, "docs/x/y.md"),
        finding("a", audit.PRIVATE, "README.md"),
    ]

    result = audit.apply_entries(
        findings=found, entries=[entry(audit.PRIVATE, "docs/**")]
    )

    assert result.unaccepted == [found[2]]
    assert result.coverage[0][1] == 2


@pytest.mark.unit
def test_a_kind_must_match_to_accept() -> None:
    found = [finding("a", audit.TOKEN, "docs/a.md")]

    result = audit.apply_entries(
        findings=found, entries=[entry(audit.PRIVATE, "docs/**")]
    )

    assert result.unaccepted == found
    assert result.stale == [entry(audit.PRIVATE, "docs/**")]


@pytest.mark.unit
def test_an_entry_over_its_ceiling_is_over_and_its_findings_are_not_repeated() -> None:
    found = [finding(str(n), audit.TOKEN, "a.txt") for n in range(3)]
    accepted = entry(audit.TOKEN, "a.txt", maximum=2)

    result = audit.apply_entries(findings=found, entries=[accepted])

    assert result.over == [(accepted, 3)]
    assert result.unaccepted == []


@pytest.mark.unit
def test_an_entry_that_matches_nothing_is_stale() -> None:
    accepted = entry(audit.TOKEN, "gone.txt", maximum=1)

    result = audit.apply_entries(findings=[], entries=[accepted])

    assert result.stale == [accepted]
    assert result.coverage == [(accepted, 0)]


@pytest.mark.unit
def test_a_message_finding_is_never_accepted() -> None:
    found = [finding("a", audit.TOKEN, None, where="message")]
    entries = [entry(audit.TOKEN, "a", maximum=1), entry(audit.PRIVATE, "**/*")]

    result = audit.apply_entries(findings=found, entries=entries)

    assert result.unaccepted == found


@pytest.mark.unit
def test_a_private_term_under_the_framework_source_is_never_accepted() -> None:
    found = [
        finding("a", audit.PRIVATE, "src/aoc_framework/site/x.py"),
        finding("a", audit.PRIVATE, "src/other/y.py"),
    ]

    result = audit.apply_entries(
        findings=found, entries=[entry(audit.PRIVATE, "src/**/*.py")]
    )

    assert result.unaccepted == [found[0]]


@pytest.mark.unit
def test_a_clean_result_gives_the_summary_and_exit_zero() -> None:
    lines, status = render(audit.apply_entries(findings=[], entries=[]))

    assert status == 0
    assert lines == [
        "audited HEAD abc123abc123",
        (
            "history_audit: 3 commits, 0 findings (token-like text 0, "
            "secret-bearing path 0, puzzle material 0, private term 0), "
            "0 accepted occurrences, 0 stale entries"
        ),
    ]


@pytest.mark.unit
def test_findings_are_listed_sorted_with_counts_and_exit_one() -> None:
    found = [
        finding("bbb", audit.PRIVATE, "docs/z.md"),
        finding("aaa", audit.SECRET, ".env"),
        finding("ccc", audit.TOKEN, "a.txt"),
        finding("ddd", audit.PUZZLE, "input.txt"),
        finding("eee", audit.PRIVATE, "docs/a.md"),
    ]

    lines, status = render(audit.apply_entries(findings=found, entries=[]))

    assert status == 1
    assert lines[:5] == [
        "ccc token-like text a.txt",
        "aaa secret-bearing path .env",
        "ddd puzzle material input.txt",
        "eee private term docs/a.md",
        "bbb private term docs/z.md",
    ]
    assert (
        "(token-like text 1, secret-bearing path 1, puzzle material 1, private term 2)"
        in lines[-1]
    )
    assert lines[-1].startswith("history_audit: 3 commits, 5 findings")


@pytest.mark.unit
def test_message_findings_have_their_own_lines_and_count() -> None:
    found = [
        finding("abc", audit.TOKEN, None, where="message"),
        finding("beef01", audit.TOKEN, None, where="tag message"),
    ]

    lines, status = render(audit.apply_entries(findings=found, entries=[]))

    assert status == 1
    assert "abc token-like text (message)" in lines
    assert "tag beef01 token-like text (tag message)" in lines
    assert "2 findings" in lines[-1]


@pytest.mark.unit
def test_over_stale_and_coverage_lines_follow_the_contract() -> None:
    found = [finding(str(n), audit.TOKEN, "a.txt") for n in range(3)]
    entries = [
        entry(audit.TOKEN, "a.txt", maximum=2),
        entry(audit.PRIVATE, "docs/**"),
        entry(audit.SECRET, "gone/.env", maximum=1),
    ]
    found.append(finding("z", audit.PRIVATE, "docs/a.md"))

    lines, status = render(audit.apply_entries(findings=found, entries=entries))

    assert status == 1
    assert "over token-like text a.txt: 3 occurrences, limit 2" in lines
    assert "stale secret-bearing path gone/.env" in lines
    assert "accepted private term docs/**: 1 occurrences" in lines
    assert "accepted secret-bearing path gone/.env: 0 of 1 occurrences" in lines
    assert "accepted token-like text a.txt: 3 of 2 occurrences" in lines
    assert lines[-1].endswith("4 accepted occurrences, 1 stale entries")


@pytest.mark.unit
def test_allow_stale_reports_without_failing_and_marks_the_summary() -> None:
    result = audit.apply_entries(
        findings=[], entries=[entry(audit.SECRET, "gone/.env", maximum=1)]
    )

    lines, status = render(result, allow_stale=True)

    assert status == 0
    assert "stale (allowed) secret-bearing path gone/.env" in lines
    assert lines[-1].endswith("(partial: stale entries allowed)")


@pytest.mark.unit
def test_a_path_with_a_private_term_or_a_token_is_redacted_everywhere() -> None:
    found = [
        finding("a", audit.PRIVATE, "docs/jqexample-notes.md"),
        finding("b", audit.TOKEN, "keys/" + COOKIE + ".txt"),
        finding("c", audit.PRIVATE, "docs/plain.md"),
    ]
    entries = [
        entry(audit.SECRET, "x/jqexample/.env", maximum=1),
    ]

    lines, _ = render(audit.apply_entries(findings=found, entries=entries))
    text = "\n".join(lines)

    assert "<redacted path 1>" in text
    assert "<redacted path 2>" in text
    assert "<redacted path 3>" in text
    assert "jqexample" not in text
    assert COOKIE not in text
    assert "docs/plain.md" in text


@pytest.mark.unit
def test_the_same_redacted_path_keeps_its_number() -> None:
    found = [
        finding("a", audit.PRIVATE, "jqexample.md"),
        finding("b", audit.TOKEN, "jqexample.md"),
    ]

    lines, _ = render(audit.apply_entries(findings=found, entries=[]))

    assert sum("<redacted path 1>" in line for line in lines) == 2
    assert not any("<redacted path 2>" in line for line in lines)


@pytest.mark.unit
def test_reveal_shows_the_real_path_and_changes_nothing_else() -> None:
    found = [finding("a", audit.PRIVATE, "docs/jqexample-notes.md")]
    result = audit.apply_entries(findings=found, entries=[])

    hidden, status_hidden = render(result)
    shown, status_shown = render(result, reveal=True)

    assert "a private term docs/jqexample-notes.md" in shown
    assert "a private term <redacted path 1>" in hidden
    assert status_hidden == status_shown
    assert hidden[-1] == shown[-1]


@pytest.mark.unit
def test_unusual_characters_in_a_path_are_escaped() -> None:
    found = [finding("a", audit.SECRET, '.env\n"x"')]

    lines, _ = render(audit.apply_entries(findings=found, entries=[]))

    assert lines[0] == 'a secret-bearing path .env\\n\\"x\\"'


@pytest.mark.unit
def test_the_report_is_repeatable() -> None:
    found = [finding("b", audit.TOKEN, "x"), finding("a", audit.TOKEN, "x")]

    first = render(audit.apply_entries(findings=found, entries=[]))
    second = render(audit.apply_entries(findings=list(reversed(found)), entries=[]))

    assert first == second


@pytest.mark.unit
def test_no_line_holds_a_term_a_token_or_matching_text() -> None:
    found = [
        finding("a", audit.PRIVATE, "docs/a.md"),
        finding("a", audit.TOKEN, "docs/a.md"),
        finding("b", audit.TOKEN, None, where="message"),
    ]

    lines, _ = render(audit.apply_entries(findings=found, entries=[]))
    text = "\n".join(lines)

    for term in TERMS:
        assert term not in text
    assert COOKIE not in text


@pytest.mark.unit
def test_the_arguments_and_their_defaults(tmp_path: Path) -> None:
    arguments = audit.parse_arguments(argv=[])

    assert arguments.allow_stale is False
    assert arguments.staged is False
    assert arguments.reveal_paths is False
    assert arguments.message is None
    assert arguments.data is None
    assert arguments.repo == audit.default_repo()

    parsed = audit.parse_arguments(
        argv=[
            "--repo", str(tmp_path),
            "--data", str(tmp_path / "d.toml"),
            "--allow-stale",
            "--staged",
            "--message", str(tmp_path / "m.txt"),
            "--reveal-paths",
        ]
    )  # fmt: skip

    assert parsed.repo == tmp_path
    assert parsed.allow_stale
    assert parsed.staged
    assert parsed.reveal_paths
    assert parsed.message == tmp_path / "m.txt"


@pytest.mark.unit
@pytest.mark.parametrize(
    "argv",
    [["--nonsense"], ["--repo"], ["--message", "m.txt"], ["--staged", "extra"]],
)
def test_a_bad_argument_gives_exit_status_two(argv: list[str]) -> None:
    assert audit.main(argv=argv) == 2
