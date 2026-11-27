Feature: The identification sent with every request
  The program says who it is by project name, version and a contact address, and nothing
  else: no web address, no user name, no token.

  # Covers: FR-001, SC-001
  Scenario: The identification holds the name, the version and the contact
    Given a package named demo-app at version 1.2.3
    When the identification is built with the contact me@example.org
    Then the identification is "demo-app/1.2.3 (me@example.org)"

  # Covers: FR-001
  Scenario: An empty contact leaves the name and the version only
    Given a package named demo-app at version 1.2.3
    When the identification is built with an empty contact
    Then the identification is "demo-app/1.2.3"

  # Covers: FR-001
  Scenario: A web address is not a usable contact
    Given a package named demo-app at version 1.2.3
    When the identification is built with the contact https://example.org/me
    Then it is refused with InvalidSettingError

  # Covers: FR-001, SC-001
  Scenario: A request carries no user name and no token
    Given the fake site knows casey and robin
    And casey is a registered user
    And the real request policy is installed
    When casey makes 1 request
    Then every request carried the identification
    And no request carried a token or a web address
    And no request carried the user name casey

  # Covers: FR-001
  Scenario: An unusable contact in the settings file is replaced by the default with a warning
    Given the settings file holds the contact "a b@example.org"
    When the settings are read
    Then the contact is the owner's public address
    And a warning names "config.json" and "contact_email" and never "a b@example.org"

  # Covers: FR-001, FR-013
  Scenario: A version with unusable characters cannot give an identification
    Given a package whose version has characters that are not allowed
    When the identification is built with the contact me@example.org
    Then it is refused with ProjectIdentityError
