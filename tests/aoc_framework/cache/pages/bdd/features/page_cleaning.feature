Feature: Shared pages hold the puzzle text only and stay valid HTML
  A page stored for everyone has no header, footer, display name or answer, and every
  cached page is a valid document.

  Background:
    Given the fake site knows casey
    And casey is a registered user

  # Covers: US3-6, FR-004
  Scenario: The shared initial page has the puzzle text and nothing of the account
    When casey fetches the initial page of 2016 day 6
    Then the shared initial page of 2016 day 6 has the puzzle text
    And it has no header, footer, display name, star count or form

  # Covers: US3-8, FR-021, SC-008
  Scenario: The shared initial page is a valid document
    When casey fetches the initial page of 2016 day 6
    Then the shared initial page of 2016 day 6 passes a strict HTML check

  # Covers: US3-3, FR-004
  Scenario: A solved page loses the account's answers before examples are read
    Given casey solved both parts of 2016 day 6
    When casey's page of 2016 day 6 is read for examples
    Then the text read has no answer paragraph and none of casey's answers
    And it is a valid document

  # Covers: FR-021, SC-008
  Scenario: A page saved as received stays byte-identical
    Given casey solved both parts of 2016 day 6
    Then the saved solved page equals the page the site served

  # Covers: FR-004
  Scenario: A page that cannot be read is not shared
    When casey fetches an initial page that has no title
    Then nothing is shared for 2016 day 6
    And the private staging copy is kept
