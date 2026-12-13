Feature: Manage users safely
  The owner can add, list, and remove users; every request names its user; removing
  one user never touches another's data.

  # Covers: US1-4, FR-002
  Scenario: An unknown user is rejected with the list of known users
    Given a registered user "alex" with token "aaaa1111aaaa1111"
    And a registered user "sam" with token "bbbb2222bbbb2222"
    When the owner asks for the user "ghost"
    Then it fails with a message containing "ghost"
    And it fails with a message containing "alex"
    And it fails with a message containing "sam"

  # Covers: US1-3, FR-002
  Scenario: Asking without naming a user is an error
    Given a registered user "alex" with token "aaaa1111aaaa1111"
    When the owner asks for no user at all
    Then it fails with a message containing "A user name is required"
    And it fails with a message containing "alex"

  # Covers: US2-1, FR-008
  Scenario: Adding a user never contacts Advent of Code
    Given an empty workspace
    When the owner adds the user "alex" with token "aaaa1111aaaa1111"
    Then the user "alex" is listed
    And Advent of Code was never contacted

  # Covers: US2-1, FR-009
  Scenario: A token already used by another user is refused
    Given a registered user "alex" with token "aaaa1111aaaa1111"
    When the owner adds the user "sam" with token "aaaa1111aaaa1111"
    Then it fails with a message containing "alex"
    And only the user "alex" is listed

  # Covers: US2-1a, FR-020
  Scenario: Listing shows account details or "not yet verified" and never a token
    Given a registered user "alex" with token "aaaa1111aaaa1111"
    And a registered user "sam" with token "bbbb2222bbbb2222"
    And the token of "alex" has been verified as account "github.octocat.111"
    When the owner lists the users
    Then "alex" is shown as provider "github", account name "octocat", account id "111"
    And "sam" is shown as not yet verified
    And the listing shows no token

  # Covers: US2-3, FR-001
  Scenario: Removing one user leaves the other user's token and data unchanged
    Given two verified users with cached data
    When the owner removes the user "alex"
    Then only the user "sam" is listed
    And the token of "sam" is unchanged
    And the cached data of both users is still there

  # Covers: US2-3
  Scenario: Deleting data on request removes only the named user's data
    Given two verified users with cached data
    When the owner removes the user "alex" and asks for the data to be deleted
    Then the cached data of "alex" is gone
    And the cached data of "sam" is still there
