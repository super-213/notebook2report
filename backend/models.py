from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

class ProjectCreate(BaseModel):
    project_name: str = Field(default="机器学习实验报告")
    report_type: str = Field(default="lab_report")
    language: str = Field(default="zh")
    style: str = Field(default="academic")
    topic: str = Field(default="")
    template_markdown: str = Field(default="")


class OutlineRequest(BaseModel):
    template_markdown: str = Field(default="")


class ReportRequest(BaseModel):
    outline: str
    use_llm: bool = True


class SaveReportRequest(BaseModel):
    content_markdown: str
    message: str = Field(default="手动保存")


class RegenerateSectionRequest(BaseModel):
    section_title: str
    instruction: str = ""
    style: str = "academic"


class ProjectSettingsRequest(BaseModel):
    report_type: str = "lab_report"
    language: str = "zh"
    style: str = "academic"
    topic: str = ""
    template_markdown: str = ""


class AnalysisUpdateRequest(BaseModel):
    cells: list[dict[str, Any]] = Field(default_factory=list)
    flow: dict[str, Any] = Field(default_factory=dict)


class ImageUpdateRequest(BaseModel):
    title: str = ""
    description: str = ""
    section_title: str = ""


class ModelConfigRequest(BaseModel):
    base_url: str = ""
    api_key: str = ""
    text_model: str = "gpt-4.1-mini"
    vision_model: str = "gpt-4.1-mini"


class SkillRequest(BaseModel):
    name: str = "课程报告规范"
    content: str = ""
    active: bool = True


class SkillUpdateRequest(BaseModel):
    name: str = ""
    content: str = ""
    active: bool | None = None


class OptimizeTextRequest(BaseModel):
    selected_text: str
    instruction: str
    style: str = "academic"
    skill_id: str = ""


class EdaTargetRequest(BaseModel):
    target_column: str = ""


class EvidenceReviewRequest(BaseModel):
    section_title: str
    paragraph_id: str = ""
    status: str = "reviewed"
    note: str = ""


