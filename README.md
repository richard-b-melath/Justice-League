# Justice League

**Justice League** is an AI-powered courtroom and defense strategy simulation for Indian law. It turns a case document or narrative into a structured case file, creates AI courtroom participants, and runs one or more courtroom rounds before producing an educational verdict.

> Justice League is for legal education and strategy research. It is not legal advice and must not replace a licensed advocate or court.

## Overview

Justice League combines a React frontend with a FastAPI backend to provide an interactive courtroom experience:

- Submit a `.txt` or `.md` case document, FIR, affidavit, or pasted narrative
- Extract parties, charges or claims, evidence, witnesses, facts, and legal issues
- Identify missing details, contradictions, and extraction warnings
- Simulate prosecution or plaintiff arguments against defense arguments
- Examine evidence and cross-examine virtual clients and witnesses
- Receive judge evaluation, round scores, summaries, and a final educational verdict
- Save courtroom transcripts as JSON and Markdown

## Features

### Case Intake

- Text paste and text/Markdown file upload
- Strict structured case extraction
- Case completeness status:
  - `ready`
  - `needs_minor_clarification`
  - `insufficient`
- Extraction confidence, contradictions, missing fields, and warnings

### AI Courtroom

- Prosecution or plaintiff lawyer
- Defense lawyer
- Complainant or plaintiff client
- Accused or defendant client
- Witness
- Evidence analyst
- Judge
- Court clerk support

### Simulation Controls

- Maximum round limit
- Pause after every round
- Continue or end the simulation
- Judge scores for prosecution, defense, and evidence
- Per-speaker summaries
- Final verdict and legal reasoning

### Interfaces

- Cinematic React frontend
- FastAPI HTTP API
- Terminal-based Python client
- OpenAPI and Swagger documentation

## Technology Stack

### Frontend

- React 19
- TanStack Router
- TanStack Start
- Vite
- Tailwind CSS
- Radix UI components
- Lucide icons
- Cloudflare/Vite deployment support

### Backend

- Python
- FastAPI
- Pydantic
- OpenAI Python SDK
- OpenAI-compatible chat completions
- pytest

## Project Structure

```text
.
├── backend/
│   ├── main.py                 # Terminal application entry point
│   ├── requirements.txt
│   └── ai_court/
│       ├── api.py              # FastAPI endpoints
│       ├── simulation.py       # Terminal simulation wrapper
│       ├── config.py           # Environment configuration
│       ├── models.py           # Pydantic domain models
│       ├── openai_client.py    # OpenAI request and retry handling
│       ├── ingestion/          # Document loading and case extraction
│       ├── agents/             # Judge and courtroom participants
│       ├── prompts/            # Agent and JSON-output prompts
│       ├── services/           # Evidence, summary, and transcript services
│       ├── workflows/          # Round control and simulation state
│       ├── storage/            # Local generated records
│       └── tests/              # Backend tests
└── frontend/
    ├── package.json
    ├── src/
    │   ├── routes/             # Intake, courtroom, summary, and verdict pages
    │   ├── components/         # Shared interface components
    │   └── lib/                # API client and browser session state
    └── public/
```

## Requirements

- Python 3.10 or newer
- Node.js 18 or newer
- npm or Bun
- An OpenAI API key

## Backend Setup

Create a virtual environment and install dependencies:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Set the required environment variables:

```powershell
$env:OPENAI_API_KEY="your-api-key"
$env:OPENAI_MODEL="gpt-4.1"
$env:MAX_COURT_ROUNDS="3"
```

Available configuration variables:

| Variable | Default | Purpose |
|---|---|---|
| `OPENAI_API_KEY` | Required | OpenAI API key |
| `OPENAI_MODEL` | `gpt-4.1` | Model used for extraction and courtroom responses |
| `MAX_COURT_ROUNDS` | `3` | Maximum rounds in a simulation |
| `OPENAI_TIMEOUT_SECONDS` | `60` | Request timeout |
| `OPENAI_MAX_RETRIES` | `2` | OpenAI request retries |
| `APP_ENV` | `development` | Application environment |

Do not commit API keys or `.env` files.

## Running the Terminal App

```powershell
cd backend
python main.py
```

The terminal asks for a case file or pasted case text, validates it, produces an intake summary, and starts rounds one at a time.

## Running the Web App

Start the backend API:

```powershell
cd backend
uvicorn ai_court.api:app --reload --host 127.0.0.1 --port 8000
```

In a second terminal, start the frontend:

```powershell
cd frontend
npm install
npm run dev
```

Open:

- Frontend: `http://localhost:5173`
- API documentation: `http://127.0.0.1:8000/docs`
- Alternative API documentation: `http://127.0.0.1:8000/redoc`

The frontend API base URL defaults to `http://127.0.0.1:8000`. To override it:

```powershell
$env:VITE_API_BASE_URL="https://your-api.example.com"
```

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/health` | API health check |
| `POST` | `/api/cases/extract` | Extract and validate a case |
| `POST` | `/api/simulations` | Create a simulation |
| `GET` | `/api/simulations/{id}` | Read simulation state |
| `POST` | `/api/simulations/{id}/rounds/next` | Run the next courtroom round |
| `GET` | `/api/simulations/{id}/round-result` | Read the latest round result |
| `GET` | `/api/simulations/{id}/transcript` | Read the complete transcript |
| `POST` | `/api/simulations/{id}/end` | End a simulation |

## Simulation Flow

```mermaid
flowchart TD
    A[Case document or pasted text] --> B[Document loader]
    B --> C[Structured case extraction]
    C --> D[Case validation]
    D --> E{Enough case detail?}
    E -->|No| F[Request clarification]
    F --> C
    E -->|Yes| G[Initialize courtroom agents]
    G --> H[Prosecution argument]
    H --> I[Defense rebuttal]
    I --> J[Evidence analysis]
    J --> K[Cross-examination]
    K --> L[Witness testimony]
    L --> M[Judge evaluation]
    M --> N[Round summary]
    N --> O{Continue or final verdict?}
    O -->|Continue| H
    O -->|End| P[Save transcript]
```

## Tests

Run the backend test suite:

```powershell
cd backend
python -m pytest ai_court\tests -q
```

The suite covers Pydantic models, case extraction and validation, judge JSON parsing, round-controller pause behavior, summaries, and workflow state.

## Frontend Commands

```powershell
cd frontend
npm run dev
npm run build
npm run lint
npm run format
npm run preview
```

## Generated Files

Justice League writes runtime content to:

```text
backend/ai_court/storage/
├── uploaded_cases/
├── parsed_cases/
├── cases/
└── transcripts/
```

Generated transcripts and parsed records should not be committed to GitHub.

## Indian Law Scope

Justice League is primarily grounded in Indian law and may address:

- Bharatiya Nyaya Sanhita, 2023
- Bharatiya Nagarik Suraksha Sanhita, 2023
- Bharatiya Sakshya Adhiniyam, 2023
- Constitutional law
- Civil and contract law
- Consumer law
- Cyber law
- Family law
- Tort and property law

Legal terminology and statutes change. AI-generated legal references may contain errors and must be independently verified.

## Current Limitations

- API simulation sessions are held in process memory and are lost after an API restart
- No authentication or per-user simulation ownership is implemented
- Model output can be incorrect or hallucinated
- The backend does not provide verified statutory-source retrieval
- Multiple API workers require shared persistent session storage
- Real-time round streaming is not yet implemented for HTTP clients

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make focused changes
4. Run backend tests and frontend builds
5. Submit a pull request with setup and testing details

## License

Add your preferred license before distributing this project publicly. A repository can include source code without granting reuse rights; MIT is a common choice for permissive open-source distribution.

## Disclaimer

Justice League uses artificial intelligence to create a fictional, educational courtroom simulation. Outputs may be incomplete or inaccurate and are not a substitute for legal advice, professional judgment, representation, or an actual court proceeding.
