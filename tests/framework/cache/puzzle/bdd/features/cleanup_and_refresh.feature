Feature: Cleaning up and refreshing the cache
  The owner can remove an account's cached data completely and can refresh a shared
  item on request. Nothing expires or refreshes on its own.

  Background:
    Given the fake site knows casey and robin
    And casey is a registered user
    And robin is a registered user
    And casey and robin have each cached 2016 day 6 and 2025 day 1

  # Covers: US4-1, FR-019
  Scenario: Removing a user with its data removes only that account's year folders
    When casey is removed together with its data
    Then casey's folder is gone
    And robin's files and the shared items are unchanged

  # Covers: US4-2, FR-019
  Scenario: Removing a user without its data leaves the data in place
    When casey is removed without its data
    Then casey's files are unchanged

  # Covers: US4-3, FR-010, FR-021
  Scenario: An explicit refresh of the initial page replaces that one item
    Given the shared initial page of 2016 day 6 is marked "OLD COPY"
    When the initial page of 2016 day 6 is refreshed through casey
    Then the shared initial page of 2016 day 6 is valid without "OLD COPY"
    And the shared examples and the other pages are unchanged

  # Covers: US4-3, FR-010
  Scenario: An explicit refresh of the examples replaces that one item
    Given the shared examples of 2016 day 6 hold an out-of-date part one
    When the examples of 2016 day 6 are refreshed through casey
    Then the shared examples of 2016 day 6 are rebuilt from the page
    And the shared initial pages are unchanged

  # Covers: US4-4, FR-009
  Scenario: Years pass and nothing is refreshed, expired or removed
    When ten years pass and both users use their cached puzzles
    Then no request reached the site
    And no cached file changed
