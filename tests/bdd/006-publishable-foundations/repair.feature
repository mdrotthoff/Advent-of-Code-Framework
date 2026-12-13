Feature: The owner can repair the settings file on demand
  repair_settings brings config.json to a good state when the owner asks for it, keeps a
  backup of a damaged file, reports names and never values, and is never run by a read.

  # Covers: US3-1, FR-007
  Scenario: A missing settings file is created with the defaults
    Given there is no settings file
    When the owner repairs the settings
    Then the report says "created" for "config.json"
    And the settings file holds the three defaults

  # Covers: US3-2, FR-007
  Scenario: Only the missing keys are added
    Given the settings file holds {"request_gap": 5, "note": "mine"}
    When the owner repairs the settings
    Then the report says "added" for "default_wait_limit"
    And the report says "added" for "contact_email"
    And the settings file keeps "request_gap" as 5 and "note" as "mine"

  # Covers: US3-3, FR-007, FR-008
  Scenario: An unusable value is replaced and never shown
    Given the settings file holds {"request_gap": -987654, "default_wait_limit": 30, "contact_email": ""}
    When the owner repairs the settings
    Then the report says "replaced" for "request_gap"
    And the report never shows "987654"
    And no backup exists

  # Covers: US3-4, FR-007, FR-009
  Scenario: A damaged file is kept as a backup and replaced
    Given the settings file holds {broken
    When the owner repairs the settings
    Then the report names a backup of the damaged file
    And the backup holds {broken
    And the settings file holds the three defaults

  # Covers: US3-5, FR-008
  Scenario: A dry run writes nothing
    Given the settings file holds {broken
    When the owner asks for a dry run of the repair
    Then the report says it is a dry run and lists what would be done
    And the settings file still holds {broken
    And no backup exists

  # Covers: US3-6, FR-010
  Scenario: Reading the settings never repairs them
    Given the settings file holds {broken
    When the settings are read
    Then the settings file still holds {broken
    And no backup exists

  # Covers: US3-7, FR-009
  Scenario: Two repairs at the same time leave one complete file
    Given the settings file holds {broken
    When two repairs run at the same time
    Then exactly one repair changed something
    And the settings file holds the three defaults
    And exactly one backup exists
