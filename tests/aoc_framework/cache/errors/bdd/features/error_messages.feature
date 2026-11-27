Feature: Cache errors say what went wrong and how to fix it
  Messages name the cause and the fix, and never show a token, a session value or
  any page text.

  # Covers: US1-7, FR-017
  Scenario Outline: A rejected date names the field, the rule and the fix
    When a puzzle <field> of <value> is rejected
    Then the message says it is an invalid <field>
    And the message tells the owner to pass an integer in range

    Examples:
      | field | value |
      | year  | 2014  |
      | day   | 26    |
      | day   | True  |

  # Covers: FR-018
  Scenario: A token-looking account id is never shown in full
    When an account id that looks like a token is rejected
    Then the message does not contain the whole value
    And the message says an account id is digits only

  # Covers: FR-017
  Scenario: A folder that cannot be created is named, with the cause and the fix
    When the cache folder "/data/1111111/2025" cannot be created because "Permission denied"
    Then the message names the folder and "Permission denied"
    And the message says nothing was changed and what to check

  # Covers: FR-016, FR-004
  Scenario: An unreadable page names the puzzle and quotes nothing from the page
    When a page of 2025 day 3 cannot be read
    Then the message names "2025" and "day 03"
    And the message quotes no page text

  # Covers: FR-010
  Scenario: A refresh that cannot happen says why and that nothing changed
    When the initial page of 2025 day 3 cannot be refreshed
    Then the message says part one was already solved
    And the message says the shared page was not changed

  # Covers: FR-018
  Scenario Outline: A long value in a date or id is shortened, never shown in full
    When the error "<kind>" is built with the token-like text "c4c4c4c4c4c4c4c4c4c4c4c4c4c4c4c4c4c4"
    Then the message does not contain the whole value

    Examples:
      | kind       |
      | account id |
      | year       |
