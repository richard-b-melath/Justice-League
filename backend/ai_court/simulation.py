from __future__ import annotations

import json
from pathlib import Path
from collections.abc import Iterator

from ai_court.config import AppConfig, PARSED_CASES_DIR
from ai_court.ingestion import CaseExtractor, CaseValidator, DocumentLoader
from ai_court.models import (
    AgentTurnEvent,
    CaseExtractionResult,
    DocumentInput,
    JudgeDecisionEvent,
    RoundResult,
    RoundSummaryEvent,
    SimulationEvent,
    SpeakerSummariesEvent,
)
from ai_court.openai_client import OpenAIChatClient
from ai_court.workflows import RoundController


class CourtSimulation:
    """Terminal MVP wrapper around the backend-ready v0.3 services."""

    def __init__(self) -> None:
        self.config = AppConfig.from_env()
        self.chat_client = OpenAIChatClient(config=self.config)
        self.document_loader = DocumentLoader()
        self.case_extractor = CaseExtractor(self.chat_client)
        self.case_validator = CaseValidator()
        self.document_input: DocumentInput | None = None
        self.extraction_result: CaseExtractionResult | None = None
        self.round_controller: RoundController | None = None

    def run(self) -> None:
        self._print_banner()
        try:
            self.document_input = self.upload_case_document()
            self.extraction_result = self.extract_case(self.document_input)
            self._save_parsed_case(self.extraction_result)
            print_section("CASE INTAKE SUMMARY")
            print(self.get_case_summary())

            if self.extraction_result.ready_status == "insufficient":
                print("\nThe document is critically incomplete for a reliable simulation.")
                clarification = prompt_multiline("Add missing details, or leave blank to stop")
                if not clarification:
                    print("Simulation stopped before courtroom initialization.")
                    return
                merged = f"{self.document_input.raw_text}\n\nAdditional details:\n{clarification}"
                self.document_input = self.document_loader.from_text(merged)
                self.extraction_result = self.extract_case(self.document_input)
                self._save_parsed_case(self.extraction_result)
                print_section("UPDATED CASE INTAKE SUMMARY")
                print(self.get_case_summary())

            if not prompt_yes_no("Start simulation?"):
                print("Simulation not started.")
                return

            self.start_simulation()
            while self.round_controller and not self.round_controller.state.is_complete:
                for event in self.run_next_round():
                    render_event(event)
                result = self.get_round_result()
                if result is None:
                    print("No round result was produced.")
                    break
                if not result.should_continue:
                    break
                action = prompt_next_action(result.round_number + 1)
                if action == "END":
                    self.end_simulation()
                    print("Simulation ended by user.")
                    break

            print_section("TRANSCRIPT")
            transcript = self.get_transcript()
            print(f"Transcript ID: {transcript.transcript_id}")
            print("Saved under ai_court/storage/transcripts/")
        except Exception as exc:
            print_section("SAFE ERROR")
            print("The terminal app stopped safely without exposing secrets.")
            print(f"Reason: {exc}")

    def upload_case_document(self, source: str | None = None, is_path: bool | None = None) -> DocumentInput:
        if source is not None:
            if is_path:
                return self.document_loader.from_path(source)
            return self.document_loader.from_text(source)

        print_section("STEP 1: CASE DOCUMENT")
        mode = prompt_choice("Provide case document by file path or pasted text?", ["file", "paste"], "paste")
        if mode == "file":
            path = prompt_one_line("Enter .txt or .md file path")
            return self.document_loader.from_path(path)
        raw_text = prompt_multiline("Paste the complete case document")
        return self.document_loader.from_text(raw_text)

    def extract_case(self, document_input: DocumentInput | None = None) -> CaseExtractionResult:
        document = document_input or self.document_input
        if document is None:
            raise RuntimeError("No case document has been loaded.")
        result = self.case_extractor.extract(document)
        return self.case_validator.validate_extraction(result)

    def get_case_summary(self) -> str:
        if self.extraction_result is None:
            return "No case has been extracted yet."
        result = self.extraction_result
        case = result.case_input
        charges = ", ".join(item.title for item in case.claims_or_charges) or "Unknown"
        parties = ", ".join(f"{party.name} ({party.role})" for party in case.parties) or "Unknown"
        missing = ", ".join(result.missing_fields) or "None"
        warnings = "\n".join(f"- {item}" for item in result.warnings) or "- None"
        contradictions = "\n".join(f"- {item}" for item in result.contradictions) or "- None"
        return (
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

    def start_simulation(self) -> None:
        if self.extraction_result is None:
            raise RuntimeError("Extract a case before starting simulation.")
        self.round_controller = RoundController(
            case_input=self.extraction_result.case_input,
            client=self.chat_client,
            config=self.config,
        )
        self.round_controller.start_simulation()

    def run_next_round(self) -> Iterator[SimulationEvent]:
        if self.round_controller is None:
            raise RuntimeError("Simulation has not been started.")
        return self.round_controller.run_next_round()

    def get_round_result(self) -> RoundResult | None:
        if self.round_controller is None:
            return None
        return self.round_controller.get_round_result()

    def end_simulation(self) -> None:
        if self.round_controller is not None:
            self.round_controller.end_simulation()

    def get_transcript(self):
        if self.round_controller is None:
            raise RuntimeError("Simulation has not been started.")
        return self.round_controller.get_transcript()

    @staticmethod
    def _save_parsed_case(result: CaseExtractionResult) -> Path:
        PARSED_CASES_DIR.mkdir(parents=True, exist_ok=True)
        safe_title = "".join(ch if ch.isalnum() else "_" for ch in result.case_input.case_title)
        path = PARSED_CASES_DIR / f"{safe_title[:60] or 'parsed_case'}.json"
        path.write_text(json.dumps(result.model_dump(mode="json"), indent=2), encoding="utf-8")
        return path

    @staticmethod
    def _print_banner() -> None:
        print("=" * 72)
        print("AI COURT SIMULATION SYSTEM")
        print("Indian-law courtroom simulation for education and strategy testing only")
        print("=" * 72)


def prompt_multiline(label: str) -> str:
    print(f"\n{label}")
    print("Type your input. Submit an empty line when finished.")
    lines: list[str] = []
    while True:
        line = input("> ")
        if not line.strip():
            break
        lines.append(line)
    return "\n".join(lines).strip()


def prompt_one_line(label: str, default: str = "") -> str:
    suffix = f" [{default}]" if default else ""
    value = input(f"\n{label}{suffix}: ").strip()
    return value or default


def prompt_choice(label: str, choices: list[str], default: str) -> str:
    print(f"\n{label}")
    for index, choice in enumerate(choices, start=1):
        default_marker = " (default)" if choice == default else ""
        print(f"{index}. {choice}{default_marker}")
    raw = input("> ").strip()
    if not raw:
        return default
    if raw.isdigit():
        index = int(raw)
        if 1 <= index <= len(choices):
            return choices[index - 1]
    if raw in choices:
        return raw
    print(f"Unknown choice. Using default: {default}")
    return default


def prompt_yes_no(label: str) -> bool:
    raw = input(f"\n{label} [yes/no]: ").strip().lower()
    return raw in {"y", "yes"}


def prompt_next_action(next_round: int) -> str:
    print("\nNext Action:")
    print(f"Type NEXT to proceed to Round {next_round}.")
    print("Type END to stop simulation.")
    while True:
        raw = input("> ").strip().upper()
        if raw in {"NEXT", "END"}:
            return raw
        print("Please type NEXT or END.")


def print_section(title: str) -> None:
    print("\n" + "=" * 72)
    print(title)
    print("=" * 72)


def render_event(event: SimulationEvent) -> None:
    if isinstance(event, AgentTurnEvent):
        body = f"{event.content}\n\nSummary:\n{event.summary}"
        print_live_section(
            f"ROUND {event.round_number} - {event.agent_name.upper()}",
            body,
        )
        return

    if isinstance(event, JudgeDecisionEvent):
        if event.decision == "final_verdict":
            detailed_verdict = event.verdict or event.reasoning
            print_live_section(
                f"ROUND {event.round_number} - FINAL VERDICT",
                detailed_verdict,
            )
            return

        body = (
            f"Decision: {event.decision}\n"
            f"Prosecution Score: {event.scores.prosecution_score}\n"
            f"Defense Score: {event.scores.defense_score}\n"
            f"Evidence Score: {event.scores.evidence_score}\n\n"
            f"{event.reasoning}"
        )
        if event.verdict:
            body += f"\n\nVerdict: {event.verdict}"
        print_live_section(f"ROUND {event.round_number} - JUDGE EVALUATION", body)
        return

    if isinstance(event, RoundSummaryEvent):
        body = (
            f"1. {event.summary_line_1}\n"
            f"2. {event.summary_line_2}"
        )
        print_live_section(f"ROUND {event.round_number} SUMMARY", body)
        print(f"\nCurrent Advantage: {event.advantage}", flush=True)
        return

    if isinstance(event, SpeakerSummariesEvent):
        lines = [
            f"- {item.speaker} ({item.role}): {item.summary}"
            for item in event.summaries
        ]
        print_live_section(
            f"ROUND {event.round_number} SPEAKER SUMMARIES",
            "\n".join(lines) if lines else "No speaker summaries available.",
        )


def print_live_section(title: str, content: str) -> None:
    print("\n" + "-" * 50, flush=True)
    print(title, flush=True)
    print("-" * 50, flush=True)
    print(content, flush=True)
