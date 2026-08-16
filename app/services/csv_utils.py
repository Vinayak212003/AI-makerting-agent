"""Tabular / CSV parsing for Marketing Analytics. Never invents missing values."""
from __future__ import annotations

import csv
import io
import re
from typing import Any

NUMERIC_RE = re.compile(r"^-?[\d,.]+%?$")
MAX_ROWS_IN_PROMPT = 60


def _sniff_delimiter(text: str) -> str:
    sample = "\n".join(text.strip().splitlines()[:5])
    for delim in (",", "\t", ";", "|"):
        if sample.count(delim) >= 1:
            try:
                return csv.Sniffer().sniff(sample, delimiters=",\t;|").delimiter
            except csv.Error:
                return delim
    return ","


def parse_tabular(text: str) -> dict[str, Any]:
    """Parse pasted/CSV text into headers+rows with data-quality warnings."""
    result: dict[str, Any] = {"headers": [], "rows": [], "warnings": [], "row_count": 0}
    if not text or not text.strip():
        result["warnings"].append("No data was provided.")
        return result

    delimiter = _sniff_delimiter(text)
    reader = csv.reader(io.StringIO(text.strip()), delimiter=delimiter)
    rows = [r for r in reader if any(str(c).strip() for c in r)]
    if not rows:
        result["warnings"].append("The data could not be parsed into rows.")
        return result

    headers = [h.strip() for h in rows[0]]
    body = [[c.strip() for c in row] for row in rows[1:]]
    width = len(headers)

    cleaned: list[list[str]] = []
    for row in body:
        if len(row) < width:
            result["warnings"].append(
                f"Row {len(cleaned) + 2} has {len(row)} values but {width} columns were expected; "
                "missing values were left blank (not imputed).")
            row = row + [""] * (width - len(row))
        elif len(row) > width:
            result["warnings"].append(
                f"Row {len(cleaned) + 2} has extra values; the surplus was dropped.")
            row = row[:width]
        cleaned.append(row)

    blanks = sum(1 for row in cleaned for cell in row if not cell)
    if blanks:
        result["warnings"].append(f"{blanks} empty cell(s) detected. They are reported as missing.")

    result.update({"headers": headers, "rows": cleaned, "row_count": len(cleaned)})
    return result


def _to_number(value: str) -> float | None:
    if not value:
        return None
    raw = value.replace(",", "").replace("$", "").replace("€", "").replace("£", "").strip()
    pct = raw.endswith("%")
    raw = raw.rstrip("%")
    try:
        number = float(raw)
    except ValueError:
        return None
    return number / 100 if pct else number


def compute_derived_metrics(headers: list[str], rows: list[list[str]]) -> dict[str, str]:
    """Compute only metrics that the supplied columns actually support."""
    index = {h.strip().lower(): i for i, h in enumerate(headers)}
    totals: dict[str, float] = {}
    for key in ("impressions", "clicks", "leads", "conversions", "spend", "cost",
                "revenue", "opens", "sends", "delivered"):
        if key in index:
            values = [_to_number(row[index[key]]) for row in rows]
            values = [v for v in values if v is not None]
            if values:
                totals[key] = sum(values)

    out: dict[str, str] = {f"total_{k}": f"{v:,.2f}".rstrip("0").rstrip(".")
                           for k, v in totals.items()}
    spend = totals.get("spend", totals.get("cost"))

    if totals.get("impressions") and totals.get("clicks"):
        out["CTR"] = f"{totals['clicks'] / totals['impressions'] * 100:.2f}%"
    if totals.get("clicks") and (totals.get("leads") or totals.get("conversions")):
        conv = totals.get("conversions", totals.get("leads", 0))
        out["conversion_rate"] = f"{conv / totals['clicks'] * 100:.2f}%"
    if spend and totals.get("leads"):
        out["CPL"] = f"{spend / totals['leads']:.2f}"
    if spend and totals.get("conversions"):
        out["CAC"] = f"{spend / totals['conversions']:.2f}"
    if spend and totals.get("revenue"):
        out["ROAS"] = f"{totals['revenue'] / spend:.2f}x"
    if totals.get("opens") and (totals.get("delivered") or totals.get("sends")):
        base = totals.get("delivered", totals.get("sends", 0))
        out["open_rate"] = f"{totals['opens'] / base * 100:.2f}%"
    return out


def to_markdown_table(headers: list[str], rows: list[list[str]],
                      limit: int = MAX_ROWS_IN_PROMPT) -> str:
    if not headers:
        return "_No data._"
    shown = rows[:limit]
    head = "| " + " | ".join(headers) + " |"
    sep = "| " + " | ".join("---" for _ in headers) + " |"
    body = ["| " + " | ".join(c or "—" for c in row) + " |" for row in shown]
    extra = f"\n\n_{len(rows) - len(shown)} additional row(s) omitted._" if len(rows) > limit else ""
    return "\n".join([head, sep, *body]) + extra


def summarize_dataset(text: str) -> dict[str, Any]:
    """Full pipeline used by the UI and the analytics feature."""
    parsed = parse_tabular(text)
    derived = compute_derived_metrics(parsed["headers"], parsed["rows"]) if parsed["rows"] else {}
    table = to_markdown_table(parsed["headers"], parsed["rows"]) if parsed["rows"] else ""
    return {**parsed, "derived_metrics": derived, "markdown_table": table}


def dataset_to_context_text(text: str) -> str:
    """Compact, prompt-ready representation of the user's data."""
    summary = summarize_dataset(text)
    if not summary["rows"]:
        return text.strip()[:4000]
    blocks = [summary["markdown_table"]]
    if summary["derived_metrics"]:
        blocks.append("Derived metrics (calculated from the supplied data only):\n" +
                      "\n".join(f"- {k}: {v}" for k, v in summary["derived_metrics"].items()))
    if summary["warnings"]:
        blocks.append("Data quality warnings:\n" +
                      "\n".join(f"- {w}" for w in summary["warnings"]))
    return "\n\n".join(blocks)[:8000]
