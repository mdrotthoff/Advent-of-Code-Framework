---
name: extract-python-behavior
description: Extracts the intended behavior of a Python module or package
  into a tree of behavior files under behavior/, one per source file, as
  reviewable tables. Use before writing tests, and when a source module is
  code complete.
argument-hint: <path/to/module.py | path/to/package/>
---

# Extract Behavior

Extract the intended behavior of `$ARGUMENTS` into `behavior/`: one
Markdown file per source file, in a tree that mirrors the source tree.

## Steps

1. Collect the target modules:
   - If `$ARGUMENTS` is a `.py` file, the target is that module.
   - If it's a directory, the targets are all `.py` files under it,
     recursively, in path order. Skip test files and anything under a
     `__pycache__` directory. Include `__init__.py`, `__main__.py` and
     modules whose names start with an underscore (`_`). A target for
     which no `##` section would be written (no callables and no constant
     that gets a section, for example a file that only re-exports names)
     still gets a behavior file, with a note in place of sections (see
     step 3); list it in the report as "no callables".
   - Process each file once. A file's rows come only from that file's
     own source.
2. Read each target and map it on its own. List the module's public
   callables and the private callables of the same file that they reach,
   directly or through other private callables of that file, with their
   parameters, branches, error paths, and external dependencies. Keep a
   visited set so a cycle is read once.
   - A call into another file is a dependency, not something to map. Read
     the callee only enough to say whether its failure propagates, is
     wrapped, is converted to a result, or is swallowed here. Write one
     dependency row per distinct treatment (propagates, wrapped, converted
     to a result, swallowed) per public callable; callees treated alike
     share a row. The callee's own behavior belongs to its own behavior
     file: name it in the row's `effects` cell, for example
     `see behavior/src/database_accounts/oracle/errors.md`, whether or not
     it exists yet. Give the row a `case` that starts with `dependency_`,
     put the treatment in `effects`, and put what the callable returns or
     raises in `expected`. Its `tests` cell follows the rules below like any
     other row.
   - A call from one public callable to another public callable of the
     same file is also a dependency row: refer to the callee by name and
     say how the caller treats its result or failure. The callee has its
     own section. Use the same `dependency_` row form.
   - **Public** means no leading underscore. If the module defines
     `__all__`, only the names in it are public. A name an `__init__.py`
     re-exports is documented once, in the module that defines it.
   - **Callable** means a module-level function, a class (its constructor
     and `__post_init__`), a method, classmethod, staticmethod, property
     (getter and setter), or dunder defined in the source. Async is the
     same. Skip methods a dataclass generates. Always fold lambdas and
     nested functions into their caller, even when the caller hands them to
     a thread. A public module-level constant whose value defines
     behavior, such as a fixed SQL text, a status word or an exit code,
     gets one section whose table has the columns `case`, `expected`, `tests`
     and `note` and one row, with `case` set to `value`. A message constant that
     the rows of a raising callable already quote gets none.
   - **Entry points** count as public, so they are never unreachable:
     Textual `action_*`, `on_*`, `compose` and `check_action` methods, and
     callbacks handed to workers or threads, except lambdas and nested
     functions, which are always folded into their caller. A named private
     method or private module-level function handed to a thread or runner
     gets its own `##` section, and the rows of the callables that reach
     it name it instead of repeating its rows.
   - Code outside any callable, such as an `if __name__ == "__main__"`
     guard, is folded into the callable it starts. If it starts none, give
     it a `module level` section.
3. For each target module, write one behavior file.
   - Its path is `behavior/` plus the module's repo-relative path with
     `.py` replaced by `.md`, for example
     `behavior/src/database_accounts/oracle/drift.md`. Create folders as
     needed. To overwrite an existing file, read it first, then write
     the new content over it; never delete it first. Carry over the `tests`
     cell of every row whose section title and `case` are unchanged, and
     never delete a test name that is already there. Write nothing else.
   - The file starts with a `` # `<module path>` `` heading, where the path
     is the repo-relative source path with forward slashes, for example
     `` # `src/database_accounts/oracle/drift.py` ``, and then the `##`
     sections. End the file with one newline and leave no trailing spaces,
     so the repository's whitespace hooks change nothing.
   - If no `##` section would be written, the file holds only the heading
     and one line, `No behavior to document: <reason>.` The reason says
     why, for example `the module only re-exports names`, `the module is
     empty`, or `the module defines only enums and generated dataclasses`.
     This keeps one behavior file per source file.
   - Write one `##` section per public callable. Title a method
     `` ## `Class.method(params)` ``, a constructor
     `` ## `Class.__init__(params)` `` and a property
     `` ## `Class.prop (property)` ``. A constant is
     `` ## `NAME (constant)` ``. A method with no parameters keeps the empty
     brackets: `` ## `Class.__post_init__()` ``. A private method that gets
     its own section is `` ## `Class._name(params)` ``. A `###` section
     for a shared helper is titled the same way. A private method that is
     both handed to a thread and shared gets a `##` section, not a `###`.
   - Fold each private callable's decision points, boundaries, and errors
     into the rows of the public callable that reaches them. Give a
     private callable its own section only when it is shared and
     non-trivial. It is shared when two or more public callables or entry
     points reach it, directly or through other private callables of the
     file. A path that passes through another public callable does not
     count; count only private callables reached before the first public
     one. It is non-trivial when it has more than one branch or it raises.
     A branch is an `if`, `elif`, `except`, loop, conditional expression,
     or `and`/`or` that picks between outcomes.
     A trivial callable reached only through a listed shared helper is
     folded into that helper. A trivial callable that two or more public
     callables reach directly is written out in the rows of each of them:
     it is short, so repeating it costs less than a section. Put shared
     helpers under a `## Shared helpers (private)` section with one `###`
     section each.
     Each `###` section follows the template exactly (the sentence, then
     `Source:`, then the table) and says in its `Source:` line that the
     helper is private. The public rows refer to the helper by name
     instead of repeating its rows. A helper is never both folded and
     listed.
   - Cover each decision point, boundary, error, and edge case once: one
     row per branch, one row per rule-priority conflict that changes the
     outcome, both sides of every boundary, and for a table or list of
     values one row per distinct outcome. Do not enumerate pairwise
     combinations or every member of a list.
   - If a section would pass about 30 rows, split out the folded private
     callable that adds the most rows to a `### Split out: <name>`
     subsection under that callable's `##`, with its own table, then the
     next, until the main table is under about 30 rows. Keep the public
     callable's own decisions in the main table.
4. Report the behavior files and sections you wrote, the shared helpers,
   the unreachable private callables, states and branches (each with its
   reason), the files with no callables (each has a note file), the
   classes that got no section
   (enums, generated dataclasses, and any class that defines no callable
   of its own, such as an exception), and every row marked NEEDS REVIEW as
   `callable: case (reason)`, and every row whose `tests` cell is empty as
   `callable: case (no test)`. For a directory run, also list the behavior
   files under the matching `behavior/` subtree whose source file no
   longer exists; never delete them. In a split run (below) this is the
   merged report.

## Splitting the work

Group the targets by folder: the files directly in each folder, not its
sub-folders. If every target is in one folder, do the steps yourself, one
file after another. If the targets are in more than one folder, do not
map or write any file yourself. Start one sub-agent for each folder, in
parallel, with at most 5 running at once (start the next as one finishes).
Brief each sub-agent with:

- the path of this SKILL.md and the list of its folder's files;
- the instruction to follow steps 2 and 3, the Template and the Rules for
  those files only;
- the rule that it may create or change only the behavior files of those
  files, and that it starts no agents of its own;
- the instruction to end with the report items of step 4 for its files
  only.

When all have finished, merge their reports into the one report of step 4.
Do the stale-file check of step 4 yourself, once, for the whole run.

The only files you may create or change are the behavior files under
`behavior/`. Write no tests and edit no code.

## Template

Use this template for every section:

    ## `<callable>(<parameters>)`

    <One sentence on what the callable returns or does.>

    Source: <docstring, comment, or requirement>.

    | case        | <parameter> | expected                         | tests         | note     |
    | ----------- | ----------- | -------------------------------- | ------------- | -------- |
    | <condition> | <value>     | <exact return value>             | <test names>  | boundary |
    | <condition> | <value>     | raises <Error>: "<full message>" |               | error    |

## Rules

- Columns, in this order: `case`, `given`, one per parameter, `expected`,
  `effects`, `tests`, `note`. Leave out `effects` unless the callable has any or
  has a dependency row. When the column is present, a row with no effect
  says `none`.
- `tests` names the tests that cover the row, for example
  `test_derive_plain_name_alex`; a defect row names its strict `xfail` test
  and the issue, for example `test_derive_odd_name_x (xfail #12)`. The skill
  writes no test and invents no name: a new row gets an empty cell (the
  guard `tests/infrastructure/test_behavior_files.py` shows it as a missing
  test), and a re-run keeps what a person wrote there.
- `case` is a snake_case phrase for the condition. The test name is
  `test_<callable>_<condition>_<expected>`.
- `given` records the constructor arguments and the starting state.
  Leave it out unless the code is stateful. For `__post_init__` and
  properties write no `given` column: the fields are the inputs, so put
  one column for each field that decides the outcome where the parameter
  columns go, and none for the rest; a test builds those with valid
  defaults. Never leave a cell blank; write `any` for a value that does
  not matter.
- `expected` holds only what the callable returns or raises. Give the
  exact value when it is a literal. Otherwise give its type and the
  properties a test can assert, for example a generated password's length
  and first character. For a built message, write it with placeholders.
- `effects` lists what else is observable: log entries (level, logger, and
  text without secrets), files written, calls on collaborators with their
  arguments, mutated arguments, messages posted, and audit records. For
  every callee that can raise, say whether the exception propagates, is
  wrapped (give the new type and message), is converted to a result, or is
  swallowed. For threads and workers, name what is observed, such as the
  message posted or the event set, never timing.
- One row per case. Write boundaries as concrete rows on both sides,
  never as ranges.
- Escape `|` inside a cell as `\|`.
- Name control and line-separator characters in a cell (U+2028, U+2029,
  form feed, vertical tab, NUL, and the like) by code point, such as
  `U+2028`. Never write the character itself or a backslash escape for
  it.
- Start each note with happy, boundary, edge, or error.
- `Source:` may list several sources. For anything taken only from the
  implementation give `file:line`. A requirement may be a requirement number
  in `specs/NNN-*/spec.md` or the constitution.
- Write `NEEDS REVIEW: <what was inferred>` only at the end of the `note`
  cell, never in another cell. Docstring and comment text is a source; a
  value found nowhere but the code is inferred.
- Never write a row for a private callable that no public callable or
  entry point reaches. List it in the report as unreachable.
- Do not write a row for a state the code cannot reach, or for a case a
  test cannot set up. Put such a case in the report under unreachable,
  with the reason.
