Feature: The installed request policy
  The policy is put on aocd's client once; it identifies and spaces every kind of request
  and follows changes of the settings on the next request.

  Background:
    Given the fake site knows casey and robin
    And casey is a registered user
    And the real request policy is installed

  # Covers: FR-001, FR-002, FR-003
  Scenario: Every kind of request is identified
    When casey makes a page, an input, an answer, a statistics and an owner request
    Then every request carried the identification
    And no request carried a token or a web address

  # Covers: FR-001
  Scenario: A changed contact shows on the next request
    When casey makes 1 request
    And the owner sets the contact address to new@example.org
    And casey makes 1 request
    Then the last request carried the identification with the contact new@example.org

  # Covers: FR-003
  Scenario: A changed gap applies from the request after the next
    When casey makes 1 request
    And the owner sets the request gap to 7
    And casey makes 2 requests in a row
    Then the waits so far were 2 seconds and 7 seconds

  # Covers: FR-023
  Scenario: An edit of the file applies after a reload
    When casey makes 1 request
    And the owner edits the settings file to the contact "reloaded@example.org"
    And casey makes 1 request
    Then the last request carried the identification with the contact drotthoff@gmail.com
    When the owner reloads the settings
    And casey makes 1 request
    Then the last request carried the identification with the contact reloaded@example.org

  # Covers: FR-002
  Scenario: Installing the policy again changes nothing
    When the policy is installed again
    Then the same gate and the same client hooks remain
