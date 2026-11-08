Feature: Sign in with an ordinary Firefox window
  The default refresh opens a plain, non-automated Firefox window with a new
  temporary profile. The owner signs in with any provider, including Google; only
  the session cookie of that profile is read, and the profile is deleted afterwards.

  Background:
    Given an empty workspace
    And a registered user "alex" with token "0ld0ld0ld0ld0ld0"
    And an interactive terminal with a display

  # Covers: US3-9, FR-011, FR-014, FR-016, FR-021
  Scenario: A Google account signs in through the plain window
    Given the owner signs in to the plain window with token "n3wn3wn3wn3wn3wn" which belongs to "google.sam.222"
    When the owner refreshes the token for "alex" with the plain window
    Then the token of "alex" is now "n3wn3wn3wn3wn3wn"
    And the owner was told the window is not automated and any provider works
    And the owner was told the window is closing and was not asked to close it
    And Firefox was started without any automation option
    And the temporary profile is gone
    And the token was never printed

  # Covers: US3-10, FR-016
  Scenario: Closing the window before signing in stores nothing
    Given the owner closes the plain window before signing in
    When the owner refreshes the token for "alex" with the plain window
    Then it fails with a message containing "closed before sign-in finished"
    And the message does not contain "Google refuses"
    And the token of "alex" is still "0ld0ld0ld0ld0ld0"
    And the temporary profile is gone

  # Covers: US3-11, FR-016
  Scenario: A window that will not close leaves an owner-only profile and its path
    Given the owner signs in to the plain window with token "n3wn3wn3wn3wn3wn" which belongs to "google.sam.222"
    And the plain window ignores the request to close
    When the owner refreshes the token for "alex" with the plain window
    Then the token of "alex" is now "n3wn3wn3wn3wn3wn"
    And the owner was told where the kept profile is

  # Covers: edge case "browser cannot start", FR-011
  Scenario: Firefox that exits at once is reported as a start failure
    Given Firefox exits as soon as it is started with the message "Cannot open the profile folder"
    When the owner refreshes the token for "alex" with the plain window
    Then it fails with a message containing "exited right after starting"
    And the message does not contain "closed before sign-in finished"
    And the message does not contain "Google"
    And it fails with a message containing "Cannot open the profile folder"
    And the token of "alex" is still "0ld0ld0ld0ld0ld0"
    And the temporary profile is gone
