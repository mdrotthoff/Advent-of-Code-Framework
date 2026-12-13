Feature: Each user's puzzle data and requests stay separate
  Two users asking for the same puzzle never share cached inputs or tokens.

  Background:
    Given an empty workspace
    And a registered user "alex" with token "aaaa1111aaaa1111"
    And a registered user "sam" with token "bbbb2222bbbb2222"
    And Advent of Code knows alex as account "github.octocat.111" with input "alex-input"
    And Advent of Code knows sam as account "google.sam.222" with input "sam-input"

  # Covers: US1-1, FR-001, SC-001
  Scenario: Two users get separate cached inputs for the same puzzle
    When both users request the puzzle of 2025 day 1
    Then alex receives "alex-input" cached in its own folder
    And sam receives "sam-input" cached in its own folder
    And neither cached copy overwrote the other

  # Covers: US1-2, FR-003
  Scenario: A request for one user never carries the other user's token
    When both users request the puzzle of 2025 day 1
    Then the request for alex carried only its own token
    And the request for sam carried only its own token
