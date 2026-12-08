from __future__ import annotations

from ai_court.models import CaseExtractionResult, ReadyStatus


class CaseValidator:
    critical_fields = ("facts", "parties", "claims_or_charges")

    def validate_extraction(self, result: CaseExtractionResult) -> CaseExtractionResult:
        missing = set(result.missing_fields)
        case = result.case_input

        if not case.facts.strip() or len(case.facts.strip()) < 30:
            missing.add("facts")
        if not case.parties:
            missing.add("parties")
        if not case.claims_or_charges:
            missing.add("claims_or_charges")

        result.missing_fields = sorted(missing)
        result.ready_status = self._ready_status(result)
        if result.ready_status != "ready" and "Simulation may need clarification before reliable use." not in result.warnings:
            result.warnings.append("Simulation may need clarification before reliable use.")
        return result

    @staticmethod
    def _ready_status(result: CaseExtractionResult) -> ReadyStatus:
        if any(field in result.missing_fields for field in CaseValidator.critical_fields):
            return "insufficient"
        if result.missing_fields or result.extraction_confidence < 0.65:
            return "needs_minor_clarification"
        return "ready"
