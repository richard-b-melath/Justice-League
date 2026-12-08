from __future__ import annotations

from ai_court.models import CaseInput


class LawReferenceService:
    @staticmethod
    def default_framework(case_input: CaseInput) -> list[str]:
        references = ["Indian legal framework only"]
        if case_input.case_type == "criminal":
            references.extend(
                [
                    "Bharatiya Nyaya Sanhita, 2023 (BNS)",
                    "Bharatiya Nagarik Suraksha Sanhita, 2023 (BNSS)",
                    "Bharatiya Sakshya Adhiniyam, 2023 (BSA)",
                    "Constitution of India where fundamental rights or due process arise",
                ]
            )
        elif case_input.case_type == "contract":
            references.extend(["Indian Contract Act, 1872", "BSA for proof of documents and facts"])
        elif case_input.case_type == "consumer":
            references.extend(["Consumer Protection Act, 2019", "BSA for evidentiary questions"])
        elif case_input.case_type == "cyber":
            references.extend(["Information Technology Act, 2000", "BNS/BNSS/BSA where criminal process applies"])
        else:
            references.extend(["Relevant Indian civil law", "BSA for evidence", "Constitution of India where relevant"])
        return references
