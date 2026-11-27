Feature: One account never sees another account's answers or inputs
  Anything that belongs to a single account is read only for that account, even when
  both ask for the very same puzzle and even by aocd's own cross-account lookups.

  Background:
    Given the fake site knows casey and robin
    And casey is a registered user
    And robin is a registered user
    And robin has cached a solved page and an input for 2016 day 6
    And all file reads are being recorded

  # Covers: US2-1, FR-008, SC-002
  Scenario: A solved page of another account is never served
    Given robin's files are also placed where aocd would look for them
    When casey reads the puzzle prose of 2016 day 6
    Then casey's text contains nothing of robin's
    And no file of robin's folder was opened

  # Covers: US2-2, FR-008
  Scenario: Another account's input is not read or given to a parser
    Given robin's files are also placed where aocd would look for them
    When casey asks for the examples of 2016 day 6 with a parser that wants real inputs
    Then the parser was given no real input
    And no file of robin's folder was opened

  # Covers: US2-3, FR-008, SC-002
  Scenario: Each file is read only for the account whose folder holds it
    When casey and robin each read the input and prose of 2016 day 6
    Then every file read for casey is in casey's folder or the shared folders
    And every file read for robin is in robin's folder or the shared folders

  # Covers: US2-4, FR-008
  Scenario: aocd's own cross-account lookups find nothing
    When aocd's unmodified lookups run for casey's puzzle of 2016 day 6
    Then the real inputs found are none
    And the prose lookup found nothing and had to ask the site
