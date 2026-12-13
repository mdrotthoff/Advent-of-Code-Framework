Feature: Private files are written all-or-nothing and owner-only
  Everything the cache writes is readable by its owner only, and a crash or a failed
  write never leaves a partial file behind.

  Background:
    Given an empty data folder

  # Covers: FR-015, feature 001 FR-006
  Scenario: A new file and its folder are owner-only
    When "notes.txt" is written inside "a/b" with "hello"
    Then the file "a/b/notes.txt" holds "hello"
    And the file "a/b/notes.txt" is readable by its owner only
    And the folder "a/b" is readable by its owner only

  # Covers: FR-015
  Scenario: A replaced file is complete
    Given "notes.txt" holds "old content" inside "a"
    When "notes.txt" is written inside "a" with "new content"
    Then the file "a/notes.txt" holds "new content"
    And "a" holds only "notes.txt"

  # Covers: FR-015
  Scenario: A failed write leaves the previous file and no temporary file
    Given "notes.txt" holds "old content" inside "a"
    When writing "notes.txt" inside "a" fails halfway
    Then the file "a/notes.txt" holds "old content"
    And "a" holds only "notes.txt"

  # Covers: FR-015
  Scenario: Writing through a private path is atomic and owner-only
    When "notes.txt" is written inside "a" through a private path with "via path"
    Then the file "a/notes.txt" holds "via path"
    And the file "a/notes.txt" is readable by its owner only

  # Covers: FR-015
  Scenario: Every level of a nested folder is owner-only
    When the folder tree "x/y/z" is made private
    Then the folder "x" is readable by its owner only
    And the folder "x/y" is readable by its owner only
    And the folder "x/y/z" is readable by its owner only
