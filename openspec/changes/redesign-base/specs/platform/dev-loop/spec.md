## ADDED Requirements

### Requirement: DEV-006 One synthetic world
The repository SHALL hold one synthetic world: the prototype's people, areas (`Household` and a second one, so
the area switch shows), mail, papers, payments and cards, with fake names, `example.com` addresses and `FAKE`
IBANs made at runtime. It SHALL be the frontend's mock answers and a dev seed: `python -m tools.world seed`
SHALL fill a fresh dev instance and refuse the instance `autodo` and any instance that holds data.

#### Scenario: DEV-006.a Seeding a throwaway instance
- **GIVEN** a fresh instance named `autodo-test`
- **WHEN** the seed runs against it
- **THEN** the instance SHALL have the user `alex` with the name `Alex` and the areas `Household` (`mint`) and
  `Business` (`sky`), and running the seed a second time SHALL refuse with a message and change nothing

#### Scenario: DEV-006.b The real instance is refused
- **WHEN** the seed is started against the instance `autodo`
- **THEN** it SHALL refuse before opening any storage and exit with a non-zero code
