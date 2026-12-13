Feature: A user's cached puzzle data is organised by year
  Everything cached for an account lands in that account's folder for the puzzle's year.

  Background:
    Given the fake site knows casey and robin
    And casey is a registered user

  # Covers: US1-1, FR-001, FR-002, FR-013
  Scenario: An input is stored in the account's year folder
    When casey fetches the input of year 2025 day 1
    Then the files of casey are:
      | 2025/2025_01_input.txt |
    And the file "2025/2025_01_input.txt" of casey is readable by its owner only
    And every folder of casey is readable by its owner only

  # Covers: US1-2, FR-001
  Scenario: Answers, the submit record and a solved page sit next to the input
    When casey submits the right answer of part one for 2016 day 6
    And casey looks up the answers of 2016 day 6 after solving both parts
    Then the files of casey are:
      | 2016/2016_06_post.json     |
      | 2016/2016_06_prose.2.html  |
      | 2016/2016_06a_answer.txt   |
      | 2016/2016_06b_answer.txt   |
    And every file of casey is readable by its owner only

  # Covers: US1-3, FR-001
  Scenario: Two years give two separate folders
    When casey fetches the input of year 2024 day 3
    And casey fetches the input of year 2025 day 3
    Then the files of casey are:
      | 2024/2024_03_input.txt |
      | 2025/2025_03_input.txt |

  # Covers: US1-4, FR-012
  Scenario: A token of a different account uses the new account's folders
    Given casey fetched the input of year 2025 day 1
    When casey's token is replaced by robin's with the account change allowed
    And casey fetches the input of year 2025 day 1
    Then the files of robin are:
      | 2025/2025_01_input.txt |
    And the files of casey are unchanged

  # Covers: US1-5, FR-014
  Scenario: Files of the old flat layout are ignored
    Given casey has old flat files in the account folder
    When casey fetches the input of year 2025 day 1
    Then the old flat files of casey are unchanged
    And the input of casey is stored in the year folder

  # Covers: US1-6, FR-013
  Scenario: The first puzzle records the account and uses the new layout
    When casey fetches the input of year 2025 day 2
    Then the account of casey is recorded
    And the files of casey are:
      | 2025/2025_02_input.txt |

  # Covers: US1-7, FR-017
  Scenario Outline: A date out of range fails before anything is created
    When casey asks for the puzzle of year <year> day <day>
    Then it is refused naming the "<field>"
    And nothing was created in the data folder

    Examples:
      | year | day | field |
      | 2014 | 1   | year  |
      | 2025 | 26  | day   |
