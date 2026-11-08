Feature: Assisted login refreshes a user's token
  The owner explicitly starts a refresh and signs in themselves in a real browser
  window. Only the session cookie is read, verified, and stored for that user.

  Background:
    Given an empty workspace
    And a registered user "alex" with token "0ld0ld0ld0ld0ld0"
    And an interactive terminal with a display

  # Covers: US3-3, FR-011, FR-013, FR-014, FR-016
  Scenario: The owner signs in and the new token is stored for that user only
    Given a registered user "sam" with token "5am5am5am5am5am5"
    And the owner signs in with token "n3wn3wn3wn3wn3wn" which belongs to "github.octocat.111"
    When the owner refreshes the token for "alex"
    Then the token of "alex" is now "n3wn3wn3wn3wn3wn"
    And the token of "sam" is "5am5am5am5am5am5"
    And only the session cookie was read
    And the browser was closed
    And the token was never printed

  # Covers: US3-4a, FR-015
  Scenario: The first verified token records the user's account
    Given the owner signs in with token "n3wn3wn3wn3wn3wn" which belongs to "github.octocat.111"
    When the owner refreshes the token for "alex"
    Then the account of "alex" is recorded as "github/octocat"

  # Covers: US3-4, FR-015, SC-004
  Scenario: A token from a different account is refused naming both accounts
    Given "alex" was previously verified as account "github.octocat.111"
    And the owner signs in with token "n3wn3wn3wn3wn3wn" which belongs to "google.sam.222"
    When the owner refreshes the token for "alex"
    Then it fails with a message containing "github/octocat"
    And it fails with a message containing "google/sam"
    And the token of "alex" is "0ld0ld0ld0ld0ld0"
    And the browser was closed

  # Covers: US3-4, FR-015
  Scenario: A different account is accepted when the owner explicitly allows it
    Given "alex" was previously verified as account "github.octocat.111"
    And the owner signs in with token "n3wn3wn3wn3wn3wn" which belongs to "google.sam.222"
    When the owner refreshes the token for "alex" allowing an account change
    Then the token of "alex" is now "n3wn3wn3wn3wn3wn"
    And the account of "alex" is recorded as "google/sam"

  # Covers: FR-015
  Scenario: An account already held by another local user is refused
    Given a registered user "sam" with token "5am5am5am5am5am5"
    And "sam" was previously verified as account "github.octocat.111"
    And the owner signs in with token "n3wn3wn3wn3wn3wn" which belongs to "github.octocat.111"
    When the owner refreshes the token for "alex"
    Then it fails with a message containing "sam"
    And the token of "alex" is "0ld0ld0ld0ld0ld0"

  # Covers: US3-5, FR-016
  Scenario: Nobody signs in within the time allowed
    Given the owner never signs in
    When the owner refreshes the token for "alex"
    Then it fails with a message containing "300 seconds"
    And the token of "alex" is "0ld0ld0ld0ld0ld0"
    And the browser was closed

  # Covers: US3-6, FR-016
  Scenario: The owner closes the browser before signing in
    Given the owner closes the browser before signing in
    When the owner refreshes the token for "alex"
    Then it fails with a message containing "closed"
    And the token of "alex" is "0ld0ld0ld0ld0ld0"
    And the browser was closed

  # Covers: issue #2, FR-011, FR-016
  Scenario: The owner is told that Google refuses automated browsers
    Given the owner closes the browser before signing in
    When the owner refreshes the token for "alex"
    Then it fails with a message containing "Google refuses automated browsers"
    And it fails with a message containing "GitHub, Reddit, or Twitter/X"
    And it fails with a message containing "may not be secure"
    And the token of "alex" is "0ld0ld0ld0ld0ld0"

  # Covers: issue #2, FR-011
  Scenario: The opening guidance names the providers that work
    Given the owner signs in with token "n3wn3wn3wn3wn3wn" which belongs to "github.octocat.111"
    When the owner refreshes the token for "alex"
    Then the owner was told to sign in with GitHub, Reddit, or Twitter/X
    And the owner was told that Google refuses automated browsers

  # Covers: US3-7, FR-011
  Scenario: Advent of Code cannot be reached to verify the token
    Given the owner signs in with token "n3wn3wn3wn3wn3wn" which belongs to "github.octocat.111"
    And Advent of Code cannot be reached
    When the owner refreshes the token for "alex"
    Then it fails with a message containing "reach"
    And the token of "alex" is "0ld0ld0ld0ld0ld0"
    And the browser was closed

  # Covers: US3-8, FR-012
  Scenario: Without an interactive terminal no browser is started
    Given there is no interactive terminal
    When the owner refreshes the token for "alex"
    Then it fails with a message containing "terminal"
    And no browser was started

  # Covers: US3-8, FR-012
  Scenario: Without a display no browser is started
    Given there is no display
    When the owner refreshes the token for "alex"
    Then it fails with a message containing "display"
    And no browser was started

  # Covers: US3-1, US3-8, FR-010, FR-012
  Scenario: An expired token never starts a browser by itself
    When an operation for "alex" is attempted
    Then it fails with a message containing "refresh_token(name='alex')"
    And no browser was started
