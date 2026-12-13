Feature: A too-soon reply is waited out, within a limit
  When the site asks for a wait, the submission waits that long (through an injectable
  waiting function), says so, and tries again while the total stays within the limit.

  Background:
    Given the fake site knows casey and robin
    And casey is a registered user
    And log records are kept at debug level

  # Covers: US3-1, FR-011, SC-006
  Scenario: A wait inside the limit is waited out once and then accepted
    Given the site replies too soon 90s, right
    When casey submits 12345 for part a of 2016 day 6
    Then the result is correct
    And casey waited 91 seconds once
    And the log says the submission is waiting 91 seconds

  # Covers: US3-2, FR-011, SC-006
  Scenario: A wait beyond the limit raises at once without waiting
    Given the site replies too soon 300s
    When casey submits 12345 for part a of 2016 day 6
    Then the error is SubmissionTooSoonError
    And the error carries the remaining wait 300 seconds and the limit 120 seconds
    And no waiting happened

  # Covers: US3-3, FR-011
  Scenario: Repeated waits stop when the total reaches the limit
    Given the site replies too soon 60s, too soon 60s, too soon 60s
    When casey submits 12345 for part a of 2016 day 6
    Then the error is SubmissionTooSoonError
    And casey waited 61 seconds once

  # Covers: US3-4, FR-010
  Scenario: A too-soon reply does not count as an answer attempt
    Given the site replies too soon 300s
    When casey submits 12345 for part a of 2016 day 6
    Then the error is SubmissionTooSoonError
    And the memory of 2016 day 6 holds 0 records
    Given the site replies right
    When casey submits 12345 for part a of 2016 day 6
    Then the result is correct

  # Covers: US3-5, FR-012
  Scenario: An account's own limit applies to it and not to another account
    Given robin is a registered user
    And casey's wait limit is set to 400 seconds
    And the site replies too soon 300s, right
    When casey submits 12345 for part a of 2016 day 6
    Then the result is correct
    Given the site replies too soon 300s, right
    When robin submits 12345 for part a of 2016 day 6
    Then the error is SubmissionTooSoonError

  # Covers: US3-5, FR-012
  Scenario: A limit that is not a non-negative number is refused when it is set
    Given casey's wait limit is set to 400 seconds
    When the owner tries to set the wait limit of casey to -5
    Then the change is refused
    And casey's limit is still 400 seconds

  # Covers: US3-6, FR-012
  Scenario: Without an own limit the default of the configuration file applies, else 120 seconds
    Given the default wait limit is 500 seconds
    And the site replies too soon 300s, right
    When casey submits 12345 for part a of 2016 day 6
    Then the result is correct
    And casey waited 301 seconds once

  # Covers: US3-6, FR-012
  Scenario: With no limit set anywhere 120 seconds applies
    Given the site replies too soon 300s
    When casey submits 12345 for part a of 2016 day 6
    Then the error carries the remaining wait 300 seconds and the limit 120 seconds

  # Covers: US3-7, FR-012, FR-025
  Scenario: Clearing an account's own limit brings the default back at once
    Given casey's wait limit is set to 400 seconds
    And the site replies too soon 300s
    When casey's wait limit is cleared
    And casey submits 12345 for part a of 2016 day 6
    Then the error carries the remaining wait 300 seconds and the limit 120 seconds

  # Covers: US3-8
  Scenario: Verification never really sleeps
    Given the site replies too soon 90s, right
    When casey submits 12345 for part a of 2016 day 6
    Then casey waited 91 seconds once
    And no real time was spent waiting
