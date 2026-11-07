Feature: Runtime data lives in one private, ignored folder
  Tokens and cached data are kept in the aoc-data folder, readable only by the owner,
  and never inside tracked project files.

  # Covers: FR-005, FR-017
  Scenario: Configuring creates the data folder owner-only
    Given a data folder that does not exist yet
    When aocd is configured to use it
    Then the folder exists and only its owner can enter it
    And aocd keeps its data and settings there

  # Covers: FR-017
  Scenario: Configuring without creating leaves nothing behind
    Given a data folder that does not exist yet
    When aocd is configured to use it without creating it
    Then the folder still does not exist

  # Covers: FR-017
  Scenario: The default location is the ignored aoc-data folder of the project
    When the default data folder is resolved
    Then it is the aoc-data folder in the project root
    And git is told to ignore the aoc-data folder
