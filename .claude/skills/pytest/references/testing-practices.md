# Testing practices

Addition to the pytest skill (not part of the published text). Practice rules
that apply to any project; a project's own testing standard overrides them.

## 1. Test first

Red, green, refactor: write the failing test, watch it fail for the right reason,
write the least code that passes, then clean up with the tests green. A test
that was never red proves nothing. For a bug: reproduce it in a failing test,
then fix.

## 2. Arrange, Act, Assert; one behavior per test

```python
def test_apply_discount_over_threshold_reduces_total() -> None:
    # Arrange
    cart = Cart(items=[Item("book", price=100)])
    # Act
    total = cart.apply_discount(percent=10)
    # Assert
    assert total == 90
```

- Name `test_<unit>_<scenario>_<expected>`; a failure name should say what broke.
- One behavior per test; several asserts are fine when they describe one outcome.
- Avoid logic (loops, conditionals) in tests; use `parametrize` instead.

## 3. Isolation and independence

Tests must pass alone, in any order, and in parallel (xdist, random order).
No shared mutable module state, no reliance on a previous test, no real clock,
network or home directory. Use `tmp_path`, `monkeypatch`, fresh fixtures per
test, and reset anything global you change. Never `sleep` to wait; inject the
clock or poll with a bounded condition.

## 4. Test the error paths

```python
def test_parse_port_rejects_text() -> None:
    with pytest.raises(ValueError, match=r"port must be an integer") as info:
        parse_port("abc")
    assert info.value.__cause__ is None
```

Every documented exception gets a test: type, message (regex-escaped or
exact), attributes, and the chained cause when there is one. Also test
boundaries on both sides (0, 1, max, max+1), empty and `None` inputs.

## 5. Mock at the boundary

Mock what you do not own or cannot run in a test: network, clock, filesystem
outside `tmp_path`, randomness, process environment. Prefer a small fake over a
mock when behavior matters. Use `autospec=True` (or `create_autospec`) so the
mock rejects calls the real object would reject. Do not mock the unit under
test or its private helpers; tests that mirror the implementation pass while
behavior breaks (over-mocking). Cover failure paths, not only the happy path.

## 6. Property-based tests (hypothesis)

```python
from hypothesis import given, strategies as st

@given(st.lists(st.integers()))
def test_sorting_is_idempotent(values: list[int]) -> None:
    assert sorted(sorted(values)) == sorted(values)
```

Use for invariants (round trips, idempotence, ordering, "never raises other
than X"). Keep strategies small, set `max_examples` and a deadline suited to CI,
and keep the failing example (`@example`) as a regular test.

## 7. Time

Freeze or travel time instead of sleeping: `time-machine`
(`@time_machine.travel("2030-01-01", tick=False)`) or `freezegun`. Pass clocks
and sleepers as parameters where you control the code. Use timezone-aware
datetimes in test data.

## 8. Coverage is a floor, not a proof

```bash
pytest --cov=pkg --cov-branch --cov-report=term-missing --cov-fail-under=90
```

- Measure branch coverage; keep reports in an ignored folder.
- A gate shows what ran, not what was asserted; review missing lines and weak
  assertions, not just the percentage.
- Do not exclude code to reach the number; exclude only what cannot run
  (`# pragma: no cover` with a reason).
- Run the gate in CI and before commits.

## 9. Layout, marks and fixtures

- Mirror the source tree: `src/pkg/a/b.py` is tested in `tests/a/test_b.py`.
- Register markers (`unit`, `integration`, `slow`) and run with `--strict-markers`;
  default runs exclude slow ones.
- Put shared fixtures in the nearest `conftest.py`; keep fixtures small and
  explicit; prefer factory fixtures over many near-identical ones.
- Test data is made up; never commit real secrets, personal data, or copied
  third-party content.
- A test that cannot fail (no assertion, or asserting a constant) is a defect.
