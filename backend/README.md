# AI Court Simulation System

A terminal-based Python backend that simulates an Indian-law courtroom using
multiple OpenAI-powered agents. Version 0.3 accepts a pasted or uploaded case
document, extracts structured case data, initializes agents automatically, and
runs the simulation one round at a time.

This project is for legal simulation, education, strategy testing, and research.
It is not legal advice and does not replace a licensed Indian advocate or court.

- `JudgeAgent`
- `ProsecutionLawyerAgent` / `PlaintiffLawyerAgent`
- `DefenseLawyerAgent`
- `OppositionClientAgent` / `ComplainantClientAgent`
- `AccusedClientAgent` / `DefendantClientAgent`
- `WitnessAgent`
- `EvidenceAnalystAgent`
- `CourtClerkAgent`

## Indian Law Scope

The backend is grounded in Indian law. For current criminal-law simulations it
defaults to the new criminal-law framework that came into force on 1 July 2024:

- Bharatiya Nyaya Sanhita, 2023 (BNS)
- Bharatiya Nagarik Suraksha Sanhita, 2023 (BNSS)
- Bharatiya Sakshya Adhiniyam, 2023 (BSA)

It also supports Indian constitutional, civil, contract, consumer, cyber, family,
tort, and property-law contexts where relevant.

## Setup

```powershell
pip install -r requirements.txt
$env:OPENAI_API_KEY="your_api_key_here"
$env:OPENAI_MODEL="gpt-4.1"
$env:MAX_COURT_ROUNDS="3"
python main.py
```

Copy `.env.example` for the available environment variables. Never commit a real
`.env` file or API key.

## FastAPI Server

The backend can also run as an HTTP API for a frontend client:

```powershell
pip install -r requirements.txt
$env:OPENAI_API_KEY="your_api_key_here"
$env:OPENAI_MODEL="gpt-4.1"
$env:MAX_COURT_ROUNDS="3"
uvicorn ai_court.api:app --reload --host 127.0.0.1 --port 8000
```

OpenAPI docs are available at:

- `http://127.0.0.1:8000/docs`
- `http://127.0.0.1:8000/redoc`

Core endpoints:

- `GET /api/health`
- `POST /api/cases/extract`
- `POST /api/simulations`
- `GET /api/simulations/{simulation_id}`
- `POST /api/simulations/{simulation_id}/rounds/next`
- `GET /api/simulations/{simulation_id}/round-result`
- `GET /api/simulations/{simulation_id}/transcript`
- `POST /api/simulations/{simulation_id}/end`

## v0.3 Backend Shape

```text
ai_court/
  config.py
  models.py
  exceptions.py
  openai_client.py
  ingestion/
  agents/
  prompts/
  services/
  workflows/
  storage/
    uploaded_cases/
    parsed_cases/
    transcripts/
    cases/
  tests/
```

Core model layer:

- `DocumentInput`
- `CaseExtractionResult`
- `CaseInput`
- `Party`
- `ChargeOrClaim`
- `LegalIssue`
- `EvidenceItem`
- `WitnessStatement`
- `AgentProfile`
- `AgentMemory`
- `CourtRound`
- `ArgumentSubmission`
- `Objection`
- `JudgeDecision`
- `RoundScore`
- `FinalVerdict`
- `CourtTranscript`
- `RoundState`
- `RoundResult`
- `RoundSummary`
- `TranscriptEntry`

## Flow

1. The terminal asks for a `.txt`/`.md` file path or pasted case document.
2. `DocumentLoader` normalizes the document.
3. `CaseExtractor` converts the document into strict JSON `CaseExtractionResult`.
4. `CaseValidator` marks the case as `ready`, `needs_minor_clarification`, or `insufficient`.
5. The app prints a short Case Intake Summary.
6. User chooses whether to start simulation.
7. `RoundController` runs exactly one courtroom round.
8. The judge returns strict JSON as a validated `JudgeDecision`.
9. `SummaryService` returns a strict JSON two-line `RoundSummary`.
10. The app pauses for `NEXT` or `END`.
11. Transcript JSON and Markdown are saved under `ai_court/storage/transcripts/`.

## Backend API Shape

The terminal wrapper exposes the same operations a future UI can call:

```python
simulation.upload_case_document()
simulation.extract_case()
simulation.get_case_summary()
simulation.start_simulation()
for event in simulation.run_next_round():
    render(event)
simulation.get_round_result()
simulation.end_simulation()
simulation.get_transcript()
```

The lower-level `RoundController` owns pause/resume state and is UI-ready:

- `start_simulation()`
- `run_next_round()` yields live `SimulationEvent` objects
- `get_round_result()`
- `end_simulation()`
- `get_transcript()`

Event types:

- `AgentTurnEvent`: streamed immediately after each agent turn with full
  courtroom `content` plus a short `summary` for that specific conversation.
- `JudgeDecisionEvent`: streamed immediately after validated judge JSON.
- `SpeakerSummariesEvent`: frontend-friendly compact summaries of what each
  participant said during the round.
- `RoundSummaryEvent`: streamed after the professional two-line summary.

Terminal rendering flushes stdout after every event, so users see each agent turn
live instead of waiting for the full round to finish.

## Reliability

- Pydantic models validate case, evidence, transcript, and judge output data.
- Case extraction, judge output, and round summaries use strict JSON and retry
  when validation fails.
- OpenAI requests use SDK timeout and retry configuration.
- Transcript logging occurs after every courtroom turn.
- `.gitignore` excludes `.env`, caches, uploaded cases, parsed cases, and
  generated transcript files.

## Tests

```powershell
python -m pytest ai_court\tests
```

The tests cover model validation, case ingestion validation, judge JSON parsing,
round controller pause behavior, and workflow state shape.
