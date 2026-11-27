Feature: Error messages say what went wrong and what to do
  Every error of the site interaction states its cause and the way out, and shows
  neither a token nor a submitted answer.

  Background:
    Given the fake site knows casey and robin
    And casey is a registered user

  # Covers: FR-021
  Scenario Outline: Each error states its cause and its fix
    When the case "<case>" happens
    Then the message states the cause "<cause>" and the fix "<fix>"
    And the message shows no token and no answer

    Examples:
      | case                                       | cause                      | fix                          |
      | an invalid gap is set                      | request_gap                | Give a valid value           |
      | the settings file is damaged and the gap is set | is damaged            | Repair it by hand            |
      | a locked puzzle is submitted to            | has not opened yet         | try again after that         |
      | a too soon reply comes beyond the limit    | does not fit in the wait limit | raise the limit with set_wait_limit |
      | an empty answer is submitted               | not an answer              | nothing was sent to the site |
      | the site answers with an error status      | HTTP status 503            | Try again later              |
      | the package version is unusable            | version                    | cannot be used in the identification |
