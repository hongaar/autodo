# platform/spec-tooling Specification

## Purpose

Makes "the code conforms to the spec" mechanically checkable: every scenario is traced to passing tests, test tags are traced back to scenarios, spec drift is detected, and all gates run behind one command.

## Requirements

### Requirement: SPT-001 Index specification IDs
The trace tool SHALL index every requirement and scenario in the living specs (`openspec/specs/**/spec.md`) and in the delta specs of active changes, by their stable IDs. A requirement ID has the form `<PREFIX>-<NNN>`, and a scenario ID has the form `<PREFIX>-<NNN>.<letter>`.

#### Scenario: SPT-001.a Scenario with a valid ID is indexed
- **GIVEN** a living spec containing `### Requirement: ABC-001 Example` and `#### Scenario: ABC-001.a Example case`
- **WHEN** the trace tool runs
- **THEN** the index SHALL contain scenario `ABC-001.a` with its spec path and a hash of its normalised text

#### Scenario: SPT-001.b Header without an ID is rejected
- **WHEN** a requirement or scenario header in a living spec does not start with an ID in the required form
- **THEN** the tool SHALL report a parse error naming the file and line, and exit with code 2

#### Scenario: SPT-001.c Duplicate scenario ID is rejected
- **WHEN** the same scenario ID appears more than once across the living specs
- **THEN** the tool SHALL report every location of the duplicate and exit with code 2

#### Scenario: SPT-001.d Scenario ID must belong to its requirement
- **WHEN** a scenario whose ID is `ABC-002.a` appears under requirement `ABC-001`
- **THEN** the tool SHALL report a parse error and exit with code 2

### Requirement: SPT-002 Collect test tags
The trace tool SHALL collect the spec tags of every test under `tests/`, of every frontend component test
(`frontend/src/**/*.test.ts`, `*.test.tsx`) and of every Android unit test (`android/*/src/test/**/*.kt`), each
written as literal IDs: `@pytest.mark.spec(...)`, `spec([...], "<name>", ...)` or `@Spec(...)`. One test MAY cover
several scenarios. Frontend and Android results come from JUnit reports given with another `--results`.

#### Scenario: SPT-002.a Single and multiple tags are collected
- **GIVEN** one test tagged `spec("ABC-001.a")` and another tagged `spec("ABC-001.a", "ABC-001.b")`
- **WHEN** the trace tool runs
- **THEN** scenario `ABC-001.a` SHALL be covered by both tests and `ABC-001.b` by the second test, identified by pytest node ID

#### Scenario: SPT-002.b Malformed tag is rejected
- **WHEN** a test is tagged with a value that is not a scenario ID (for example `spec("ABC-001")` or `spec("abc")`)
- **THEN** the tool SHALL report the test node ID and the bad value, and exit with code 1

#### Scenario: SPT-002.c Frontend tests count
- **GIVEN** a file `frontend/src/ui/Pill.test.tsx` with `spec(["ABC-001.b"], "a pill can be chosen", ...)`
- **WHEN** the trace tool runs with the frontend's JUnit report in which that test passed
- **THEN** `ABC-001.b` SHALL be covered by that test, identified by its file and name, and a failing result for
  it SHALL fail the check as for a pytest test

#### Scenario: SPT-002.d Android tests count
- **GIVEN** a file `android/core/src/test/kotlin/now/autodo/core/PillTest.kt` in package `now.autodo.core` with a
  class `PillTest` whose function `` `a pill can be chosen` `` carries `@Spec("ABC-001.b")`
- **WHEN** the trace tool runs with a Gradle JUnit report in which that test failed, and again with no Android report
- **THEN** the first run SHALL fail the check naming that test, and the second SHALL count `ABC-001.b` as covered

### Requirement: SPT-003 Every scenario is covered
The trace tool SHALL fail when any scenario in the living specs has no tagged test.

#### Scenario: SPT-003.a Uncovered scenario fails the check
- **WHEN** scenario `ABC-001.b` exists in a living spec and no test is tagged with it
- **THEN** the tool SHALL list `ABC-001.b` as uncovered and exit with code 1

#### Scenario: SPT-003.b Fully covered specs pass
- **WHEN** every scenario has at least one tagged test and no other check fails
- **THEN** the tool SHALL exit with code 0

### Requirement: SPT-004 Orphan tags and pending changes
The trace tool SHALL fail on test tags that reference no known scenario. Scenarios from active change deltas are known as pending. With `--change <id>`, the ADDED and MODIFIED scenarios of that change SHALL also be checked for coverage.

#### Scenario: SPT-004.a Tag for an unknown ID fails the check
- **WHEN** a test is tagged `spec("ZZZ-999.a")` and no living spec or active change defines that scenario
- **THEN** the tool SHALL list the test and the ID as an orphan and exit with code 1

#### Scenario: SPT-004.b Tag for a pending scenario is accepted
- **WHEN** a test is tagged with a scenario that is only ADDED in an active change
- **THEN** the tool SHALL not report it as an orphan, and SHALL list it as pending

#### Scenario: SPT-004.c Change mode checks pending coverage
- **WHEN** the tool runs with `--change <id>` and a scenario ADDED or MODIFIED in that change has no tagged test
- **THEN** the tool SHALL list that scenario as uncovered and exit with code 1

### Requirement: SPT-005 Covering tests must pass
When given test results (JUnit XML via `--results <file>`), the trace tool SHALL count a scenario as satisfied only if at least one covering test passed and none failed. Without results, it runs in static mode.

#### Scenario: SPT-005.a Failing covering test fails the scenario
- **WHEN** the results file shows a covering test of `ABC-001.a` as failed or errored
- **THEN** the tool SHALL list `ABC-001.a` as failing, with the test node ID, and exit with code 1

#### Scenario: SPT-005.b Skipped-only coverage counts as uncovered
- **WHEN** every covering test of `ABC-001.a` is reported as skipped
- **THEN** the tool SHALL list `ABC-001.a` as uncovered and exit with code 1

#### Scenario: SPT-005.c Static mode skips the pass check
- **WHEN** the tool runs with `--static`
- **THEN** it SHALL perform every check except the pass check, and state in its output that test results were not checked

### Requirement: SPT-006 Detect drift with the trace lock
The trace tool SHALL keep `openspec/trace.lock`. For each scenario it records the hash of its normalised text and the source hash of each covering test. A scenario has drifted when its text hash differs from the lock while none of its covering tests' source hashes changed.

#### Scenario: SPT-006.a Changed scenario with unchanged tests is drift
- **GIVEN** a lock entry for `ABC-001.a`
- **WHEN** the scenario text changes and no covering test's source changes
- **THEN** the tool SHALL report `ABC-001.a` as drifted and exit with code 1

#### Scenario: SPT-006.b Changed scenario with a changed test is not drift
- **WHEN** the scenario text changes and at least one covering test's source also changes
- **THEN** the tool SHALL NOT report drift for that scenario

#### Scenario: SPT-006.c New scenario is not drift
- **WHEN** a scenario has no lock entry
- **THEN** the tool SHALL NOT report it as drifted (coverage is checked by SPT-003)

#### Scenario: SPT-006.d Lock is written only on request and deterministically
- **WHEN** the tool runs without `--update-lock`
- **THEN** it SHALL NOT modify the lock file
- **AND WHEN** it runs with `--update-lock` twice on an unchanged tree
- **THEN** both runs SHALL produce a byte-identical lock with entries sorted by ID

#### Scenario: SPT-006.e Stale lock entries fail the check
- **WHEN** the lock contains a scenario ID that no longer exists in the living specs
- **THEN** the tool SHALL list it as stale and exit with code 1, and `--update-lock` SHALL remove it

#### Scenario: SPT-006.f Whitespace-only edits are not text changes
- **WHEN** a scenario changes only in whitespace or line wrapping
- **THEN** its text hash SHALL stay the same

### Requirement: SPT-007 Report and exit codes
The trace tool SHALL print a human-readable report with counts per category. With `--json` it SHALL print the same findings as JSON. Exit codes SHALL be: 0 for no findings, 1 for traceability findings, 2 for parse or usage errors.

#### Scenario: SPT-007.a Human report shows counts
- **WHEN** the tool finishes
- **THEN** it SHALL print the counts of scenarios, covered, uncovered, orphan tags, failing, drifted, stale and pending

#### Scenario: SPT-007.b JSON report is machine-readable
- **WHEN** the tool runs with `--json`
- **THEN** stdout SHALL be a single JSON document listing every finding with its category, ID and location

#### Scenario: SPT-007.c Exit codes distinguish findings from errors
- **WHEN** the specs cannot be parsed or arguments are invalid
- **THEN** the exit code SHALL be 2, and it SHALL be 1 when only traceability findings exist

### Requirement: SPT-008 Single gate command
The gate command SHALL run every project gate, report each one's result, and exit non-zero if any gate failed. The gates are lint, format check, type check, import contract, the frontend gate (lint, types, component tests with results, build), the API contract drift check (API-004), tests with results, trace with both results, spec validation, the changelog check (REL-003) and pre-commit.

#### Scenario: SPT-008.a All gates pass
- **WHEN** every gate succeeds
- **THEN** the gate command SHALL print a pass line per gate and exit with code 0

#### Scenario: SPT-008.b A failing gate is reported and others still run
- **WHEN** one gate fails
- **THEN** the gate command SHALL still run the remaining gates, name the failing gate in its summary, and exit non-zero

### Requirement: SPT-009 Quiet gate output
The gate command SHALL write each gate's full output to `.gate/<gate>.log`. It SHALL print the output of a gate only when that gate fails, limited to its last lines and followed by the log path.

#### Scenario: SPT-009.a Passing output stays in the log
- **WHEN** a gate passes
- **THEN** the gate command SHALL print only its pass line, and its full output SHALL be in `.gate/<gate>.log`

#### Scenario: SPT-009.b Failing output is shown in short
- **WHEN** a gate fails with long output
- **THEN** the gate command SHALL print the last lines of that output and the log path, and SHALL not print the earlier lines

### Requirement: SPT-010 Fast gate for the inner loop
`python -m tools.gate --fast` SHALL run lint and format check on the Python files changed against the main branch (staged, unstaged and untracked), then the tests that are not marked `slow`, in parallel, stopping at the first failure. It SHALL run no other gate, and its summary SHALL say that it is not the full gate.

#### Scenario: SPT-010.a Fast gates only
- **WHEN** the gate command runs with `--fast` and Python files have changed
- **THEN** it SHALL run lint and format check on exactly those files and the tests without the `slow` marker, and SHALL not run types, import contract, trace, spec validation or pre-commit

#### Scenario: SPT-010.b Nothing changed
- **WHEN** the gate command runs with `--fast` and no Python file has changed
- **THEN** it SHALL skip lint and format check, still run the tests, and its summary SHALL say that the full gate is still needed

### Requirement: SPT-011 The gate traces changes in progress
The full gate SHALL pass to the trace gate, as a change to check, every active change that has at least one ticked task in its `tasks.md`. An active change with no ticked task is a proposal still waiting for approval; the gate SHALL not check its coverage.

#### Scenario: SPT-011.a A waiting proposal does not fail the gate
- **GIVEN** an active change with no ticked task and another with one ticked task
- **WHEN** the gate command builds its gates
- **THEN** the trace gate SHALL check only the change with the ticked task
