Feature: A puzzle that has not opened is never requested
  Puzzles open at midnight New York time on their December day. Before that moment
  nothing is asked of the site and the caller learns how long is left.

  Background:
    Given the fake site knows casey and robin
    And casey is a registered user

  # Covers: US4-1, FR-005, FR-006, SC-003
  Scenario: Before the opening moment no request is made and the error names the time left
    Given the clock is at 2025-12-03T03:30:00+00:00
    When casey asks for the input, the page and a submission of 2025 day 3
    Then no request reached the site
    And every error names 2025 day 3 and the time left "1 h 30 min 00 s"

  # Covers: US4-2, FR-006
  Scenario: After the opening moment requests are made as usual
    Given the clock is at 2025-12-03T05:00:01+00:00
    When casey asks for the input of 2025 day 3
    Then a request reached the site
    And casey got the input

  # Covers: US4-3, FR-005
  Scenario: The owner can ask how long is left
    Given the clock is at 2025-12-03T03:30:00+00:00
    When casey asks how long until 2025 day 3 opens
    Then the answer is "1 h 30 min 00 s"
    Given the clock is at 2025-12-04T00:00:00+00:00
    When casey asks how long until 2025 day 3 opens
    Then the answer is zero

  # Covers: US4-4, FR-005
  Scenario: The exact opening moment counts as open
    Given the clock is at 2025-12-03T05:00:00+00:00
    When casey asks how long until 2025 day 3 opens
    Then the answer is zero
    And the puzzle counts as open

  # Covers: US4-5
  Scenario: An invalid year or day is refused before anything else
    When the opening time of year 2014 day 1 is asked
    Then it is refused as an invalid year
