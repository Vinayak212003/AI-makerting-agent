"""Markdown rendering helpers shared by every structured output model."""
from __future__ import annotations

from typing import Iterable, Sequence

from pydantic import BaseModel, Field


def clean(value: object) -> str:
    return str(value).strip() if value is not None else ""


def h(level: int, title: str) -> str:
    return f"{'#' * level} {title}"


def para(text: object) -> str:
    text = clean(text)
    return text if text else "_Not specified._"


def bullets(items: Iterable[object], empty: str = "_None provided._") -> str:
    rows = [f"- {clean(i)}" for i in (items or []) if clean(i)]
    return "\n".join(rows) if rows else empty


def numbered(items: Iterable[object], empty: str = "_None provided._") -> str:
    rows = [f"{n}. {clean(i)}" for n, i in enumerate((items or []), start=1) if clean(i)]
    return "\n".join(rows) if rows else empty


def table(headers: Sequence[str], rows: Sequence[Sequence[object]],
          empty: str = "_No data._") -> str:
    if not rows:
        return empty
    head = "| " + " | ".join(headers) + " |"
    sep = "| " + " | ".join("---" for _ in headers) + " |"
    body = [
        "| " + " | ".join(clean(c).replace("\n", " ").replace("|", "\\|") for c in row) + " |"
        for row in rows
    ]
    return "\n".join([head, sep, *body])


def join(blocks: Iterable[str]) -> str:
    return "\n\n".join(b for b in blocks if b and b.strip())


class RawOutput(BaseModel):
    """Fallback container used when structured generation cannot be validated."""

    title: str = "Marketing Output"
    markdown_body: str = ""
    assumptions: list[str] = Field(default_factory=list)

    def to_markdown(self) -> str:
        return join([
            h(1, self.title),
            self.markdown_body,
            h(2, "Assumptions") + "\n" + bullets(self.assumptions),
        ])
