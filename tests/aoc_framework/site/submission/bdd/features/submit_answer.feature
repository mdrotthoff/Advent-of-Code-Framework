Feature: Submit an answer and get a clear result
  Submitting returns a typed result instead of printing and opening a browser, and the
  local memory keeps answers from being sent twice.

  Background:
    Given the fake site knows casey and robin
    And casey is a registered user
    And log records are kept at debug level
    And the web browser and the printed output are watched

  # Covers: US2-1, FR-007, FR-010
  Scenario: The right answer is saved and recorded
    Given the site replies right
    When casey submits 12345 for part a of 2016 day 6
    Then the result is correct
    And 12345 is the saved answer of part a of 2016 day 6
    And the memory of 2016 day 6 holds 1 record

  # Covers: US2-2, FR-008
  Scenario Outline: A wrong answer comes back with the site's hint and is recorded
    Given the site replies <reply>
    When casey submits 100 for part a of 2016 day 6
    Then the result is <kind>
    And the memory of 2016 day 6 holds 1 record

    Examples:
      | reply    | kind           |
      | too high | wrong too high |
      | too low  | wrong too low  |

  # Covers: US2-3, FR-008
  Scenario: A wrong answer without a hint
    Given the site replies wrong
    When casey submits 100 for part a of 2016 day 6
    Then the result is wrong

  # Covers: US2-4, FR-008
  Scenario: A part that is already complete
    Given the site replies already complete
    When casey submits 100 for part a of 2016 day 6
    Then the result is already solved

  # Covers: US2-5, FR-009
  Scenario: An answer sent before is not sent again
    Given the site replies too high
    And casey submitted 100 for part a of 2016 day 6
    When casey submits 100 for part a of 2016 day 6
    Then the result is known wrong
    And the earlier outcome was wrong too high
    And no request was made

  # Covers: US2-6, FR-009
  Scenario: A value that earlier replies make certainly wrong is not sent
    Given the site replies too high
    And casey submitted 100 for part a of 2016 day 6
    When casey submits 500 for part a of 2016 day 6
    Then the result is known wrong
    And no request was made

  # Covers: US2-7, FR-007
  Scenario: A correct answer opens no web browser and prints nothing
    Given the site replies right
    When casey submits 12345 for part a of 2016 day 6
    Then no web browser was opened
    And nothing was printed

  # Covers: US2-8, FR-013, SC-007
  Scenario: No token and not the answer appears anywhere
    Given the site replies too high, wrong, right
    When casey submits secret-answer-1 for part a of 2016 day 6
    And casey submits secret-answer-2 for part a of 2016 day 6
    And casey submits secret-answer-3 for part a of 2016 day 6
    Then no log, printed text, result or message holds the token or a submitted answer

  # Covers: US2-9, FR-008, FR-014
  Scenario: A reply that is not recognised is reported with the site's wording and not recorded
    Given the site replies unrecognised
    When casey submits 100 for part a of 2016 day 6
    Then the result is unrecognised
    And the result carries the site's own wording
    And the memory of 2016 day 6 holds 0 records
    And part a of 2016 day 6 has no saved answer

  # Covers: US2-10, FR-022
  Scenario: On the last day the second star is taken when only one is missing
    Given casey holds 49 stars in 2024
    And the site replies right, right
    When casey submits 12345 for part a of 2024 day 25
    Then the result is correct
    And the second part was submitted as "done" and was correct

  # Covers: US2-10, FR-022
  Scenario: On the last day nothing more is sent when more stars are missing
    Given casey holds 40 stars in 2024
    And the site replies right
    When casey submits 12345 for part a of 2024 day 25
    Then the result is correct
    And 9 stars are reported missing
    And exactly 1 answer was posted

  # Covers: FR-015
  Scenario: A dead token behaves as in the user feature
    Given the site replies log-in page
    When casey submits 100 for part a of 2016 day 6
    Then the error is DeadTokenError
    And the memory of 2016 day 6 holds 0 records

  # Covers: Edge case (request failure)
  Scenario: A failed request is reported and nothing is recorded
    Given the site replies error 503
    When casey submits 100 for part a of 2016 day 6
    Then the error is SubmissionRequestError
    And the memory of 2016 day 6 holds 0 records

  # Covers: FR-016
  Scenario: A value that is not an answer is refused before any request
    When casey submits nothing for part a of 2016 day 6
    Then the error is SubmissionRejectedError
    And no request was made

  # Covers: FR-016
  Scenario: A part-two answer equal to the part-one answer is refused before any request
    Given casey already solved part a of 2016 day 6 with 77
    When casey submits 77 for part b of 2016 day 6
    Then the error is SubmissionRejectedError
    And no request was made
