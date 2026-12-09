## MODIFIED Requirements

### Requirement: LLM-019 Embedding calls are private like any other
An embedding call to a model that is not `local` SHALL have its texts redacted as any workload's input is (RED-001 to RED-008), SHALL be logged in the egress log (LLM-009) with the input field `texts`, and SHALL count its input tokens towards costs and budgets (LLM-008). The `openai_compatible` kind SHALL send embedding calls to the `/embeddings` path of the base URL and report the vectors, tokens and duration; an answer with more or fewer vectors than texts SHALL be a provider error.

#### Scenario: LLM-019.a A cloud embedding call
- **GIVEN** `index.embed` set to `cloud_only` and a cloud embedding model on a local test server speaking the OpenAI embeddings API, priced at `0.02` per million input tokens
- **WHEN** `index.embed` is called with a text holding `NL91ABNA0417164300`
- **THEN** the server SHALL receive the text with a placeholder instead of the IBAN at the path `/v1/embeddings`, and the egress log SHALL show one entry with workload `index.embed`, field `texts`, the tokens, the cost and `ok`

#### Scenario: LLM-019.b Too few vectors
- **GIVEN** a local embedding server that answers two vectors for three texts
- **WHEN** `index.embed` is called with three texts
- **THEN** the call SHALL fail on that model with a provider error saying the answer held 2 vectors for 3 texts
