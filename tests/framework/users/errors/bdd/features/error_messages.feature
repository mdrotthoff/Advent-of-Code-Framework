Feature: Errors name the fix and never leak a token
  When a user's token is missing or has expired, the owner is told which user is
  affected and which step repairs it, and sees at most the last four characters.

  # Covers: US3-2, FR-010
  Scenario: A missing token is reported with the refresh step
    Given a registered user "alex" without a token
    When an operation for "alex" is attempted
    Then it fails with a message containing "alex"
    And it fails with a message containing "has no token"
    And it fails with a message containing "refresh_token(name='alex')"

  # Covers: US3-1, FR-007, FR-010
  Scenario: An expired token is reported masked with the refresh step
    Given a registered user "alex" with token "0123456789abcdef"
    And Advent of Code reports that token as expired
    When an operation for "alex" is attempted
    Then it fails with a message containing "...cdef"
    And it fails with a message containing "refresh_token(name='alex')"
    And the message does not contain "0123456789abcdef"
