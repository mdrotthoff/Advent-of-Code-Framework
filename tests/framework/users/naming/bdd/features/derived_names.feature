Feature: A local name is derived from the account it stands for
  The name is the provider, a hyphen and the account name folded to lower-case ASCII
  words, at most 32 characters, with the end of the account id added when needed.

  # Covers: US1-1, FR-002
  Scenario: A GitHub account
    Given an account at "github" named "mdrotthoff" with id "123456"
    When the local name is derived
    Then the local name is "github-mdrotthoff"

  # Covers: US1-2, FR-003
  Scenario: A Google display name becomes words joined by hyphens
    Given an account at "google" named "David Rotthoff" with id "222"
    When the local name is derived
    Then the local name is "google-david-rotthoff"

  # Covers: FR-003
  Scenario: Accents are folded to plain letters
    Given an account at "reddit" named "José Núñez" with id "333"
    When the local name is derived
    Then the local name is "reddit-jose-nunez"

  # Covers: FR-003, edge case: a name of symbols only
  Scenario: A name with nothing usable in it becomes "account" plus the end of the id
    Given an account at "github" named "!!!" with id "123456"
    When the local name is derived
    Then the local name is "github-account-3456"

  # Covers: FR-004
  Scenario: A very long name is cut to 32 characters
    Given an account at "github" named "a" repeated 40 times with id "123456"
    When the local name is derived
    Then the local name is "github-aaaaaaaaaaaaaaaaaaaaaaaaa"
    And the local name has 32 characters

  # Covers: US1-4, FR-005
  Scenario: A name held by a different verified account gets the end of the account id
    Given an account at "github" named "octocat" with id "987654"
    And the names "github-octocat" are held by other accounts
    When the local name is derived
    Then the local name is "github-octocat-7654"

  # Covers: FR-005
  Scenario: The suffix grows when it is held too
    Given an account at "github" named "octocat" with id "987654"
    And the names "github-octocat, github-octocat-7654" are held by other accounts
    When the local name is derived
    Then the local name is "github-octocat-87654"

  # Covers: US1-5, FR-006
  Scenario: An unsupported provider is refused, saying which ones work
    Given an account at "unknown" named "someone" with id "5"
    When the local name is derived
    Then it fails with a message containing "github, google, twitter or reddit"
