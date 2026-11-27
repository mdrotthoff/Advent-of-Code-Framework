Feature: The token file is private, atomic, and never overwritten when damaged
  Tokens are kept in one owner-only file that is replaced all-or-nothing, guarded by
  a lock, and left untouched when it cannot be understood.

  # Covers: US2-1, FR-005
  Scenario: The token file is created readable only by its owner
    Given an empty workspace
    When the owner adds the user "alex" with token "0123456789abcdef"
    Then the token file can be read and written only by its owner
    And the data folder can be entered only by its owner

  # Covers: US2-2, FR-006
  Scenario: An interrupted update never leaves a partly written file
    Given a registered user "alex" with token "0123456789abcdef"
    And the next replacement of the token file will be interrupted
    When the owner tries to add the user "sam" with token "fedcba9876543210"
    Then the update fails
    And the token file is exactly as it was
    And no temporary file is left behind

  # Covers: FR-006
  Scenario: A damaged token file is refused and left untouched
    Given a token file that holds "{not json"
    When the owner tries to add the user "alex" with token "0123456789abcdef"
    Then it fails with a message containing "damaged"
    And the token file is exactly as it was

  # Covers: FR-006
  Scenario: A held lock makes a write fail after the timeout and change nothing
    Given a registered user "alex" with token "0123456789abcdef"
    And another process holds the token file lock
    When the owner tries to add the user "sam" with token "fedcba9876543210" and a short wait
    Then it fails with a message containing "lock"
    And the token file is exactly as it was

  # Covers: US2-5, FR-004
  Scenario Outline: Invalid user names are rejected and never converted
    Given an empty workspace
    When the owner tries to add the user "<name>" with token "0123456789abcdef"
    Then it fails with a message containing "<name>"
    And no token file exists

    Examples:
      | name  |
      | Alex  |
      | 9lives |
      | a b   |
