Feature: Every change to a stored account is one atomic write
  A token and its account are never left half changed, a refusal changes nothing, and a
  busy lock or an interrupted write leaves the file exactly as it was.

  Background:
    Given an empty workspace

  # Covers: FR-016
  Scenario: Registering writes the whole entry in one step
    When the owner registers the account "github.octocat.1001" with token "n3wn3wn3wn3wn3wn"
    Then the file was written once
    And the entry "github-octocat" holds the token and the whole account

  # Covers: FR-016, edge case: an interrupted write
  Scenario: An interrupted write leaves the file exactly as it was
    Given the stored entry "uat-a" holds token "n3wn3wn3wn3wn3wn" recorded as "github.octocat.1001"
    And the next replacement of the file will be interrupted
    When the owner renames "uat-a" to "github-octocat"
    Then the change fails
    And the stored file is exactly as it was
    And no temporary file is left behind

  # Covers: FR-020
  Scenario: A busy shared lock changes nothing and says so
    Given the stored entry "uat-a" holds token "n3wn3wn3wn3wn3wn" recorded as "github.octocat.1001"
    And another process holds the shared lock
    When the owner renames "uat-a" to "github-octocat"
    Then it fails with a message containing "Nothing was changed"
    And the stored file is exactly as it was

  # Covers: FR-018
  Scenario: A rename moves the whole entry with its wait limit
    Given the stored entry "uat-a" holds token "n3wn3wn3wn3wn3wn" recorded as "github.octocat.1001" with the wait limit 90
    When the owner renames "uat-a" to "github-octocat"
    Then the entry "github-octocat" holds the token and the whole account
    And the entry "github-octocat" has the wait limit 90
    And no entry named "uat-a" exists

  # Covers: FR-016
  Scenario: Removing an entry removes its token and its account together
    Given the stored entry "uat-a" holds token "n3wn3wn3wn3wn3wn" recorded as "github.octocat.1001"
    And the stored entry "sam" holds token "0th3r0th3r0th3r" recorded as "google.sam.2002"
    When the owner removes the entry "uat-a"
    Then no entry named "uat-a" exists
    And the entry "sam" is unchanged
