Feature: There is no default or ambient user
  Nothing in this feature falls back to the upstream default user, the AOC_SESSION
  environment variable, or an aocd token file.

  # Covers: US1-3, FR-018
  Scenario: The gateway does not offer the default user
    When the names the gateway exports are listed
    Then the default user is not among them

  # Covers: US1-3, FR-002
  Scenario: A session in the environment never stands in for a user
    Given a registered user "alex" with token "0123456789abcdef"
    And a session value is set in the environment
    When an operation is attempted without naming a user
    Then it fails with a message containing "A user name is required"
    And it fails with a message containing "alex"
    And the message does not contain "ambient-session-value"

  # Covers: US1-3, FR-002, FR-018
  Scenario: A named user's puzzle never asks for the default user
    Given a registered user "alex" with token "0123456789abcdef"
    And the site knows that token as account "github.octocat.111"
    And the default user is being watched
    When the puzzle of user "alex" is built
    Then the default user was never asked for
