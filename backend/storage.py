from __future__ import annotations

import json
import re
import uuid
from pathlib import Path
from typing import Any

from fastapi import HTTPException

from . import config
from .ai import public_model_config
from .common import safe_filename, timestamp


def save_version(project: dict[str, Any], content: str, message: str) -> dict[str, Any]:
    versions = sorted(version_dir(project["project_id"]).glob("v*.json"))
    next_number = len(versions) + 1
    version_id = f"v{next_number:04d}"
    parent = project.get("current_version")
    version = {
        "version_id": version_id,
        "parent_version": parent,
        "message": message,
        "content_markdown": content,
        "created_at": timestamp(),
    }
    version_dir(project["project_id"]).mkdir(parents=True, exist_ok=True)
    write_json(version_dir(project["project_id"]) / f"{version_id}.json", version)
    project["current_version"] = version_id
    project["updated_at"] = timestamp()
    return version


def current_report(project: dict[str, Any]) -> str:
    version_id = project.get("current_version")
    if not version_id:
        return ""
    return load_version(project["project_id"], version_id)["content_markdown"]


def replace_section(content: str, section_title: str, replacement: str) -> str:
    lines = content.splitlines()
    start = None
    for index, line in enumerate(lines):
        if line.lstrip("# ").strip() == section_title.strip():
            start = index
            break
    if start is None:
        return content.rstrip() + "\n\n" + replacement.strip() + "\n"
    level = len(lines[start]) - len(lines[start].lstrip("#"))
    end = len(lines)
    for index in range(start + 1, len(lines)):
        line = lines[index]
        if line.startswith("#") and len(line) - len(line.lstrip("#")) <= level:
            end = index
            break
    return "\n".join(lines[:start] + replacement.strip().splitlines() + lines[end:])


def load_version(project_id: str, version_id: str) -> dict[str, Any]:
    ensure_project_id(project_id)
    if not re.fullmatch(r"v\d{4}", version_id):
        raise HTTPException(status_code=400, detail="版本号格式错误")
    path = version_dir(project_id) / f"{version_id}.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="版本不存在")
    return read_json(path)


def load_project(project_id: str) -> dict[str, Any]:
    ensure_project_id(project_id)
    path = project_dir(project_id) / "project.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="项目不存在")
    project = read_json(path)
    project.setdefault("requirements", "")
    project.setdefault("analysis", None)
    project.setdefault("eda", None)
    project.setdefault("code_review", None)
    project.setdefault("evidence", None)
    project.setdefault("deliverables", None)
    project.setdefault("model_config", {})
    project.setdefault("skills", [])
    project.setdefault("evidence_reviews", {})
    project.setdefault("outline", "")
    project.setdefault("current_version", None)
    project.setdefault("files", [])
    project.setdefault("images", [])
    return project


def write_project(project: dict[str, Any]) -> None:
    project["updated_at"] = project.get("updated_at") or timestamp()
    write_json(project_dir(project["project_id"]) / "project.json", project)


def require_analysis(project: dict[str, Any]) -> dict[str, Any]:
    if not project.get("analysis"):
        raise HTTPException(status_code=400, detail="请先上传并解析 Notebook")
    return project["analysis"]


def save_upload(project_id: str, filename: str, content: bytes) -> Path:
    folder = project_dir(project_id) / "files"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{uuid.uuid4().hex[:8]}_{safe_filename(filename)}"
    path.write_bytes(content)
    return path


def file_record(filename: str, ext: str, size: int, path: Path) -> dict[str, Any]:
    return {
        "file_id": f"file_{uuid.uuid4().hex[:10]}",
        "file_name": filename,
        "file_type": ext,
        "file_size": size,
        "storage_path": str(path),
        "created_at": timestamp(),
    }


def project_summary(project: dict[str, Any]) -> dict[str, Any]:
    return {key: project.get(key) for key in ["project_id", "project_name", "status", "updated_at", "current_version"]}


def public_project(project: dict[str, Any]) -> dict[str, Any]:
    data = json.loads(json.dumps(project, ensure_ascii=False))
    data["model_config"] = public_model_config(data.get("model_config") or {})
    return data


def project_dir(project_id: str) -> Path:
    return config.DATA_ROOT / project_id


def version_dir(project_id: str) -> Path:
    return project_dir(project_id) / "versions"


def ensure_project_id(project_id: str) -> None:
    if not re.fullmatch(r"proj_[a-f0-9]{12}", project_id):
        raise HTTPException(status_code=400, detail="项目 ID 格式错误")


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
