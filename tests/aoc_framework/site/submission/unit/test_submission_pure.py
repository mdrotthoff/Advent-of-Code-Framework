"""Unit tests for the pure parts of answer submission (FR-007 to FR-010, FR-014)."""

# Standard libraries
import dataclasses
import logging

# Third-party packages
import pytest
from hypothesis import given
from hypothesis import strategies as st

# Local application
from aoc_framework.site.errors import SubmissionRejectedError
from aoc_framework.site.submission import (
    JUDGED,
    TOO_SOON,
    WAIT_MARGIN,
    Part,
    SubmitKind,
    SubmitResult,
    classify_reply,
    decide_from_memory,
    normalise_part,
    normalise_value,
    parse_wait,
    plan_wait,
    refuse_part_one_repeat,
)

RIGHT = "That's the right answer!  You are one gold star closer to saving Christmas."
HIGH = "That's not the right answer; your answer is too high.  Please wait."
LOW = "That's not the right answer; your answer is too low.  Please wait."
WRONG = (
    "That's not the right answer.  If you're stuck, make sure you're using the input."
)
SOON = (
    "You gave an answer too recently; you have to wait.  You have 1m 30s left to wait."
)
LEVEL = "You don't seem to be solving the right level.  Did you already complete it?"
FINISHED = "You've finished every puzzle in Advent of Code 2024!  Congratulations."
WHEN = "2026-12-01 00:05:00-05:00"


def record(part: str, value: str, message: str) -> dict[str, str]:
    """Build one memory record as aocd writes it."""
    return {"part": part, "value": value, "when": WHEN, "message": message}


def decide(
    value: str, *records: object, part: Part = "a", known: str | None = None
) -> SubmitResult | None:
    """Call ``decide_from_memory`` with a list of records."""
    return decide_from_memory(
        part=part, value=value, results=list(records), known_answer=known
    )


def decided(value: str, *records: object, **options: str | None) -> SubmitResult:
    """Call ``decide`` and require a decision."""
    result = decide(value, *records, **options)  # type: ignore[arg-type]  # options from the case table
    assert result is not None
    return result


@pytest.mark.unit
@pytest.mark.parametrize(
    ("given_part", "expected"),
    [
        ("a", "a"),
        ("A", "a"),
        ("1", "a"),
        (1, "a"),
        ("b", "b"),
        ("B", "b"),
        ("2", "b"),
        (2, "b"),
    ],
)
def test_the_part_forms_that_are_accepted(given_part: object, expected: str) -> None:
    """Show that the accepted part forms are all taken."""
    # Act / Assert
    assert normalise_part(part=given_part) == expected  # type: ignore[arg-type]  # a wrong argument on purpose


@pytest.mark.unit
@pytest.mark.parametrize(
    "bad", [True, False, 0, 3, "c", "", None, "ab", "12", 1.0, "x" * 500]
)
def test_every_other_part_is_refused_without_repeating_a_long_value(
    bad: object,
) -> None:
    """Show that every other part is refused without repeating a long value."""
    # Act / Assert
    with pytest.raises(SubmissionRejectedError) as caught:
        normalise_part(part=bad)  # type: ignore[arg-type]  # a wrong argument on purpose

    assert len(str(caught.value)) < 200


@pytest.mark.unit
@pytest.mark.parametrize(
    ("given_value", "expected"),
    [
        (42, "42"),
        ("42", "42"),
        (b"abc", "abc"),
        (7.0, "7"),
        ("ABCDEF", "ABCDEF"),
        (0, "0"),
    ],
)
def test_values_are_turned_into_the_text_that_is_posted(
    given_value: object, expected: str
) -> None:
    """Show that values are turned into the text that is posted."""
    # Act / Assert
    assert normalise_value(value=given_value) == expected


@pytest.mark.unit
@pytest.mark.parametrize("bad", ["", b"", None, "None", b"None", object(), 1.5, [1]])
def test_non_answers_and_uncoercible_values_are_refused(bad: object) -> None:
    """Show that non answers and uncoercible values are refused."""
    # Act / Assert
    with pytest.raises(SubmissionRejectedError):
        normalise_value(value=bad)


@pytest.mark.unit
def test_coercing_a_value_logs_nothing_so_the_answer_never_reaches_a_log(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Show that coercing a value logs nothing so the answer never reaches a log."""
    # Act
    with caplog.at_level(logging.DEBUG):
        normalise_value(value=1234567.0)
        normalise_value(value=b"secret-answer")

    # Assert
    assert caplog.records == []


@pytest.mark.unit
def test_a_part_two_value_equal_to_the_part_one_answer_is_refused() -> None:
    """Show that a part two value equal to the part one answer is refused."""
    # Act / Assert
    with pytest.raises(SubmissionRejectedError) as caught:
        refuse_part_one_repeat(part="b", value="42", part_one_answer="42")

    assert "42" not in str(caught.value)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("part", "value", "part_one"),
    [("a", "42", "42"), ("b", "43", "42"), ("b", "42", None)],
)
def test_other_combinations_are_not_refused(
    part: Part, value: str, part_one: str | None
) -> None:
    """Show that other combinations are not refused."""
    # Act / Assert
    refuse_part_one_repeat(part=part, value=value, part_one_answer=part_one)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("message", "part", "known", "expected"),
    [
        (RIGHT, "a", False, SubmitKind.CORRECT),
        (RIGHT, "b", True, SubmitKind.CORRECT),
        (FINISHED, "b", True, SubmitKind.CORRECT),
        (HIGH, "a", False, SubmitKind.WRONG_TOO_HIGH),
        (LOW, "b", True, SubmitKind.WRONG_TOO_LOW),
        (WRONG, "a", False, SubmitKind.WRONG),
        (LEVEL, "a", False, SubmitKind.ALREADY_SOLVED),
        (LEVEL, "a", True, SubmitKind.ALREADY_SOLVED),
        (LEVEL, "b", True, SubmitKind.ALREADY_SOLVED),
        (LEVEL, "b", False, SubmitKind.NOT_OPEN),
        (SOON, "a", False, TOO_SOON),
        ("You gave an answer too recently; no time given.", "b", True, TOO_SOON),
        ("", "a", False, SubmitKind.UNRECOGNISED),
        ("Something the site never said", "b", True, SubmitKind.UNRECOGNISED),
    ],
)
def test_each_reply_is_exactly_one_outcome(
    message: str, part: str, known: bool, expected: object
) -> None:
    """Show that each reply is exactly one outcome."""
    # Act / Assert
    assert classify_reply(message=message, part=part, part_one_known=known) == expected  # type: ignore[arg-type]  # a wrong argument on purpose


@pytest.mark.unit
@given(
    text=st.text(
        alphabet=st.characters(blacklist_characters="'", codec="ascii"), max_size=80
    )
)
def test_text_without_a_key_phrase_is_unrecognised(text: str) -> None:
    """Show that text without a key phrase is unrecognised."""
    # Arrange
    keys = ("right answer", "finished every puzzle", "already complete", "too recently")

    # Act / Assert
    if not any(key in text for key in keys):
        assert (
            classify_reply(message=text, part="a", part_one_known=False)
            is SubmitKind.UNRECOGNISED
        )


@pytest.mark.unit
def test_only_the_judged_kinds_are_recorded() -> None:
    """Show that only the judged kinds are recorded."""
    # Act / Assert
    assert {
        SubmitKind.CORRECT,
        SubmitKind.WRONG_TOO_HIGH,
        SubmitKind.WRONG_TOO_LOW,
        SubmitKind.WRONG,
        SubmitKind.ALREADY_SOLVED,
    } == JUDGED


@pytest.mark.unit
@pytest.mark.parametrize(
    ("message", "seconds"),
    [
        ("You have 1m 30s left to wait.", 90),
        ("You have 45s left to wait.", 45),
        ("You have 0s left to wait.", 0),
        ("You have 10m 0s left to wait.", 600),
        ("no wait here", None),
        ("", None),
        ("You have 5s left to wait. You have 6s left to wait.", None),
    ],
)
def test_the_wait_is_read_in_seconds(message: str, seconds: int | None) -> None:
    """Show that the wait is read in seconds."""
    # Act / Assert
    assert parse_wait(message=message) == seconds


@pytest.mark.unit
@given(minutes=st.integers(0, 10_000), seconds=st.integers(0, 59))
def test_any_wait_round_trips(minutes: int, seconds: int) -> None:
    """Show that any wait round trips."""
    # Act
    text = (
        f"You have {minutes}m {seconds}s left to wait."
        if minutes
        else f"You have {seconds}s left to wait."
    )

    # Assert
    assert parse_wait(message=text) == minutes * 60 + seconds


@pytest.mark.unit
def test_an_empty_memory_asks_the_site() -> None:
    """Show that an empty memory asks the site."""
    # Act / Assert
    assert decide("5") is None


@pytest.mark.unit
def test_an_earlier_right_answer_makes_any_other_value_certainly_wrong() -> None:
    """Show that an earlier right answer makes any other value certainly wrong."""
    # Act
    result = decided("7", record("a", "5", RIGHT))

    # Assert
    assert result.kind is SubmitKind.KNOWN_WRONG
    assert result.previous is SubmitKind.CORRECT
    assert result.part == "a"


@pytest.mark.unit
def test_the_identical_earlier_right_value_is_known_right_with_the_earlier_reply() -> (
    None
):
    """Show that the same earlier right value is known right, with the earlier reply."""
    # Act
    result = decided("5", record("a", "5", RIGHT))

    # Assert
    assert (result.kind, result.previous, result.message) == (
        SubmitKind.KNOWN_RIGHT,
        SubmitKind.CORRECT,
        RIGHT,
    )


@pytest.mark.unit
@pytest.mark.parametrize(
    ("value", "asked"),
    [
        ("101", False),
        ("abc", False),
        ("100", False),
        ("99", True),
        ("50", True),
        ("-3", True),
    ],
)
def test_after_too_high_nothing_higher_or_non_numeric_is_sent(
    value: str, asked: bool
) -> None:
    """Show that after too high nothing higher or non numeric is sent."""
    # Act
    result = decide(value, record("a", "100", HIGH))

    # Assert
    assert (result is None) == asked
    if not asked:
        assert result.kind is SubmitKind.KNOWN_WRONG  # type: ignore[union-attr]  # asked rules out None


@pytest.mark.unit
@pytest.mark.parametrize(
    ("value", "sent"),
    [("100", False), ("99", False), ("abc", False), ("101", True), ("5000", True)],
)
def test_after_too_low_nothing_lower_or_non_numeric_is_sent(
    value: str, sent: bool
) -> None:
    """Show that after too low nothing lower or non numeric is sent."""
    # Act
    result = decide(value, record("a", "100", LOW))

    # Assert
    assert (result is None) == sent
    if not sent:
        assert result.kind is SubmitKind.KNOWN_WRONG  # type: ignore[union-attr]  # asked rules out None


@pytest.mark.unit
def test_the_identical_earlier_value_reports_the_kind_of_the_earlier_reply() -> None:
    """Show that the identical earlier value reports the kind of the earlier reply."""
    # Act / Assert
    for message, previous in (
        (HIGH, SubmitKind.WRONG_TOO_HIGH),
        (LOW, SubmitKind.WRONG_TOO_LOW),
        (WRONG, SubmitKind.WRONG),
    ):
        result = decided("100", record("a", "100", message))

        assert result.kind is SubmitKind.KNOWN_WRONG
        assert result.previous is previous
        assert result.message == message


@pytest.mark.unit
def test_too_soon_and_wrong_level_records_are_skipped() -> None:
    """Show that too soon and wrong level records are skipped."""
    # Act
    skipped = [record("a", "5", SOON), record("a", "5", LEVEL)]

    # Assert
    assert decide("5", *skipped) is None


@pytest.mark.unit
def test_other_parts_do_not_count() -> None:
    """Show that other parts do not count."""
    # Act / Assert
    assert decide("7", record("b", "5", RIGHT), part="a") is None


@pytest.mark.unit
def test_a_known_answer_file_decides_before_any_record() -> None:
    """Show that a known answer file decides before any record."""
    # Act
    same = decided("5", record("a", "9", HIGH), known="5")
    other = decided("9", known="5")

    # Assert
    assert (same.kind, same.previous) == (SubmitKind.KNOWN_RIGHT, SubmitKind.CORRECT)
    assert (other.kind, other.previous) == (SubmitKind.KNOWN_WRONG, SubmitKind.CORRECT)
    assert "9" not in other.message
    assert "5" not in same.message


@pytest.mark.unit
@pytest.mark.parametrize(
    "damaged",
    [
        None,
        "text",
        5,
        [],
        {"part": "a"},
        {"part": "a", "value": 5, "message": RIGHT},
        {"part": 1, "value": "5", "message": RIGHT},
    ],
)
def test_damaged_records_are_skipped_not_fatal(damaged: object) -> None:
    """Show that damaged records are skipped not fatal."""
    # Act / Assert
    assert decide("5", damaged) is None
    assert decided("5", damaged, record("a", "5", RIGHT)).kind is SubmitKind.KNOWN_RIGHT  # type: ignore[union-attr]  # asked rules out None


@pytest.mark.unit
def test_a_non_numeric_stored_value_with_a_hint_does_not_raise() -> None:
    """Show that a non numeric stored value with a hint does not raise."""
    # Act / Assert
    assert decide("7", record("a", "done", HIGH)) is None


@pytest.mark.unit
def test_a_result_is_frozen_and_has_the_documented_fields() -> None:
    """Show that a result is frozen and has the documented fields."""
    # Act
    result = SubmitResult(kind=SubmitKind.CORRECT, part="a", message="m")

    # Assert
    assert [f.name for f in dataclasses.fields(result)] == [
        "kind",
        "part",
        "message",
        "previous",
        "second_star",
        "stars_missing",
    ]
    assert (result.previous, result.second_star, result.stars_missing) == (
        None,
        None,
        None,
    )
    with pytest.raises(dataclasses.FrozenInstanceError):
        result.message = "changed"  # type: ignore[misc]  # a frozen field, refused on purpose


@pytest.mark.unit
def test_a_value_equal_to_the_bound_as_a_number_but_written_differently_is_asked() -> (
    None
):
    """Show that a value equal to the bound but written differently is asked."""
    # Act / Assert
    # upstream sends it: it is neither above nor below the bound, nor the same text
    assert decide("0100", record("a", "100", HIGH)) is None
    assert decide("0100", record("a", "100", LOW)) is None


@pytest.mark.unit
@pytest.mark.parametrize(
    ("wait", "waited", "limit", "planned"),
    [
        (30, 0, 120, 31.0),
        (119, 0, 120, 120.0),  # exactly the limit is allowed
        (120, 0, 120, None),
        (58, 61, 120, 59.0),  # 61 + 59 is exactly the limit
        (59, 61, 120, None),
        (0, 0, 120, 1.0),
        (0, 0, 0, None),
        (1, 0, 0, None),
        (5, 0, 400.5, 6.0),
    ],
)
def test_a_wait_is_planned_with_a_margin_and_only_within_the_limit(
    wait: int, waited: float, limit: float, planned: float | None
) -> None:
    """Show that a wait is planned with a margin and only within the limit."""
    # Act / Assert
    assert plan_wait(wait=wait, waited=waited, limit=limit) == planned


@pytest.mark.unit
@given(
    wait=st.integers(0, 1000),
    waited=st.floats(0, 1000),
    limit=st.floats(0, 3000),
)
def test_a_planned_total_never_passes_the_limit(
    wait: int, waited: float, limit: float
) -> None:
    """Show that a planned total never passes the limit."""
    # Act
    planned = plan_wait(wait=wait, waited=waited, limit=limit)

    # Assert
    if planned is None:
        assert waited + wait + WAIT_MARGIN > limit
    else:
        assert planned == wait + WAIT_MARGIN
        assert waited + planned <= limit
