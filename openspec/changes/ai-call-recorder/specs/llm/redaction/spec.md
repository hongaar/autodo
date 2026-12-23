## ADDED Requirements

### Requirement: RED-012 What hid a value, and trying it out
For every placeholder of a recorded call (LLM-023) autodo SHALL say what replaced the value: a fixed rule (RED-001), a value autodo already knew (RED-005) or the name finder (RED-009). For a recorded call of a model on this computer, a user SHALL be able to try the hiding on its input. That SHALL run every step a request to an online model goes through, with the name finder also when *Hide names first* is off, SHALL show the result, and SHALL send nothing and change nothing in the recorded call.

#### Scenario: RED-012.a What hid each value
- **GIVEN** the recorder on, a chosen online model, and the known value `my car` labelled `CAR`
- **WHEN** a workload is called with `Jan Jansen paid for my car from NL91ABNA0417164300`
- **THEN** the recorded call SHALL say that the name finder hid `Jan Jansen`, that autodo already knew `my car`, and that a fixed rule hid the IBAN

#### Scenario: RED-012.b Trying it on a call of a local model
- **GIVEN** a recorded call of a model on this computer whose input names `Jan Jansen` and holds `NL91ABNA0417164300`
- **WHEN** a user tries the name hiding on it
- **THEN** the answer SHALL hold the input with a placeholder for each and what hid them, no provider SHALL receive a request, and the recorded call SHALL still hold the original input
