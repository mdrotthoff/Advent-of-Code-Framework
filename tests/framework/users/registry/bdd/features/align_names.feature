Feature: Local names match their accounts, and existing names can be aligned
  Listing shows which names no longer match their account or need a sign-in; an
  explicit request renames one entry to its derived name and nothing else changes.

  Background:
    Given an empty workspace

  # Covers: US2-1, FR-017
  Scenario: A name that does not match its account is marked when listing
    Given the account "uat-a" holds token "t0k3n0ne0123456789" recorded as "github.mdrotthoff.111"
    When the owner lists the accounts
    Then "uat-a" is shown with the account "github/mdrotthoff" and id "111"
    And "uat-a" is marked as not matching
    And no listed token appears anywhere

  # Covers: US2-2, FR-018
  Scenario: Aligning moves the whole entry and leaves the cached data alone
    Given the account "uat-a" holds token "t0k3n0ne0123456789" recorded as "github.mdrotthoff.111" with the wait limit 90
    And the cached data of account "111" exists
    When the owner aligns "uat-a"
    Then the entry is now named "github-mdrotthoff" with its token, account and wait limit 90
    And no entry named "uat-a" exists
    And the cached data of account "111" is unchanged

  # Covers: US2-3, FR-019
  Scenario: A name that already matches is reported and nothing changes
    Given the account "github-mdrotthoff" holds token "t0k3n0ne0123456789" recorded as "github.mdrotthoff.111"
    When the owner aligns "github-mdrotthoff"
    Then the answer is that nothing changed
    And the stored file is exactly as it was

  # Covers: US2-4, FR-007
  Scenario: A provider-side rename never renames the local name by itself
    Given the account "github-mdrotthoff" holds token "t0k3n0ne0123456789" recorded as "github.mdrotthoff.111"
    And Advent of Code now reports that token as "github.renamed.111"
    When the owner checks the token of "github-mdrotthoff"
    Then "github-mdrotthoff" is still the local name and is recorded as "github/renamed"
    And "github-mdrotthoff" is marked as not matching

  # Covers: US2-5, FR-005
  Scenario: A different account holding the name gives the id suffix
    Given the account "github-octocat" holds token "t0k3ntw00123456789" recorded as "github.octocat.999"
    And the account "uat-a" holds token "t0k3n0ne0123456789" recorded as "github.octocat.111"
    When the owner aligns "uat-a"
    Then the entry is now named "github-octocat-111" with its token, account and wait limit none
    And the account "github-octocat" is still recorded as "github.octocat.999"

  # Covers: US2-6, FR-021
  Scenario: An entry that never had a verified account needs a sign-in and can be removed
    Given a never-verified entry "legacy" holds token "t0k3nthr33123456789"
    When the owner lists the accounts
    Then "legacy" is shown as needing sign-in
    When the owner aligns "legacy"
    Then it fails with a message containing "sign_in()"
    When the owner removes "legacy"
    Then no entry named "legacy" exists

  # Covers: US2-7, FR-019
  Scenario: An unknown name is refused listing the known ones
    Given the account "uat-a" holds token "t0k3n0ne0123456789" recorded as "github.mdrotthoff.111"
    When the owner aligns "ghost"
    Then it fails with a message containing "uat-a"
    And the account "uat-a" is still recorded as "github.mdrotthoff.111"

  # Covers: US2-8, FR-020
  Scenario: A shared lock that is not free in time changes nothing
    Given the account "uat-a" holds token "t0k3n0ne0123456789" recorded as "github.mdrotthoff.111"
    And another process holds the shared lock
    When the owner aligns "uat-a"
    Then it fails with a message containing "Nothing was changed"
    And the account "uat-a" is still recorded as "github.mdrotthoff.111"
