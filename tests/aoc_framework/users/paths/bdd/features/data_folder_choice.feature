Feature: The data folder is chosen by argument, variable or checkout
  An installed package or a source copy has no repository next to it, so its owner
  chooses the private data folder; a checkout keeps using aoc-data. Nothing is ever
  chosen silently, and a folder that is not ours is refused before anything is written.

  # Covers: FR-018
  Scenario: An explicit folder is used
    Given a data folder that does not exist yet
    When the folder is passed to configure_aocd
    Then the data folder is that folder
    And the folder exists and only its owner can enter it

  # Covers: FR-018
  Scenario: The environment variable names the folder
    Given a data folder that does not exist yet
    When the variable AOC_FRAMEWORK_DATA_DIR names it
    Then the data folder is that folder
    And the folder still does not exist

  # Covers: FR-018
  Scenario: A checkout without argument or variable uses aoc-data
    When nothing is chosen in a checkout
    Then the data folder is aoc-data in the project root

  # Covers: FR-018, FR-019
  Scenario: With nothing chosen and no checkout the operation stops and creates nothing
    When nothing is chosen outside a checkout
    Then the operation stops naming configure_aocd and the variable
    And nothing was created

  # Covers: FR-018
  Scenario: A folder that is not ours is refused and left as it was
    Given an existing folder with an unrelated file in it
    When the folder is passed to configure_aocd
    Then it is refused as not a data folder
    And the folder and its file are unchanged

  # Covers: FR-018
  Scenario: A second, different explicit folder is refused
    Given a data folder that does not exist yet
    And that folder was configured
    When a different folder is passed to configure_aocd
    Then it is refused as different from the configured folder
    And the data folder is still the first one
