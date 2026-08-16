"""Tolerant JSON parsing and compact schema hints for LLM prompting."""
from __future__ import annotations

import json
import re
from typing import Any, Literal, Type, Union, get_args, get_origin

from pydantic import BaseModel, ValidationError

_FENCE = re.compile(r"```(?:json|JSON)?\s*(.*?)```", re.DOTALL)


def strip_code_fences(text: str) -> str:
    if not text:
        return ""
    match = _FENCE.search(text)
    return match.group(1).strip() if match else text.strip()


def find_json_blob(text: str) -> str | None:
    """Return the first balanced {...} or [...] block, ignoring braces in strings."""
    if not text:
        return None
    for opener, closer in (("{", "}"), ("[", "]")):
        start = text.find(opener)
        if start == -1:
            continue
        depth = 0
        in_string = False
        escape = False
        for idx in range(start, len(text)):
            ch = text[idx]
            if in_string:
                if escape:
                    escape = False
                elif ch == "\\":
                    escape = True
                elif ch == '"':
                    in_string = False
                continue
            if ch == '"':
                in_string = True
            elif ch == opener:
                depth += 1
            elif ch == closer:
                depth -= 1
                if depth == 0:
                    return text[start:idx + 1]
    return None


def parse_json_loose(text: str) -> Any | None:
    """Parse JSON from noisy LLM text. Returns None when nothing valid is found."""
    if text is None:
        return None
    candidate = strip_code_fences(str(text))
    for attempt in (candidate, find_json_blob(candidate)):
        if not attempt:
            continue
        try:
            return json.loads(attempt)
        except json.JSONDecodeError:
            repaired = re.sub(r",\s*([}\]])", r"\1", attempt)  # trailing commas
            repaired = repaired.replace("\u201c", '"').replace("\u201d", '"')
            try:
                return json.loads(repaired)
            except json.JSONDecodeError:
                continue
    return None


def to_model(model_cls: Type[BaseModel], data: Any) -> tuple[BaseModel | None, str]:
    """Validate data into a pydantic model. Returns (instance | None, error_text)."""
    if data is None:
        return None, "no JSON object found in model output"
    if isinstance(data, list):
        data = {"items": data}
    if not isinstance(data, dict):
        return None, f"expected a JSON object, got {type(data).__name__}"
    try:
        return model_cls.model_validate(data), ""
    except ValidationError as exc:
        try:
            filtered = {k: v for k, v in data.items() if k in model_cls.model_fields}
            return model_cls.model_validate(filtered), ""
        except ValidationError:
            return None, str(exc)[:600]


# ----------------------------------------------------------------------
def _type_hint(annotation: Any, depth: int, max_depth: int) -> str:
    origin = get_origin(annotation)
    args = get_args(annotation)

    if origin is Union:
        non_none = [a for a in args if a is not type(None)]
        return _type_hint(non_none[0], depth, max_depth) if non_none else "string"
    if origin is Literal:
        return " | ".join(f'"{a}"' for a in args)
    if origin in (list, set, tuple):
        inner = _type_hint(args[0], depth + 1, max_depth) if args else "string"
        return f"[{inner}, ...]"
    if origin is dict:
        return '{"key": "value"}'
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        if depth >= max_depth:
            return "{...}"
        return schema_hint(annotation, depth + 1, max_depth)
    if annotation is bool:
        return "true|false"
    if annotation in (int, float):
        return "number"
    return "string"


def schema_hint(model_cls: Type[BaseModel], depth: int = 0, max_depth: int = 3) -> str:
    """Compact, human/LLM-friendly description of the expected JSON shape."""
    pad = "  " * (depth + 1)
    lines = []
    for name, field in model_cls.model_fields.items():
        hint = _type_hint(field.annotation, depth, max_depth)
        desc = f"  // {field.description}" if getattr(field, "description", None) else ""
        lines.append(f'{pad}"{name}": {hint}{desc}')
    return "{\n" + ",\n".join(lines) + "\n" + ("  " * depth) + "}"
