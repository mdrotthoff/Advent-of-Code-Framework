Feature: Sign in creates the account under a name derived from it
  The owner signs in without typing a name; the account is created only after Advent
  of Code has verified the session, as <provider>-<account name>.

  Background:
    Given an empty workspace
    And an interactive terminal with a display

  # Covers: US1-1, FR-009
  Scenario: A new GitHub account is created under its derived name
    Given the owner signs in with token "n3wn3wn3wn3wn3wn" which belongs to "github.mdrotthoff.111"
    When the owner signs in
    Then the account is created as "github-mdrotthoff"
    And the entry "github-mdrotthoff" holds the token "n3wn3wn3wn3wn3wn" and the account "github/mdrotthoff"
    And the result shows no token
    And the browser was closed

  # Covers: US1-2, FR-003
  Scenario: A Google display name becomes a name made of words
    Given the owner signs in with token "n3wn3wn3wn3wn3wn" which belongs to "google.David Rotthoff.222"
    When the owner signs in
    Then the account is created as "google-david-rotthoff"

  # Covers: US1-3, FR-010
  Scenario: Signing in again with a known account replaces its token under its own name
    Given the account "alex" holds token "0ld0ld0ld0ld0ld0" recorded as "github.mdrotthoff.111"
    And the owner signs in with token "n3wn3wn3wn3wn3wn" which belongs to "github.mdrotthoff.111"
    When the owner signs in
    Then the account is registered as "alex"
    And the token of "alex" is "n3wn3wn3wn3wn3wn"
    And exactly 1 account is stored

  # Covers: US1-4, FR-005
  Scenario: Two different accounts with the same derived name get an id suffix
    Given the account "github-octocat" holds token "0ld0ld0ld0ld0ld0" recorded as "github.octocat.999"
    And the owner signs in with token "n3wn3wn3wn3wn3wn" which belongs to "github.octocat.111"
    When the owner signs in
    Then the account is created as "github-octocat-111"
    And the account "github-octocat" is still recorded as "github.octocat.999"

  # Covers: US1-5, FR-006
  Scenario: An unsupported provider stores nothing
    Given the owner signs in with token "n3wn3wn3wn3wn3wn" which belongs to "mastodon.someone.5"
    When the owner signs in
    Then it fails with a message containing "not supported"
    And exactly 0 accounts are stored

  # Covers: US1-6, FR-009
  Scenario: Nobody signs in within the time allowed
    Given the owner never signs in
    When the owner signs in
    Then it fails with a message containing "300 seconds"
    And exactly 0 accounts are stored
    And the browser was closed

  # Covers: US1-6, FR-009
  Scenario: The owner closes the window before signing in
    Given the owner closes the browser before signing in
    When the owner signs in
    Then it fails with a message containing "closed"
    And exactly 0 accounts are stored
    And the browser was closed

  # Covers: US1-7, FR-011
  Scenario: A token held by a different verified account is refused
    Given the account "sam" holds token "n3wn3wn3wn3wn3wn" recorded as "google.sam.222"
    And the owner signs in with token "n3wn3wn3wn3wn3wn" which belongs to "github.mdrotthoff.111"
    When the owner signs in
    Then it fails with a message containing "sam"
    And exactly 1 account is stored

  # Covers: US1-7a, FR-011
  Scenario: A never-verified entry that holds the token is adopted
    Given a never-verified entry "uat-a" holds token "n3wn3wn3wn3wn3wn"
    And the owner signs in with token "n3wn3wn3wn3wn3wn" which belongs to "github.mdrotthoff.111"
    When the owner signs in
    Then the account is registered as "github-mdrotthoff"
    And no entry named "uat-a" exists
    And exactly 1 account is stored

  # Covers: US1-8, FR-015
  Scenario: Without an interactive terminal nothing is opened
    Given there is no interactive terminal
    When the owner signs in
    Then it fails with a message containing "interactive terminal"
    And it fails with a message containing "sign_in"
    And it fails with a message containing "here-document"
    And no browser was started

  # Covers: US1-8, FR-015
  Scenario: Without a display nothing is opened
    Given there is no display
    When the owner signs in
    Then it fails with a message containing "display"
    And it fails with a message containing "sign_in"
    And no browser was started

  # Covers: US1-9, FR-010
  Scenario: An expired token in any other operation never opens a browser
    Given the account "alex" holds token "0ld0ld0ld0ld0ld0" recorded as "github.mdrotthoff.111"
    When the owner checks the token of "alex"
    Then it fails with a message containing "refresh_token(name='alex')"
    And no browser was started
