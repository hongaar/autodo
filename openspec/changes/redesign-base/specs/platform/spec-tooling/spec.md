## MODIFIED Requirements

### Requirement: SPT-002 Collect test tags
The trace tool SHALL collect the spec tags of every test under `tests/` and of every frontend component test
(`frontend/src/**/*.test.ts` and `*.test.tsx`). A pytest test declares a tag with
`@pytest.mark.spec("<ID>", ...)`; a frontend test declares it by passing literal IDs as the first argument of
`spec(["<ID>", ...], "<name>", ...)`. One test MAY cover several scenarios. Frontend test results come from the
JUnit report of the frontend test runner, given with a second `--results`.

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

### Requirement: SPT-008 Single gate command
The gate command SHALL run every project gate, report each one's result, and exit non-zero if any gate failed. The gates are lint, format check, type check, import contract, the frontend gate (lint, types, component tests with results, build), the API contract drift check (API-004), tests with results, trace with both results, spec validation, the changelog check (REL-003) and pre-commit.

#### Scenario: SPT-008.a All gates pass
- **WHEN** every gate succeeds
- **THEN** the gate command SHALL print a pass line per gate and exit with code 0

#### Scenario: SPT-008.b A failing gate is reported and others still run
- **WHEN** one gate fails
- **THEN** the gate command SHALL still run the remaining gates, name the failing gate in its summary, and exit non-zero
