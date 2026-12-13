Feature: The package carries its own name and version
  The framework knows its distribution name and version itself, so they are the same
  in a checkout, in a source copy and when installed, and the identification sent to
  the site follows them.

  # Covers: FR-012, FR-014
  Scenario: The package reports its name and version
    Given the package is imported
    Then it reports the name "advent-of-code-framework" and a three-part version

  # Covers: FR-014, FR-015
  Scenario: The same version appears in the identification text
    Given the package is imported
    When the identification is built with an empty contact
    Then the identification is the name and the version of the package
