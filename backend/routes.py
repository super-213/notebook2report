from __future__ import annotations

import difflib
import json
import shutil
import uuid
from typing import Any

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

from .ai import llm_available, public_model_config
from .common import file_ext, safe_filename, selected_skill, template_for_report_type, timestamp, unique
from .config import MAX_NOTEBOOK_SIZE, MAX_SUPPORTING_FILE_SIZE
from .eda import analyze_csv, build_target_analysis
from .export import export_docx, extract_requirement_text
from .models import (
    AnalysisUpdateRequest,
    EdaTargetRequest,
    EvidenceReviewRequest,
    ImageUpdateRequest,
    ModelConfigRequest,
    OptimizeTextRequest,
    OutlineRequest,
    ProjectCreate,
    ProjectSettingsRequest,
    RegenerateSectionRequest,
    ReportRequest,
    SaveReportRequest,
    SkillRequest,
    SkillUpdateRequest,
)
from .notebook import parse_notebook, refresh_analysis_summary, requirement_keywords
from .reports import (
    build_deliverables,
    build_evidence_trace,
    evidence_review_key,
    explain_image,
    generate_report_deterministic,
    generate_report_with_llm,
    optimize_text_deterministic,
    optimize_text_with_llm,
    regenerate_section_text,
    review_notebook_code,
    run_quality_check,
)
from .storage import (
    current_report,
    ensure_project_id,
    file_record,
    load_project,
    load_version,
    project_dir,
    project_summary,
    public_project,
    read_json,
    replace_section,
    require_analysis,
    save_upload,
    save_version,
    version_dir,
    write_project,
)

router = APIRouter()

def health() -> dict[str, Any]:
    return {"status": "ok", "llm_configured": llm_available(), "data_root": str(DATA_ROOT)}


@router.post("/api/projects")
def create_project(payload: ProjectCreate) -> dict[str, Any]:
    project_id = f"proj_{uuid.uuid4().hex[:12]}"
    now = timestamp()
    project = {
        "project_id": project_id,
        "project_name": payload.project_name.strip() or "机器学习实验报告",
        "report_type": payload.report_type,
        "language": payload.language,
        "style": payload.style,
        "topic": payload.topic,
        "template_markdown": payload.template_markdown or template_for_report_type(payload.report_type),
        "status": "draft",
        "created_at": now,
        "updated_at": now,
        "requirements": "",
        "analysis": None,
        "eda": None,
        "code_review": None,
        "evidence": None,
        "deliverables": None,
        "model_config": {},
        "skills": [],
        "evidence_reviews": {},
        "outline": "",
        "current_version": None,
        "files": [],
        "images": [],
    }
    project_dir(project_id).mkdir(parents=True, exist_ok=True)
    (project_dir(project_id) / "files").mkdir(exist_ok=True)
    (project_dir(project_id) / "exports").mkdir(exist_ok=True)
    write_project(project)
    return public_project(project)


@router.get("/api/projects")
def list_projects() -> dict[str, Any]:
    DATA_ROOT.mkdir(parents=True, exist_ok=True)
    projects = []
    for path in sorted(DATA_ROOT.glob("proj_*/project.json"), reverse=True):
        project = read_json(path)
        projects.append(
            {
                "project_id": project["project_id"],
                "project_name": project.get("project_name"),
                "status": project.get("status"),
                "updated_at": project.get("updated_at"),
                "current_version": project.get("current_version"),
            }
        )
    return {"projects": projects}


@router.get("/api/projects/{project_id}")
def get_project(project_id: str) -> dict[str, Any]:
    return public_project(load_project(project_id))


@router.patch("/api/projects/{project_id}/settings")
def update_project_settings(project_id: str, payload: ProjectSettingsRequest) -> dict[str, Any]:
    project = load_project(project_id)
    project["report_type"] = payload.report_type
    project["language"] = payload.language
    project["style"] = payload.style
    project["topic"] = payload.topic.strip()
    project["template_markdown"] = payload.template_markdown.strip() or template_for_report_type(payload.report_type)
    project["updated_at"] = timestamp()
    write_project(project)
    return public_project(project)


@router.patch("/api/projects/{project_id}/analysis")
def update_analysis(project_id: str, payload: AnalysisUpdateRequest) -> dict[str, Any]:
    project = load_project(project_id)
    analysis = require_analysis(project)
    if payload.cells:
        existing = {cell["cell_id"]: cell for cell in analysis["cells"]}
        for incoming in payload.cells:
            cell_id = incoming.get("cell_id")
            if cell_id not in existing:
                continue
            cell = existing[cell_id]
            if isinstance(incoming.get("tags"), list):
                cell["tags"] = unique(str(tag).strip() for tag in incoming["tags"]) or ["unknown"]
            if isinstance(incoming.get("summary"), str):
                cell["summary"] = incoming["summary"].strip() or cell["summary"]
    if payload.flow:
        incoming_steps = {step.get("step_type"): step for step in payload.flow.get("steps", []) if step.get("step_type")}
        for step in analysis["flow"]["steps"]:
            incoming = incoming_steps.get(step["step_type"])
            if not incoming:
                continue
            for key in ["title", "status", "description"]:
                if isinstance(incoming.get(key), str):
                    step[key] = incoming[key].strip() or step[key]
            if isinstance(incoming.get("evidence_cells"), list):
                step["evidence_cells"] = unique(str(item).strip() for item in incoming["evidence_cells"])
        if isinstance(payload.flow.get("title"), str):
            analysis["flow"]["title"] = payload.flow["title"].strip() or analysis["flow"]["title"]
        analysis["flow"]["detected_step_count"] = len([step for step in analysis["flow"]["steps"] if step.get("status") == "detected"])
    refresh_analysis_summary(analysis)
    project["analysis"] = analysis
    project["updated_at"] = timestamp()
    write_project(project)
    return {"analysis": analysis}


@router.delete("/api/projects/{project_id}")
def delete_project(project_id: str) -> dict[str, Any]:
    ensure_project_id(project_id)
    target = project_dir(project_id)
    if not target.exists():
        raise HTTPException(status_code=404, detail="项目不存在")
    shutil.rmtree(target, ignore_errors=True)
    return {"status": "deleted", "project_id": project_id}


@router.post("/api/projects/{project_id}/files/notebook")
async def upload_notebook(project_id: str, file: UploadFile = File(...)) -> dict[str, Any]:
    project = load_project(project_id)
    if not file.filename or not file.filename.endswith(".ipynb"):
        raise HTTPException(status_code=400, detail="请上传 `.ipynb` 文件")
    content = await file.read()
    if len(content) > MAX_NOTEBOOK_SIZE:
        raise HTTPException(status_code=400, detail="当前版本最大支持 20MB Notebook")
    saved = save_upload(project_id, file.filename, content)
    analysis = parse_notebook(content.decode("utf-8", errors="replace"), {"name": file.filename, "size": len(content)})
    project["analysis"] = analysis
    project["status"] = "parsed"
    project["updated_at"] = timestamp()
    project["files"].append(file_record(file.filename, "ipynb", len(content), saved))
    write_project(project)
    return {"analysis": analysis, "project": project_summary(project)}


@router.post("/api/projects/{project_id}/files/requirements")
async def upload_requirements(
    project_id: str,
    file: UploadFile | None = File(default=None),
    text: str = Form(default=""),
) -> dict[str, Any]:
    project = load_project(project_id)
    extracted = text.strip()
    if file and file.filename:
        content = await file.read()
        if len(content) > MAX_SUPPORTING_FILE_SIZE:
            raise HTTPException(status_code=400, detail="实验要求文档最大支持 25MB")
        saved = save_upload(project_id, file.filename, content)
        extracted = extract_requirement_text(file.filename, content)
        project["files"].append(file_record(file.filename, file_ext(file.filename), len(content), saved))
    project["requirements"] = extracted
    project["updated_at"] = timestamp()
    write_project(project)
    return {"requirements": extracted, "keywords": requirement_keywords(extracted)}


@router.post("/api/projects/{project_id}/files/images")
async def upload_images(project_id: str, files: list[UploadFile] = File(...)) -> dict[str, Any]:
    project = load_project(project_id)
    results = []
    for file in files:
        if not file.filename or file_ext(file.filename) not in {"png", "jpg", "jpeg"}:
            raise HTTPException(status_code=400, detail="图片仅支持 .png、.jpg、.jpeg")
        content = await file.read()
        if len(content) > MAX_SUPPORTING_FILE_SIZE:
            raise HTTPException(status_code=400, detail=f"{file.filename} 超过 25MB")
        saved = save_upload(project_id, file.filename, content)
        explanation = explain_image(file.filename, content, project)
        image = {
            "image_id": f"img_{uuid.uuid4().hex[:10]}",
            "file_name": file.filename,
            "file_path": str(saved),
            "status": explanation["status"],
            "title": explanation.get("title", ""),
            "description": explanation.get("description", ""),
            "section_title": "",
            "reason": explanation.get("reason", ""),
        }
        project["images"].append(image)
        project["files"].append(file_record(file.filename, file_ext(file.filename), len(content), saved))
        results.append(image)
    project["updated_at"] = timestamp()
    write_project(project)
    return {"images": results}


@router.patch("/api/projects/{project_id}/images/{image_id}")
def update_image(project_id: str, image_id: str, payload: ImageUpdateRequest) -> dict[str, Any]:
    project = load_project(project_id)
    for image in project.get("images", []):
        if image.get("image_id") == image_id:
            image["title"] = payload.title.strip() or image.get("title") or image.get("file_name")
            image["description"] = payload.description.strip()
            image["section_title"] = payload.section_title.strip()
            project["updated_at"] = timestamp()
            write_project(project)
            return {"image": image}
    raise HTTPException(status_code=404, detail="图片不存在")


@router.post("/api/projects/{project_id}/files/csv")
async def upload_csv_for_eda(project_id: str, file: UploadFile = File(...)) -> dict[str, Any]:
    project = load_project(project_id)
    if not file.filename or file_ext(file.filename) != "csv":
        raise HTTPException(status_code=400, detail="CSV EDA 仅支持 `.csv` 文件")
    content = await file.read()
    if len(content) > MAX_SUPPORTING_FILE_SIZE:
        raise HTTPException(status_code=400, detail="CSV 文件最大支持 25MB")
    saved = save_upload(project_id, file.filename, content)
    text = content.decode("utf-8-sig", errors="replace")
    eda = analyze_csv(file.filename, text)
    project["eda"] = eda
    project["files"].append(file_record(file.filename, "csv", len(content), saved))
    project["updated_at"] = timestamp()
    write_project(project)
    return {"eda": eda}


@router.patch("/api/projects/{project_id}/eda/target")
def update_eda_target(project_id: str, payload: EdaTargetRequest) -> dict[str, Any]:
    project = load_project(project_id)
    eda = project.get("eda")
    if not eda:
        raise HTTPException(status_code=400, detail="请先上传 CSV 并完成 EDA")
    target = payload.target_column.strip()
    if target and target not in [column["name"] for column in eda.get("columns", [])]:
        raise HTTPException(status_code=400, detail="目标字段不存在")
    eda["target_column"] = target
    eda["target_analysis"] = build_target_analysis(eda, target) if target else None
    project["eda"] = eda
    project["updated_at"] = timestamp()
    write_project(project)
    return {"eda": eda}


@router.post("/api/projects/{project_id}/outline")
def generate_outline_endpoint(project_id: str, payload: OutlineRequest) -> dict[str, Any]:
    project = load_project(project_id)
    analysis = require_analysis(project)
    template = payload.template_markdown or project.get("template_markdown") or template_for_report_type(project.get("report_type", "lab_report"))
    title = project.get("topic") or analysis["flow"]["title"] or project["project_name"]
    outline = template.replace("{title}", title)
    project["outline"] = outline
    project["template_markdown"] = template
    project["updated_at"] = timestamp()
    write_project(project)
    return {"outline": outline}


@router.post("/api/projects/{project_id}/report")
def generate_report_endpoint(project_id: str, payload: ReportRequest) -> dict[str, Any]:
    project = load_project(project_id)
    analysis = require_analysis(project)
    content = ""
    if payload.use_llm and llm_available(project):
        content = generate_report_with_llm(project, analysis, payload.outline)
    if not content:
        content = generate_report_deterministic(project, analysis, payload.outline)
    version = save_version(project, content, "生成报告")
    project["outline"] = payload.outline
    project["status"] = "reported"
    write_project(project)
    return {"content_markdown": content, "version": version}


@router.post("/api/projects/{project_id}/report/save")
def save_report_endpoint(project_id: str, payload: SaveReportRequest) -> dict[str, Any]:
    project = load_project(project_id)
    version = save_version(project, payload.content_markdown, payload.message)
    write_project(project)
    return {"version": version}


@router.post("/api/projects/{project_id}/sections/regenerate")
def regenerate_section(project_id: str, payload: RegenerateSectionRequest) -> dict[str, Any]:
    project = load_project(project_id)
    analysis = require_analysis(project)
    current = current_report(project)
    if not current:
        raise HTTPException(status_code=400, detail="尚未生成报告")
    replacement = regenerate_section_text(project, analysis, payload)
    updated = replace_section(current, payload.section_title, replacement)
    version = save_version(project, updated, f"重新生成章节：{payload.section_title}")
    write_project(project)
    return {"content_markdown": updated, "new_section": replacement, "version": version}


@router.get("/api/projects/{project_id}/versions")
def list_versions(project_id: str) -> dict[str, Any]:
    load_project(project_id)
    versions = [read_json(path) for path in sorted(version_dir(project_id).glob("v*.json"))]
    return {"versions": versions}


@router.post("/api/projects/{project_id}/versions/{version_id}/restore")
def restore_version(project_id: str, version_id: str) -> dict[str, Any]:
    project = load_project(project_id)
    version = load_version(project_id, version_id)
    restored = save_version(project, version["content_markdown"], f"恢复版本 {version_id}")
    write_project(project)
    return {"version": restored, "content_markdown": version["content_markdown"]}


@router.get("/api/projects/{project_id}/versions/{base_id}/compare/{head_id}")
def compare_versions(project_id: str, base_id: str, head_id: str) -> dict[str, Any]:
    load_project(project_id)
    base = load_version(project_id, base_id)
    head = load_version(project_id, head_id)
    diff = "\n".join(
        difflib.unified_diff(
            base["content_markdown"].splitlines(),
            head["content_markdown"].splitlines(),
            fromfile=base_id,
            tofile=head_id,
            lineterm="",
        )
    )
    return {"base": base_id, "head": head_id, "diff": diff}


@router.get("/api/projects/{project_id}/quality")
def quality(project_id: str) -> dict[str, Any]:
    project = load_project(project_id)
    analysis = require_analysis(project)
    report = current_report(project)
    return {"issues": run_quality_check(report, analysis, project.get("requirements", ""))}


@router.get("/api/projects/{project_id}/evidence")
def evidence(project_id: str) -> dict[str, Any]:
    project = load_project(project_id)
    analysis = require_analysis(project)
    report = current_report(project)
    result = build_evidence_trace(report, analysis, project)
    project["evidence"] = result
    project["updated_at"] = timestamp()
    write_project(project)
    return result


@router.patch("/api/projects/{project_id}/evidence/review")
def update_evidence_review(project_id: str, payload: EvidenceReviewRequest) -> dict[str, Any]:
    project = load_project(project_id)
    key = evidence_review_key(payload.section_title, payload.paragraph_id)
    project.setdefault("evidence_reviews", {})[key] = {
        "section_title": payload.section_title,
        "paragraph_id": payload.paragraph_id,
        "status": payload.status,
        "note": payload.note.strip(),
        "updated_at": timestamp(),
    }
    project["updated_at"] = timestamp()
    write_project(project)
    return {"review": project["evidence_reviews"][key], "reviews": project["evidence_reviews"]}


@router.get("/api/projects/{project_id}/code-review")
def code_review(project_id: str) -> dict[str, Any]:
    project = load_project(project_id)
    analysis = require_analysis(project)
    result = review_notebook_code(analysis)
    project["code_review"] = result
    project["updated_at"] = timestamp()
    write_project(project)
    return result


@router.get("/api/projects/{project_id}/deliverables")
def deliverables(project_id: str) -> dict[str, Any]:
    project = load_project(project_id)
    analysis = require_analysis(project)
    result = build_deliverables(project, analysis)
    project["deliverables"] = result
    project["updated_at"] = timestamp()
    write_project(project)
    return result


@router.patch("/api/projects/{project_id}/model-config")
def update_model_config(project_id: str, payload: ModelConfigRequest) -> dict[str, Any]:
    project = load_project(project_id)
    current = project.get("model_config") or {}
    config = {
        "base_url": payload.base_url.strip(),
        "text_model": payload.text_model.strip() or "gpt-4.1-mini",
        "vision_model": payload.vision_model.strip() or payload.text_model.strip() or "gpt-4.1-mini",
    }
    if payload.api_key.strip():
        config["api_key"] = payload.api_key.strip()
    elif current.get("api_key"):
        config["api_key"] = current["api_key"]
    project["model_config"] = config
    project["updated_at"] = timestamp()
    write_project(project)
    return {"model_config": public_model_config(config)}


@router.get("/api/projects/{project_id}/model-config")
def get_model_config(project_id: str) -> dict[str, Any]:
    project = load_project(project_id)
    return {"model_config": public_model_config(project.get("model_config") or {})}


@router.post("/api/projects/{project_id}/model-config/check")
def check_model_config(project_id: str) -> dict[str, Any]:
    project = load_project(project_id)
    config = public_model_config(project.get("model_config") or {})
    checks = []
    checks.append({"name": "API Key", "status": "ok" if config["api_key_configured"] else "missing", "message": "已配置" if config["api_key_configured"] else "未配置 API Key，将使用保守模板"})
    checks.append({"name": "文本模型", "status": "ok" if config["text_model"] else "missing", "message": config["text_model"] or "未设置"})
    checks.append({"name": "视觉模型", "status": "ok" if config["vision_model"] else "missing", "message": config["vision_model"] or "未设置"})
    checks.append({"name": "兼容端点", "status": "ok" if config["base_url"] else "default", "message": config["base_url"] or "使用 OpenAI 默认端点或环境变量"})
    return {"model_config": config, "checks": checks, "ready": config["api_key_configured"] and bool(config["text_model"])}


@router.post("/api/projects/{project_id}/skills")
def upsert_skill(project_id: str, payload: SkillRequest) -> dict[str, Any]:
    project = load_project(project_id)
    if not payload.content.strip():
        raise HTTPException(status_code=400, detail="Skill 内容不能为空")
    skill = {
        "skill_id": f"skill_{uuid.uuid4().hex[:10]}",
        "name": payload.name.strip() or "课程报告规范",
        "content": payload.content.strip(),
        "active": payload.active,
        "updated_at": timestamp(),
    }
    project.setdefault("skills", []).append(skill)
    project["updated_at"] = timestamp()
    write_project(project)
    return {"skill": skill, "skills": project["skills"]}


@router.patch("/api/projects/{project_id}/skills/{skill_id}")
def update_skill(project_id: str, skill_id: str, payload: SkillUpdateRequest) -> dict[str, Any]:
    project = load_project(project_id)
    for skill in project.get("skills", []):
        if skill.get("skill_id") == skill_id:
            if payload.name.strip():
                skill["name"] = payload.name.strip()
            if payload.content.strip():
                skill["content"] = payload.content.strip()
            if payload.active is not None:
                if payload.active:
                    for other in project.get("skills", []):
                        other["active"] = False
                skill["active"] = payload.active
            skill["updated_at"] = timestamp()
            project["updated_at"] = timestamp()
            write_project(project)
            return {"skill": skill, "skills": project["skills"]}
    raise HTTPException(status_code=404, detail="Skill 不存在")


@router.delete("/api/projects/{project_id}/skills/{skill_id}")
def delete_skill(project_id: str, skill_id: str) -> dict[str, Any]:
    project = load_project(project_id)
    before = len(project.get("skills", []))
    project["skills"] = [skill for skill in project.get("skills", []) if skill.get("skill_id") != skill_id]
    if len(project["skills"]) == before:
        raise HTTPException(status_code=404, detail="Skill 不存在")
    project["updated_at"] = timestamp()
    write_project(project)
    return {"status": "deleted", "skills": project["skills"]}


@router.post("/api/projects/{project_id}/text/optimize")
def optimize_text(project_id: str, payload: OptimizeTextRequest) -> dict[str, Any]:
    project = load_project(project_id)
    if not payload.selected_text.strip():
        raise HTTPException(status_code=400, detail="请先选择需要优化的文本")
    optimized = ""
    if llm_available(project):
        optimized = optimize_text_with_llm(project, payload)
    if not optimized:
        optimized = optimize_text_deterministic(project, payload)
    return {"optimized_text": optimized, "instruction": payload.instruction, "skill_used": selected_skill(project, payload.skill_id)}


@router.get("/api/projects/{project_id}/export")
def export_report(project_id: str, format: str = "md") -> FileResponse:
    project = load_project(project_id)
    content = current_report(project)
    if not content:
        raise HTTPException(status_code=400, detail="尚未生成报告")
    export_dir = project_dir(project_id) / "exports"
    export_dir.mkdir(exist_ok=True)
    base_name = safe_filename(project.get("project_name") or "notebook2report")
    if format == "md":
        path = export_dir / f"{base_name}.md"
        path.write_text(content, encoding="utf-8")
        return FileResponse(path, filename=path.name, media_type="text/markdown")
    if format == "docx":
        path = export_dir / f"{base_name}.docx"
        export_docx(content, path, project.get("images", []), project)
        return FileResponse(path, filename=path.name, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    raise HTTPException(status_code=400, detail="导出格式仅支持 md 或 docx")
