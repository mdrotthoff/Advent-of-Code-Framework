Feature: Every request is polite: identified and spaced
  Every request to the site, of any kind and for any user, says which program is asking
  and is never sent closer to the previous one than the minimum gap.

  Background:
    Given the fake site knows casey and robin
    And casey is a registered user
    And robin is a registered user

  # Covers: US1-1, FR-001, SC-001
  Scenario: Every kind of request carries the identification and nothing else
    Given the real request policy is installed
    When casey makes a page, an input, an answer, a statistics and an owner request
    Then every request carried the identification
    And no request carried a token or a web address

  # Covers: US1-1, FR-001
  Scenario: An empty contact leaves the project name and version only
    Given a settings file with the contact address empty
    And the real request policy is installed
    When casey makes a page, an input, an answer, a statistics and an owner request
    Then every request carried the identification without a contact

  # Covers: US1-2, FR-003
  Scenario: A request that comes too soon is held back and one that comes late is not
    Given the real request policy is installed
    When casey makes 2 requests in a row
    Then the second request waited 2 seconds
    When 5 seconds pass
    And casey makes 1 request
    Then no further wait was needed

  # Covers: US1-3, FR-003, SC-002
  Scenario: Two users alternating share one gap
    Given the real request policy is installed
    When casey and robin alternate for 10 requests
    Then every request is at least 2 seconds after the last

  # Covers: US1-4, FR-003, SC-002
  Scenario: Threads of one program share the gap too
    Given the request policy uses a clock that never moves
    When 4 threads make 5 requests each together
    Then the reserved slots are exactly 2 seconds apart

  # Covers: US1-5
  Scenario: The first request of a fresh program is not delayed
    Given the real request policy is installed
    When casey makes 1 request
    Then no further wait was needed

  # Covers: US1-10
  Scenario: Verification never really waits
    Given the real request policy is installed
    When casey and robin alternate for 10 requests
    Then no real time was spent waiting
