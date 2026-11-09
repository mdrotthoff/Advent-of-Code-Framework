Feature: Example data is shared between accounts
  The first account to extract a puzzle's example data stores it for everyone; the
  shared file holds example inputs and expected answers only.

  Background:
    Given the fake site knows casey and robin
    And casey is a registered user
    And robin is a registered user

  # Covers: US3-1, FR-004, SC-003
  Scenario: A second account reuses the saved initial page
    Given casey has asked for the examples of 2016 day 6
    When robin asks for the examples of 2016 day 6
    Then the site saw one request for the page of 2016 day 6
    And robin and casey received the same examples

  # Covers: US3-2, FR-005
  Scenario: Every account gets the same example data from the shared store
    Given casey has asked for the examples of 2016 day 6
    When robin asks for the examples of 2016 day 6
    Then the example parser was not run for robin
    And the shared examples file of 2016 day 6 exists

  # Covers: US3-3, FR-006, SC-004, SC-005
  Scenario: The shared file holds example data only
    Given robin has asked for the examples of 2016 day 6
    And casey solved both parts of 2016 day 6
    When casey asks for the examples of 2016 day 6
    Then the shared examples file holds only inputs and expected answers
    And nothing of casey's or robin's is in any shared file

  # Covers: US3-4, FR-005, FR-007
  Scenario: Part two is added once an account has solved part one
    Given casey has asked for the examples of 2016 day 6
    And robin solved part one of 2016 day 6 and its solved page is saved
    When robin asks for the examples of 2016 day 6
    Then the shared examples file has part one unchanged and part two added

  # Covers: US3-5, FR-016
  Scenario: A damaged shared example file is rebuilt
    Given the shared examples file of 2016 day 6 is damaged
    When casey asks for the examples of 2016 day 6
    Then the shared examples file of 2016 day 6 is valid again
    And casey received the made-up example

  # Covers: US3-7, FR-007
  Scenario: A stored part is never replaced by a later request
    Given casey has asked for the examples of 2016 day 6
    And a parser that finds different examples is in use
    And robin solved part one of 2016 day 6 and its solved page is saved
    When robin asks for the examples of 2016 day 6
    Then part one in the shared examples file is unchanged
