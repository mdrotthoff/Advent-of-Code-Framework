Feature: Enter a session token by hand when no browser is available
  On a machine with no display or no Firefox the owner pastes the session token into a
  hidden prompt. It is verified before anything is stored, then registered like a sign-in.

  Background:
    Given an empty workspace
    And an interactive terminal with a display

  # Covers: US3-1, FR-013
  Scenario: A live token creates the account under its derived name
    Given Advent of Code knows the token "n3wn3wn3wn3wn3wn" as "github.mdrotthoff.111"
    When the owner enters the token "n3wn3wn3wn3wn3wn"
    Then the account is registered as "github-mdrotthoff"
    And the result shows only the local name and the account "github/mdrotthoff"
    And the token was never shown

  # Covers: US3-2, FR-013
  Scenario: A live token for a registered account is replaced under its own name
    Given the account "alex" holds token "0ld0ld0ld0ld0ld0" recorded as "github.mdrotthoff.111"
    And Advent of Code knows the token "n3wn3wn3wn3wn3wn" as "github.mdrotthoff.111"
    When the owner enters the token "n3wn3wn3wn3wn3wn"
    Then the account is registered as "alex"
    And exactly 1 account is stored

  # Covers: US3-3, FR-013
  Scenario: A dead token stores nothing and is never shown
    When the owner enters the token "n3wn3wn3wn3wn3wn"
    Then it fails with a message containing "nothing was stored"
    And exactly 0 accounts are stored
    And the token was never shown

  # Covers: US3-4, FR-013
  Scenario: A token held by a different local name is refused
    Given the account "sam" holds token "n3wn3wn3wn3wn3wn" recorded as "google.sam.222"
    And Advent of Code knows the token "n3wn3wn3wn3wn3wn" as "github.mdrotthoff.111"
    When the owner enters the token "n3wn3wn3wn3wn3wn"
    Then it fails with a message containing "sam"
    And exactly 1 account is stored

  # Covers: US3-5, FR-015
  Scenario: Without an interactive terminal nothing is asked
    Given there is no interactive terminal
    When the owner enters the token "n3wn3wn3wn3wn3wn"
    Then it fails with a message containing "interactive terminal"
    And it fails with a message containing "enter_token"
    And it fails with a message containing "here-document"
    And the prompt was never used

  # Covers: US3-6, FR-014
  Scenario: An empty entry stores nothing
    When the owner enters the token "   "
    Then it fails with a message containing "No token was entered"
    And exactly 0 accounts are stored

  # Covers: US3-6, FR-014
  Scenario: The token never appears in any output, log or error across a failure
    Given Advent of Code cannot be reached
    When the owner enters the token "n3wn3wn3wn3wn3wn"
    Then it fails with a message containing "nothing was stored"
    And the token was never shown
