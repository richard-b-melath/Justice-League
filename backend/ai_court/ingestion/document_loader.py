from __future__ import annotations

import re
from pathlib import Path

from ai_court.models import DocumentInput


class DocumentLoader:
    supported_suffixes = {".txt": "txt", ".md": "md"}

    def from_text(self, raw_text: str) -> DocumentInput:
        return DocumentInput(source_type="text", raw_text=self._normalize(raw_text))

    def from_path(self, file_path: str) -> DocumentInput:
        path = Path(file_path).expanduser()
        if not path.exists():
            raise FileNotFoundError(f"Case document not found: {path}")
        if not path.is_file():
            raise ValueError(f"Case document path is not a file: {path}")

        suffix = path.suffix.lower()
        if suffix not in self.supported_suffixes:
            raise ValueError("Only .txt and .md files are supported in v0.3.")

        raw_text = path.read_text(encoding="utf-8")
        return DocumentInput(
            source_type=self.supported_suffixes[suffix],  # type: ignore[arg-type]
            file_path=str(path),
            uploaded_filename=path.name,
            raw_text=self._normalize(raw_text),
        )

    @staticmethod
    def _normalize(raw_text: str) -> str:
        text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()
