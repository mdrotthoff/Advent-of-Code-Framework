Feature: The two old files become one combined account file at the first read
  The token file and the account file of feature 001 are read once, put into one
  combined file, and kept untouched as a backup.

  # Covers: US2-9, FR-026
  Scenario: The first read creates the combined file and keeps the old files
    Given the old token file and account file hold the accounts "alex" and "sam"
    And no combined account file exists
    When the stored accounts are first read
    Then the combined file holds "alex" and "sam" with all their details
    And both old files are unchanged and still exist
    And later reads use only the combined file

  # Covers: US2-10, FR-026
  Scenario: A damaged old file creates nothing
    Given the old token file and account file hold the accounts "alex" and "sam"
    And the old token file is damaged
    When the stored accounts are first read
    Then it fails with a message containing "tokens.json"
    And no combined account file exists

  # Covers: US2-10, FR-026
  Scenario: A busy lock makes the read use the old files and try again next time
    Given the old token file and account file hold the accounts "alex" and "sam"
    And another process holds the shared lock
    When the stored accounts are first read
    Then the accounts "alex" and "sam" come from the old files
    And no combined account file exists
    When the other process lets go and the accounts are read again
    Then the combined file holds "alex" and "sam" with all their details
