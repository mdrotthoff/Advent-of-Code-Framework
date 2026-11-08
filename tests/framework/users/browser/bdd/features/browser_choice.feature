Feature: The assisted login starts a browser that works with a snap Firefox
  Firefox installed as a snap puts a launcher script on the PATH and a geckodriver
  that a confined terminal (such as VS Code's) may not be allowed to stop. The login
  must use the real browser and a regular driver.

  # Covers: issue #1, FR-011
  Scenario: A launcher script is not used as the browser
    Given a launcher script called firefox is on the PATH
    And the real Firefox binary is inside the snap folder
    When the owner starts the browser
    Then the browser is started with the real Firefox binary

  # Covers: issue #1, FR-011, FR-016
  Scenario: A snap driver is replaced by a regular one
    Given the geckodriver on the PATH belongs to a snap
    When the owner starts the browser
    Then a regular geckodriver is obtained and used
    And the owner is told that a driver is being obtained

  # Covers: issue #1, FR-011
  Scenario: The owner can choose the browser and the driver
    Given the geckodriver on the PATH belongs to a snap
    When the owner starts the browser with their own binary and driver
    Then the browser is started with the chosen binary and driver
    And no driver is obtained automatically

  # Covers: issue #3, FR-011
  Scenario: A long Selenium error is reduced to its cause
    Given the geckodriver on the PATH belongs to a snap
    And obtaining a regular driver fails with a long Selenium Manager message
    When the owner starts the browser
    Then it fails with a message containing "Browser path does not exist"
    And the message does not contain "Unsuccessful command executed"
    And it fails with a message containing "nothing was stored"

  # Covers: issue #1, FR-011
  Scenario: A failure to obtain a driver is reported and nothing is stored
    Given the geckodriver on the PATH belongs to a snap
    And obtaining a regular driver fails
    When the owner starts the browser
    Then it fails with a message containing "nothing was stored"
