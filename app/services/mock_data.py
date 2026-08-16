"""Deterministic placeholder generation so the product runs with zero API keys."""
from __future__ import annotations

from typing import Any, Literal, Type, Union, get_args, get_origin

from pydantic import BaseModel


def _value_for(annotation: Any, name: str, depth: int) -> Any:
    origin = get_origin(annotation)
    args = get_args(annotation)

    if origin is Union:
        non_none = [a for a in args if a is not type(None)]
        return _value_for(non_none[0], name, depth) if non_none else ""
    if origin is Literal:
        return args[0] if args else ""
    if origin in (list, set, tuple) or annotation is list:
        if depth > 2:
            return []
        inner = args[0] if args else str
        return [_value_for(inner, name, depth + 1) for _ in range(2)]
    if origin is dict or annotation is dict:
        return {"note": f"[mock] {name}"}
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        if depth > 3:
            return {}
        return dummy_instance(annotation, depth + 1)
    if annotation is bool:
        return True
    if annotation is int:
        return 1
    if annotation is float:
        return 1.0
    return f"[mock] {name.replace('_', ' ')}"


def dummy_instance(model_cls: Type[BaseModel], depth: int = 0) -> BaseModel:
    """Build a fully-populated placeholder instance of any pydantic model."""
    values: dict[str, Any] = {}
    for name, field in model_cls.model_fields.items():
        values[name] = _value_for(field.annotation, name, depth)
    return model_cls.model_validate(values)
