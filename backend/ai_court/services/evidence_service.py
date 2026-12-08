from __future__ import annotations

from ai_court.models import CaseInput, EvidenceItem


class EvidenceService:
    @staticmethod
    def summarize_evidence(case_input: CaseInput) -> str:
        if not case_input.evidence_items:
            return "No evidence items were submitted."
        lines: list[str] = []
        for item in case_input.evidence_items:
            disputed = "disputed" if item.disputed else "not disputed"
            lines.append(
                f"{item.evidence_id}: {item.title} ({item.type}, {disputed}) - "
                f"authenticity {item.authenticity_score:.2f}, relevance {item.relevance_score:.2f}. "
                f"BSA notes: {item.applicable_bsa_notes or 'None supplied'}"
            )
        return "\n".join(lines)

    @staticmethod
    def from_cli_blocks(blocks: list[str]) -> list[EvidenceItem]:
        evidence: list[EvidenceItem] = []
        for index, description in enumerate(blocks, start=1):
            clean = description.strip()
            if not clean:
                continue
            evidence.append(
                EvidenceItem(
                    evidence_id=f"E-{index}",
                    title=f"Evidence {index}",
                    description=clean,
                    type="document",
                    relevance_score=0.6,
                    authenticity_score=0.5,
                    admissibility_notes="User-supplied item; requires BSA admissibility review.",
                    applicable_bsa_notes="Assess relevance, proof of contents, and authenticity under BSA.",
                )
            )
        return evidence
