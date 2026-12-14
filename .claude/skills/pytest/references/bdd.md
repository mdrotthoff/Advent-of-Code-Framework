# BDD scenarios (Gherkin with pytest-bdd)

Addition to the pytest skill (not part of the published text). A project's own
testing standard overrides these defaults.

## When to use BDD

Use scenarios for **acceptance behavior that people other than the author
should be able to read and confirm**: user-visible rules, workflows, and
contracts with several steps. Use plain pytest tests for units, edge cases,
parsing details and anything a reader gains nothing from in prose. A scenario
costs a feature file, steps and glue; spend it where the readable text is the
point.

Libraries: **pytest-bdd** (Gherkin on top of pytest; fixtures, marks and xdist
work as usual), **pytest-bdd-ng** (a fork with more Gherkin features), **behave**
(its own runner, separate from pytest). The rest of this file uses pytest-bdd.

## Gherkin

```gherkin
@bdd
Feature: Refund an order
  Customers get their money back for returned items.

  Background:
    Given a paid order of 2 items

  Scenario: Refund one returned item
    When the customer returns 1 item
    Then the refund is 50 percent of the order total

  Scenario Outline: Refund depends on the return window
    When the customer returns an item after <days> days
    Then the refund is <result>

    Examples:
      | days | result   |
      | 5    | allowed  |
      | 40   | refused  |
```

- `Feature` states the goal; `Background` holds steps shared by every scenario.
- `Scenario` is one behavior; `Scenario Outline` with `Examples` runs the same
  steps for several data rows (one test per row).
- `Given` sets the starting state, `When` is the single action, `Then` is the
  observable outcome; `And`/`But` continue the previous keyword.
- Data tables and doc strings pass structured or multi-line data to a step.
- Tags (`@slow`, `@bdd`) become pytest marks and select scenarios.

Write **declaratively**: say what the user wants and sees, not clicks, calls or
field names. One behavior per scenario; no scenario depends on another.

## Wiring with pytest-bdd

```python
# tests/bdd/refunds/test_refunds_bdd.py
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

pytestmark = pytest.mark.bdd
scenarios("refunds.feature")        # path relative to this file (or the configured base)


@given(parsers.parse("a paid order of {count:d} items"), target_fixture="order")
def paid_order(count: int) -> Order:
    """Create a paid order with the given number of items."""
    return Order.paid(items=count)


@when(parsers.parse("the customer returns {count:d} item"), target_fixture="result")
def return_items(order: Order, count: int) -> Refund:
    """Return items and capture the refund."""
    return order.return_items(count)


@then(parsers.parse("the refund is {percent:d} percent of the order total"))
def refund_is(order: Order, result: Refund, percent: int) -> None:
    """Check the refund amount."""
    assert result.amount == order.total * percent / 100
```

- `scenarios("x.feature")` generates one test per scenario; use
  `@scenario("x.feature", "Name")` to bind a single one by hand.
- `target_fixture="name"` makes a step's return value a fixture later steps (and
  ordinary fixtures) can request.
- Parse arguments with `parsers.parse` (format strings), `parsers.cfparse`
  (cardinality), or `parsers.re`; use type converters (`{count:d}`).
- Set the features directory once with the `bdd_features_base_dir` ini option
  when feature files live apart from the step modules.
- Register the marker (`bdd`) and run `pytest -m bdd`; use
  `--gherkin-terminal-reporter` for readable scenario output.

## Steps are thin glue

A step calls real code and returns or asserts; it holds no business logic and no
branching. If a step needs a loop or an `if`, the scenario is too imperative or
the helper belongs in the code under test or in a fixture.

- Give every step function a docstring and type annotations.
- Share steps through `conftest.py` (visible to every test below it); keep step
  modules per feature for steps that belong to one feature.
- Share state between steps with fixtures (`target_fixture`) or **one small scene
  object** fixture that the steps fill and read; never module globals.
- Prefer real objects with fakes at the boundaries (clock, network,
  filesystem) over mocks inside steps.
- Keep each scenario independent: any order, parallel runs (xdist) and random
  order must pass; build state in `Given`, never rely on a previous scenario.

## Layout

```text
tests/
  bdd/
    conftest.py              # registers shared fixtures and common steps
    refunds/
      refunds.feature
      test_refunds_bdd.py
```

Keep the feature file beside its step module, name the module `test_<topic>_bdd.py`
so pytest collects it, and keep the folder name stable so scenarios are easy to
trace to the requirement they confirm.

## Tracing scenarios to behavior tables

When behavior is first written as tables (see `behavior-extraction.md`), a row
that states acceptance-level behavior becomes one scenario, and a group of rows
that differ only by data becomes the `Examples` of one `Scenario Outline`.
Rows about internal branches, formatting or error text stay as ordinary unit
tests. Record the scenario name (or `Feature: Scenario`) in the row's `tests`
cell.

## Anti-patterns

- Imperative scripts ("click the button, type 5") instead of intent.
- Logic, loops or assertions on implementation details inside steps.
- Shared mutable state, global fixtures, or scenarios that depend on order.
- Scenarios that test the BDD library or a step instead of the product.
- A step whose meaning changes with context; use distinct wording instead.
- Dozens of near-identical scenarios; use an `Examples` table.
- Feature files nobody reads: if only developers read them, write plain tests.
