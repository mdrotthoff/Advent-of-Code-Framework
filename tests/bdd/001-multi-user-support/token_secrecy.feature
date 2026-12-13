Feature: A token is only ever shown masked
  Anything that could be logged, displayed, or raised shows at most the last four
  characters of a token.

  # Covers: US2-4, FR-007, SC-002
  Scenario: A token in a log line is masked
    Given the token "0123456789abcdef" is registered for redaction
    When a log line containing that token is written by aocd
    Then the captured log shows "...cdef"
    And the captured log does not show "0123456789abcdef"

  # Covers: US2-4, FR-007, SC-002
  Scenario: A token in an error is masked
    Given a registered user "alex" with token "0123456789abcdef"
    And Advent of Code reports that token as expired
    When an operation for "alex" is attempted
    Then it fails with a message containing "...cdef"
    And the message does not contain "0123456789abcdef"

  # Covers: US2-4, FR-007, SC-002
  Scenario: A token in a user's representation is masked
    Given a registered user "alex" with token "0123456789abcdef"
    When the representation of user "alex" is shown
    Then the representation does not contain "0123456789abcdef"
    And the representation contains "alex"
