## MODIFIED Requirements

### Requirement: SRH-009 Vectors stay current
The job `search-embed` SHALL embed, in batches through `index.embed`, every indexed item without a vector from the model `index.embed` uses now, or whose text changed since. A vector SHALL be made from the title, the other fields and at most 2,000 characters of the item's text. A sensitive fact SHALL never be embedded (MEM-004). Vectors of another model SHALL be kept until replaced and never compared with those of a different model. Items of a call that waits SHALL wait for the next run.

#### Scenario: SRH-009.a Changed items are embedded again
- **GIVEN** the todo `Book the boiler service` with a vector, renamed to `Book the chimney sweep`
- **WHEN** `search-embed` runs
- **THEN** the embedding model SHALL receive `Book the chimney sweep` once, and the todo SHALL have one vector, made from the new title

#### Scenario: SRH-009.b A new model embeds everything again
- **GIVEN** five items with vectors from the embedding model `embed-a`, and a reachable embedding model `embed-b`
- **WHEN** a user sets `ai.embedding_model` to `embed-b` (LLM-021), and searches by meaning before and after `search-embed` runs
- **THEN** before, the query SHALL be embedded by `embed-b` and no item SHALL be found by meaning; after, all five SHALL have a vector from `embed-b` and be found by meaning again

#### Scenario: SRH-009.c Sensitive facts are never embedded
- **GIVEN** the sensitive fact `Alarm code is 4321` and the fact `Alarm serviced in May`
- **WHEN** `search-embed` runs
- **THEN** the embedding model SHALL receive `Alarm serviced in May` and SHALL NOT receive `4321`
