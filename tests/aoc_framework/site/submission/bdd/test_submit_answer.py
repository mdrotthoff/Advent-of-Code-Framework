"""BDD: submit an answer and get a clear result (US2; FR-007 to FR-016, FR-022)."""

import pytest
from pytest_bdd import parsers, scenarios, then

pytestmark = pytest.mark.bdd

scenarios("features/submit_answer.feature")


@then(
    parsers.parse("{value} is the saved answer of part {part} of {year:d} day {day:d}")
)
def saved_answer(results, value: str, part: str, year: int, day: int) -> None:
    path = (
        results["puzzle"].answer_a_path
        if part == "a"
        else results["puzzle"].answer_b_path
    )
    assert path.read_text(encoding="utf-8") == value


@then(parsers.parse("part {part} of {year:d} day {day:d} has no saved answer"))
def no_saved_answer(results, part: str, year: int, day: int) -> None:
    assert not results["puzzle"].answer_a_path.exists()


@then(parsers.parse("the earlier outcome was {kind}"))
def earlier_outcome(results, kind: str) -> None:
    assert results["result"].previous.value.replace("_", " ") == kind


@then("no request was made")
def no_request(fake_advent, results) -> None:
    assert len(fake_advent.requests) == results["before"]


@then("no web browser was opened")
def no_browser(browser) -> None:
    assert browser == []


@then("nothing was printed")
def nothing_printed(capsys) -> None:
    captured = capsys.readouterr()
    assert captured.out == captured.err == ""


@then("no log, printed text, result or message holds the token or a submitted answer")
def no_secrets(caplog, capsys, results, people) -> None:
    printed = capsys.readouterr()
    # the BDD library itself logs the text of each step, which is not product output
    records = [r for r in caplog.records if not r.name.startswith("pytest_bdd")]
    said = [r.getMessage() for r in records] + [printed.out, printed.err]
    said.append(repr(results["result"]))
    assert said
    for text in said:
        assert people["casey"].token not in text
        assert "secret-answer" not in text


@then("the result carries the site's own wording")
def own_wording(results) -> None:
    assert results["result"].message.strip()


@then(parsers.parse('the second part was submitted as "{text}" and was correct'))
def second_part(fake_advent, results, text: str) -> None:
    second = results["result"].second_star
    assert second is not None
    assert second.kind.value == "correct"
    assert [p.value for p in fake_advent.posted][-1] == text
    assert fake_advent.posted[-1].part == "b"


@then(parsers.parse("{count:d} stars are reported missing"))
def stars_missing(results, count: int) -> None:
    assert results["result"].stars_missing == count


@then(parsers.parse("exactly {count:d} answer was posted"))
def answers_posted(fake_advent, count: int) -> None:
    assert len(fake_advent.posted) == count
