from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

from .config import DEFAULT_TEMPLATE, REPORT_TEMPLATES


def timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def file_ext(filename: str) -> str:
    return filename.rsplit(".", 1)[-1].lower() if "." in filename else ""


def template_for_report_type(report_type: str) -> str:
    return REPORT_TEMPLATES.get(report_type, DEFAULT_TEMPLATE)


def active_skill(project: dict[str, Any]) -> dict[str, Any] | None:
    for skill in reversed(project.get("skills", [])):
        if skill.get("active"):
            return skill
    return None


def selected_skill(project: dict[str, Any], skill_id: str) -> dict[str, Any] | None:
    for skill in project.get("skills", []):
        if skill.get("skill_id") == skill_id:
            return skill
    return None


def safe_filename(name: str) -> str:
    return re.sub(r'[\\/:*?"<>|]+', "-", name).strip() or "notebook2report"


def unique(items: Any) -> list[Any]:
    result = []
    for item in items:
        if item and item not in result:
            result.append(item)
    return result


def truncate(value: str, length: int) -> str:
    text = re.sub(r"\s+", " ", str(value)).strip()
    return text[:length] + "..." if len(text) > length else text


def to_float(value: str) -> float | None:
    if value is None:
        return None
    text = str(value).strip().replace(",", "")
    if text in {"", "-", "NA", "N/A", "nan", "None"}:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def join_cn(items: list[Any]) -> str:
    values = [str(item) for item in items if item]
    if not values:
        return ""
    return "、".join(values)
