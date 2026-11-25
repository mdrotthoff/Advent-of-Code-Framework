Feature: Settings live in config.json and in the account record
  Program-level values are in config.json next to accounts.json; an account's own wait limit
  is in its record. Reading never repairs a file; changes go through checked operations.

  # Covers: US1-6, FR-004
  Scenario: A gap in the configuration file applies
    Given the settings file holds {"request_gap": 5}
    When the settings are read
    Then the request gap is 5 seconds

  # Covers: US1-6, FR-004
  Scenario: An unusable gap is ignored with a warning that does not quote it
    Given the settings file holds {"request_gap": -3}
    When the settings are read
    Then the request gap is 2 seconds
    And a warning names "config.json" and "request_gap" and never "-3"

  # Covers: US1-7, FR-023
  Scenario: An edit is seen only after the settings are reloaded
    Given the settings file holds {"request_gap": 3}
    And the settings are read
    When the owner edits the settings file to {"request_gap": 9}
    Then the request gap is still 3 seconds
    When the owner reloads the settings
    Then the request gap is 9 seconds

  # Covers: US1-8, FR-024
  Scenario: A missing file is created with the defaults, readable by its owner only
    When the settings are read
    Then config.json exists with mode 600
    And config.json holds the gap 2.0, the default wait limit 120.0 and the owner's public address

  # Covers: US1-8, FR-024
  Scenario: An existing file is never repaired or completed
    Given the settings file holds {"request_gap": 5}
    When the settings are read
    Then the settings file is exactly as it was

  # Covers: US1-8, FR-024
  Scenario: A damaged file is left exactly as it is and the defaults apply
    Given the settings file holds {broken
    When the settings are read
    Then the settings file is exactly as it was
    And the request gap is 2 seconds

  # Covers: US1-9, FR-025
  Scenario: A valid change applies at once and keeps every other entry
    Given the settings file holds {"request_gap": 3, "note": "keep me"}
    When the owner sets the request gap to 7
    Then the request gap is 7 seconds
    And config.json still holds the entry note with the value "keep me"
    And config.json has mode 600

  # Covers: US1-9, FR-025
  Scenario: An invalid change is refused and the file is unchanged
    Given the settings file holds {"request_gap": 3}
    When the owner sets the request gap to -1
    Then the change is refused with InvalidSettingError
    And the settings file is exactly as it was

  # Covers: FR-025
  Scenario: A damaged file is not overwritten by a change
    Given the settings file holds {broken
    When the owner sets the request gap to 7
    Then the change is refused with SettingsFileDamagedError
    And the settings file is exactly as it was

  # Covers: US3-7, FR-012, FR-025
  Scenario: An account's own limit is kept in its record with every other field
    Given the fake site knows casey and robin
    And casey is a registered user
    And casey's account is recorded
    When the owner sets the wait limit of casey to 400
    Then casey's record holds the wait limit 400 and keeps its other fields
    And the wait limit of casey is 400 seconds
    When the owner clears the wait limit of casey
    Then casey's record holds no wait limit
    And the wait limit of casey is 120 seconds

  # Covers: US3-6, FR-012
  Scenario: Without an own limit the default of the file applies
    Given the settings file holds {"default_wait_limit": 500}
    And the fake site knows casey and robin
    And casey is a registered user
    And casey's account is recorded
    Then the wait limit of casey is 500 seconds

  # Covers: FR-012
  Scenario: An unusable limit in the users file is ignored with a warning naming the account
    Given the fake site knows casey and robin
    And casey is a registered user
    And casey's account is recorded
    And the users file gives casey the wait limit "soon"
    When the settings are read
    Then the wait limit of casey is 120 seconds
    And a warning names the account "casey" and never "soon"

  # Covers: FR-025
  Scenario: A limit cannot be set for an unknown user or for a user with no recorded account
    Given the fake site knows casey and robin
    And casey is a registered user
    When the owner sets the wait limit of nobody to 400
    Then the change is refused with UnknownUserError
    When the owner sets the wait limit of casey to 400
    Then the change is refused with AccountNotRecordedError
