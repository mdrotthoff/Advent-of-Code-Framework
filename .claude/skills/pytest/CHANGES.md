# Changes from the published pytest skill

Base: copy of the published pytest skill (SKILL.md and 11 references), unchanged
except for the items below. Copy this folder as a whole to another project.

1. `SKILL.md` frontmatter: description gains triggers (13) and (14);
   `argument-hint` added.
2. `SKILL.md` body: new section "Arguments and automatic behavior-first step"
   after the title; two lines added at the top of "Reference Files".
3. New `references/behavior-extraction.md`: the procedure of the former
   stand-alone behavior-extraction skill, with project-specific examples and
   pointers made generic; `$ARGUMENTS` became "the target".
4. New `references/testing-practices.md`: test-first, Arrange-Act-Assert,
   isolation, error paths, mocking at boundaries, property tests, time,
   coverage, layout.

5. New `references/bdd.md`: when to use BDD, Gherkin, pytest-bdd wiring, thin
   steps, layout, tracing scenarios to behavior tables, anti-patterns; matching
   trigger (15), a line in the body section, and a Reference Files entry in
   `SKILL.md`.

All other files are identical to the published copy.
