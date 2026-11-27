Feature: Cached puzzle files are organised by account and year
  Every file of a puzzle has a predictable place that depends only on the account,
  the year and the day, so no folder grows unmanageable.

  Background:
    Given a cache layout for account "1111111"

  # Covers: US1-1, FR-001, FR-002
  Scenario: A puzzle's input is stored in the account's year folder
    When the paths of year 2025 day 1 are worked out
    Then the input path ends with "1111111/2025/2025_01_input.txt"
    And no path is directly inside the account folder

  # Covers: US1-2, FR-001
  Scenario: Answers, the submit record and solved pages sit next to the input
    When the paths of year 2025 day 7 are worked out
    Then the answers, the submit record and the solved pages are in the input's folder

  # Covers: US1-3, FR-001
  Scenario: Two years have separate folders
    When the paths of year 2024 day 3 are worked out
    And the paths of year 2025 day 3 are worked out
    Then the two year folders differ
    And no path of one year is inside the other's folder

  # Covers: FR-001
  Scenario: Shared items are in their own year folders, apart from every account
    When the paths of year 2016 day 6 are worked out
    Then the shared initial page ends with "prose/2016/2016_06_prose.0.html"
    And the shared examples file ends with "examples/2016/2016_06_examples.json"
    And the shared paths are not inside the account folder

  # Covers: US1-7, FR-017
  Scenario Outline: An invalid year or day is refused before anything exists
    When the paths of year <year> day <day> are requested
    Then it is refused with a message naming the "<field>"
    And nothing was created in the data folder

    Examples:
      | year | day | field |
      | 2014 | 1   | year  |
      | 1999 | 25  | year  |
      | 2025 | 0   | day   |
      | 2025 | 26  | day   |
