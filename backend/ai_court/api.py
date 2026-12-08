from __future__ import annotations

from dataclasses import dataclass
from threading import RLock
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from ai_court.config import AppConfig
from ai_court.ingestion import CaseExtractor, CaseValidator, DocumentLoader
from ai_court.models import (
    CaseExtractionResult,
    CaseInput,
    CourtTranscript,
    ReadyStatus,
    RoundResult,
    RoundState,
    SimulationEvent,
    SimulationStatus,
)
from ai_court.openai_client import OpenAIChatClient
from ai_court.workflows import RoundController


app = FastAPI(
    title="AI Court Simulation API",
    description=(
        "HTTP API for the Indian-law AI courtroom simulation backend. "
        "Simulation output is educational only and is not legal advice."
    ),
    version="0.4.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1):(5173|8080|8081|8082|8083)",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ExtractCaseRequest(BaseModel):
    text: str = Field(min_length=1)


class CaseSummaryResponse(BaseModel):
    case_title: str
    case_type: str
    jurisdiction: str
    parties: list[str]
    claims_or_charges: list[str]
    evidence_count: int
    witness_count: int
    ready_status: ReadyStatus
    extraction_confidence: float
    missing_fields: list[str]
    contradictions: list[str]
    warnings: list[str]
    summary_text: str


class ExtractCaseResponse(BaseModel):
    extraction: CaseExtractionResult
    summary: CaseSummaryResponse


class CreateSimulationRequest(BaseModel):
    case_input: CaseInput


class CreateSimulationResponse(BaseModel):
    simulation_id: str
    state: RoundState


class SimulationStateResponse(BaseModel):
    simulation_id: str
    status: SimulationStatus
    round_number: int
    max_rounds: int
    case_title: str
    transcript_id: str
    last_round_result: RoundResult | None = None


class RunRoundResponse(BaseModel):
    simulation_id: str
    events: list[SimulationEvent]
    round_result: RoundResult | None
    state: RoundState


class ErrorResponse(BaseModel):
    detail: str


@dataclass
class SimulationSession:
    controller: RoundController


class ApiServices:
    def __init__(self) -> None:
        self._lock = RLock()
        self._config: AppConfig | None = None
        self._client: OpenAIChatClient | None = None
        self.document_loader = DocumentLoader()
        self.case_validator = CaseValidator()
        self.sessions: dict[str, SimulationSession] = {}

    def config(self) -> AppConfig:
        with self._lock:
            if self._config is None:
                self._config = AppConfig.from_env()
            return self._config

    def client(self) -> OpenAIChatClient:
        with self._lock:
            if self._client is None:
                self._client = OpenAIChatClient(config=self.config())
            return self._client

    def case_extractor(self) -> CaseExtractor:
        return CaseExtractor(self.client())

    def create_session(self, case_input: CaseInput) -> tuple[str, RoundController]:
        controller = RoundController(
            case_input=case_input,
            client=self.client(),
            config=self.config(),
        )
        controller.start_simulation()
        simulation_id = f"S-{uuid4().hex[:12]}"
        self.sessions[simulation_id] = SimulationSession(controller=controller)
        return simulation_id, controller

    def session(self, simulation_id: str) -> SimulationSession:
        try:
            return self.sessions[simulation_id]
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="Simulation not found.") from exc


services = ApiServices()


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post(
    "/api/cases/extract",
    response_model=ExtractCaseResponse,
    responses={503: {"model": ErrorResponse}},
)
def extract_case(request: ExtractCaseRequest) -> ExtractCaseResponse:
    try:
        document = services.document_loader.from_text(request.text)
        extraction = services.case_extractor().extract(document)
        extraction = services.case_validator.validate_extraction(extraction)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return ExtractCaseResponse(
        extraction=extraction,
        summary=_case_summary(extraction),
    )


@app.post(
    "/api/simulations",
    response_model=CreateSimulationResponse,
    responses={503: {"model": ErrorResponse}},
)
def create_simulation(request: CreateSimulationRequest) -> CreateSimulationResponse:
    try:
        simulation_id, controller = services.create_session(request.case_input)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return CreateSimulationResponse(simulation_id=simulation_id, state=controller.state)


@app.get("/api/simulations/{simulation_id}", response_model=SimulationStateResponse)
def get_simulation(simulation_id: str) -> SimulationStateResponse:
    session = services.session(simulation_id)
    controller = session.controller
    return _simulation_state(simulation_id, controller)


@app.post(
    "/api/simulations/{simulation_id}/rounds/next",
    response_model=RunRoundResponse,
    responses={409: {"model": ErrorResponse}},
)
def run_next_round(simulation_id: str) -> RunRoundResponse:
    session = services.session(simulation_id)
    controller = session.controller
    if controller.state.is_complete:
        raise HTTPException(status_code=409, detail="Simulation is already complete.")

    events = list(controller.run_next_round())
    return RunRoundResponse(
        simulation_id=simulation_id,
        events=events,
        round_result=controller.get_round_result(),
        state=controller.state,
    )


@app.get("/api/simulations/{simulation_id}/round-result", response_model=RoundResult | None)
def get_round_result(simulation_id: str) -> RoundResult | None:
    return services.session(simulation_id).controller.get_round_result()


@app.get("/api/simulations/{simulation_id}/transcript", response_model=CourtTranscript)
def get_transcript(simulation_id: str) -> CourtTranscript:
    return services.session(simulation_id).controller.get_transcript()


@app.post("/api/simulations/{simulation_id}/end", response_model=RoundState)
def end_simulation(simulation_id: str) -> RoundState:
    return services.session(simulation_id).controller.end_simulation()


def _case_summary(result: CaseExtractionResult) -> CaseSummaryResponse:
    case = result.case_input
    charges = ", ".join(item.title for item in case.claims_or_charges) or "Unknown"
    parties = ", ".join(f"{party.name} ({party.role})" for party in case.parties) or "Unknown"
    missing = ", ".join(result.missing_fields) or "None"
    warnings = "\n".join(f"- {item}" for item in result.warnings) or "- None"
    contradictions = "\n".join(f"- {item}" for item in result.contradictions) or "- None"
    summary_text = (
        f"Case title: {case.case_title}\n"
        f"Case type: {case.case_type}\n"
        f"Jurisdiction: {case.jurisdiction}"
        f"{', ' + case.state if case.state else ''}\n"
        f"Parties: {parties}\n"
        f"Charges/claims: {charges}\n"
        f"Evidence count: {len(case.evidence_items)}\n"
        f"Witness count: {len(case.witnesses)}\n"
        f"Ready status: {result.ready_status}\n"
        f"Extraction confidence: {result.extraction_confidence:.2f}\n"
        f"Missing details: {missing}\n\n"
        f"Contradictions:\n{contradictions}\n\n"
        f"Warnings:\n{warnings}"
    )
    return CaseSummaryResponse(
        case_title=case.case_title,
        case_type=case.case_type,
        jurisdiction=f"{case.jurisdiction}{', ' + case.state if case.state else ''}",
        parties=[f"{party.name} ({party.role})" for party in case.parties],
        claims_or_charges=[item.title for item in case.claims_or_charges],
        evidence_count=len(case.evidence_items),
        witness_count=len(case.witnesses),
        ready_status=result.ready_status,
        extraction_confidence=result.extraction_confidence,
        missing_fields=result.missing_fields,
        contradictions=result.contradictions,
        warnings=result.warnings,
        summary_text=summary_text,
    )


def _simulation_state(simulation_id: str, controller: RoundController) -> SimulationStateResponse:
    return SimulationStateResponse(
        simulation_id=simulation_id,
        status=controller.state.status,
        round_number=controller.state.round_number,
        max_rounds=controller.state.max_rounds,
        case_title=controller.state.case_input.case_title,
        transcript_id=controller.state.transcript.transcript_id,
        last_round_result=controller.get_round_result(),
    )
