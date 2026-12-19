# `src/aoc_framework/cache/pages.py`

Turns raw puzzle pages into the safe forms the cache stores: the shared initial page and the answer-free copy of an account's solved page. Both are the same fixed, valid HTML document built from the parsed `<article>` tags; nothing is sliced textually. The error belongs to `behavior/src/aoc_framework/cache/errors.md`.

## `ANSWER_PREFIX` `(constant)`

Source: `src/aoc_framework/cache/pages.py:58`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | a paragraph starting with "Your puzzle answer was" is an answer paragraph | test_a_solved_page_loses_every_answer_paragraph | boundary |

## `TEMPLATE` `(constant)`

Source: `src/aoc_framework/cache/pages.py:59-72`.

| case | expected | tests | note |
| ---- | -------- | ----- | ---- |
| value | the fixed document: doctype, `html lang="en-us"`, UTF-8 meta, a title `Day <day> - Advent of Code <year>`, and the articles inside `main` | test_cleaning_an_initial_page_gives_the_fixed_template | boundary |

## `ParagraphLike`

Source: `src/aoc_framework/cache/pages.py:32-42`.

A structural type of what the cleanup needs from a paragraph (a `bs4.Tag` satisfies it), which keeps `bs4` out of the framework's own imports. Its methods (`decompose`, `get_text`) are the `bs4` ones and have no behavior of their own; `test_a_solved_page_loses_every_answer_paragraph` shows them at work.

## `ArticleLike`

Source: `src/aoc_framework/cache/pages.py:45-55`.

A structural type of what the cleanup needs from an article (a `bs4.Tag` satisfies it). Its method (`find_all`) is the `bs4` one and has no behavior of its own; `test_a_solved_page_loses_every_answer_paragraph` shows it at work.

## `clean_initial_page(html, year, day)`

Builds the shareable copy of a puzzle's initial page (fetched while part one is unsolved); the private `_build_page` and `_drop_answer_paragraphs` are folded in.

Source: docstring of `clean_initial_page`, `src/aoc_framework/cache/pages.py:116-130`; `_build_page` at `src/aoc_framework/cache/pages.py:75-106`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| fixed_template | a raw initial page | a valid HTML document that matches the template with the puzzle text under a rebuilt title | test_cleaning_an_initial_page_gives_the_fixed_template | happy |
| account_data_dropped | a page with a display name, star count and navigation | only the puzzle text stays | test_cleaning_keeps_the_puzzle_text_and_drops_everything_about_the_account | edge |
| idempotent | an already cleaned page | the result is the same | test_cleaning_is_idempotent | edge |
| title_rebuilt | any page of this puzzle | the title is rebuilt from the requested year and day | test_the_title_is_rebuilt_from_the_requested_puzzle | edge |
| one_article | an initial page with only the part-one article (a final day) | a document holding that single article | test_cleaning_an_initial_page_with_one_article_keeps_only_that_article | boundary |
| markup_kept | nested markup and multi-line blocks, or any text inside an article | they survive as valid HTML, unchanged | test_nested_markup_and_multi_line_blocks_survive, test_any_text_inside_an_article_stays_valid_html_and_unchanged | edge |
| dependency_page_from_raw_converted | a page aocd cannot parse (no title, or no article) | raises `PageNotRecognisedError` naming the puzzle and quoting nothing; the `AttributeError` or `ExampleParserError` of `Page.from_raw` is its cause | test_an_unreadable_page_names_the_puzzle_and_quotes_nothing | error |
| three_articles | a page with three articles (`Page.from_raw` refuses it) | raises `PageNotRecognisedError` | test_an_unreadable_page_names_the_puzzle_and_quotes_nothing | error |
| other_puzzle | a page for another year or day | raises `PageNotRecognisedError` | test_the_title_is_rebuilt_from_the_requested_puzzle | error |
| aocd_reads | the result is read by aocd | aocd finds the title, the examples and the eggs | test_aocd_reads_title_examples_and_eggs_from_a_cleaned_initial_page | edge |

## `sanitise_solved_page(html, year, day)`

Builds the answer-free copy of an account's own solved page (both parts' puzzle text, no answers); it shares `_build_page` with `clean_initial_page`.

Source: docstring of `sanitise_solved_page`, `src/aoc_framework/cache/pages.py:133-147`.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| answers_dropped | a solved page with real answers | every "Your puzzle answer was" paragraph is gone | test_a_solved_page_loses_every_answer_paragraph | happy |
| example_kept | the sanitised page | the example parser gets the example, not the real answers | test_the_example_parser_gets_the_example_not_the_real_answers, test_aocd_gets_the_example_not_the_answers_from_a_sanitised_solved_page | happy |
| final_day | the last day (one article) | the single article is kept | test_a_final_day_keeps_its_single_article | boundary |
| cache_untouched | aocd's cached view of the raw page | it is not changed (the copies are edited, not the shared tags) | test_sanitising_leaves_aocds_cached_view_of_the_raw_page_untouched | edge |
| unreadable | an unreadable page | raises `PageNotRecognisedError` | test_an_unreadable_page_names_the_puzzle_and_quotes_nothing | error |
