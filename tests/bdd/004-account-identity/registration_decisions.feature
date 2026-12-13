Feature: How a verified account is registered
  The decision looks at the stored entries, the verified account and its token, and
  says what to do, or why it is refused, before anything is written.

  Background:
    Given an empty workspace

  # Covers: US1-1, FR-009
  Scenario: A new account is created under its derived name
    When the account "github.octocat.1001" is registered with token "n3wn3wn3wn3wn3wn"
    Then the plan is to create "github-octocat"

  # Covers: US1-3, FR-010
  Scenario: A known account has its token replaced under its own name
    Given the entry "legacy" holds token "0ld0ld0ld0ld0ld0" recorded as "github.octocat.1001"
    When the account "github.octocat.1001" is registered with token "n3wn3wn3wn3wn3wn"
    Then the plan is to replace the token of "legacy"

  # Covers: US1-7, FR-011
  Scenario: A token held by a different verified entry is refused
    Given the entry "sam" holds token "n3wn3wn3wn3wn3wn" recorded as "google.sam.2002"
    When the account "github.octocat.1001" is registered with token "n3wn3wn3wn3wn3wn"
    Then the plan is refused with "DuplicateTokenError"

  # Covers: US1-7a, FR-011
  Scenario: A never-verified entry that holds the token is adopted and renamed
    Given the never-verified entry "uat-a" holds token "n3wn3wn3wn3wn3wn"
    When the account "github.octocat.1001" is registered with token "n3wn3wn3wn3wn3wn"
    Then the plan is to adopt "uat-a" as "github-octocat"

  # Covers: US1-7a, FR-011
  Scenario: A never-verified entry that is already named right only records the account
    Given the never-verified entry "github-octocat" holds token "n3wn3wn3wn3wn3wn"
    When the account "github.octocat.1001" is registered with token "n3wn3wn3wn3wn3wn"
    Then the plan is to record the account on "github-octocat"

  # Covers: FR-005a
  Scenario: A name used by another never-verified entry is refused without a suffix
    Given the never-verified entry "github-octocat" holds token "0th3r0th3r0th3r"
    When the account "github.octocat.1001" is registered with token "n3wn3wn3wn3wn3wn"
    Then the plan is refused with "NameInUseError"

  # Covers: FR-011 (an empty token is never held)
  Scenario: An empty token is held by nobody
    Given the never-verified entry "one" holds no token
    And the never-verified entry "two" holds no token
    When the account "github.octocat.1001" is registered with token "n3wn3wn3wn3wn3wn"
    Then the plan is to create "github-octocat"
