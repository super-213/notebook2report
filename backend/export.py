from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

from docx import Document
from docx.enum.text import WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt
from fastapi import HTTPException

from . import config
from .common import file_ext, timestamp

def extract_requirement_text(filename: str, content: bytes) -> str:
    ext = file_ext(filename)
    if ext in {"txt", "md"}:
        return content.decode("utf-8", errors="replace").strip()
    if ext == "docx":
        path = config.DATA_ROOT / f"tmp_{uuid.uuid4().hex}.docx"
        path.write_bytes(content)
        try:
            document = Document(path)
            return "\n".join(paragraph.text for paragraph in document.paragraphs if paragraph.text.strip()).strip()
        finally:
            path.unlink(missing_ok=True)
    if ext == "pdf":
        try:
            from pypdf import PdfReader
        except Exception as exc:
            raise HTTPException(status_code=500, detail="PDF 解析需要安装 pypdf") from exc
        path = config.DATA_ROOT / f"tmp_{uuid.uuid4().hex}.pdf"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        try:
            reader = PdfReader(str(path))
            return "\n".join((page.extract_text() or "").strip() for page in reader.pages).strip()
        finally:
            path.unlink(missing_ok=True)
    raise HTTPException(status_code=400, detail="实验要求仅支持 .txt、.md、.docx、.pdf")


def export_docx(content: str, path: Path, images: list[dict[str, Any]], project: dict[str, Any] | None = None) -> None:
    document = Document()
    configure_document_styles(document)
    project = project or {}
    add_cover_page(document, project)
    add_document_toc_placeholder(document, content)
    in_code = False
    for raw_line in content.splitlines():
        line = raw_line.rstrip()
        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if not line:
            continue
        if in_code:
            paragraph = document.add_paragraph()
            run = paragraph.add_run(line)
            run.font.name = "Consolas"
            set_east_asia_font(run._element, "Consolas")
            run.font.size = Pt(9)
            paragraph.paragraph_format.line_spacing = 1.15
            continue
        if line.startswith("# "):
            document.add_heading(line[2:].strip(), level=0)
        elif line.startswith("## "):
            document.add_heading(line[3:].strip(), level=1)
        elif line.startswith("### "):
            document.add_heading(line[4:].strip(), level=2)
        elif line.startswith("- "):
            document.add_paragraph(line[2:].strip(), style="List Bullet")
        else:
            document.add_paragraph(line)
    if images:
        document.add_heading("图表附件", level=1)
        for index, image in enumerate(images, start=1):
            image_path = Path(image["file_path"])
            if image_path.exists():
                caption = f"图 {index} {image.get('title') or image['file_name']}"
                if image.get("section_title"):
                    caption += f"（关联章节：{image['section_title']}）"
                document.add_paragraph(caption)
                try:
                    document.add_picture(str(image_path), width=Inches(5.8))
                except Exception:
                    document.add_paragraph("图片已保存，但当前 Word 导出无法嵌入该图片。")
                if image.get("description"):
                    document.add_paragraph(image["description"])
    document.save(path)


def configure_document_styles(document: Document) -> None:
    section = document.sections[0]
    section.top_margin = Inches(0.9)
    section.bottom_margin = Inches(0.9)
    section.left_margin = Inches(0.85)
    section.right_margin = Inches(0.85)
    styles = document.styles
    normal = styles["Normal"]
    normal.font.name = "Times New Roman"
    set_east_asia_font(normal._element, "宋体")
    normal.font.size = Pt(11)
    normal.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    normal.paragraph_format.space_after = Pt(6)
    for style_name, font_size in [("Title", 20), ("Heading 1", 16), ("Heading 2", 14), ("Heading 3", 12)]:
        style = styles[style_name]
        style.font.name = "Times New Roman"
        set_east_asia_font(style._element, "黑体")
        style.font.bold = True
        style.font.size = Pt(font_size)


def add_cover_page(document: Document, project: dict[str, Any]) -> None:
    title = project.get("topic") or project.get("project_name") or "Notebook2Report"
    paragraph = document.add_paragraph()
    paragraph.alignment = 1
    run = paragraph.add_run(title)
    run.bold = True
    run.font.name = "Times New Roman"
    run.font.size = Pt(22)
    set_east_asia_font(run._element, "黑体")
    for label, value in [
        ("报告类型", project.get("report_type", "lab_report")),
        ("写作语言", project.get("language", "zh")),
        ("生成时间", timestamp()),
    ]:
        item = document.add_paragraph()
        item.alignment = 1
        item.add_run(f"{label}：{value}")
    document.add_page_break()


def set_east_asia_font(element: Any, font_name: str) -> None:
    try:
        rpr = element.get_or_add_rPr()
    except AttributeError:
        rpr = getattr(element, "rPr", None)
    if rpr is None:
        return
    rfonts = getattr(rpr, "rFonts", None)
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), font_name)


def add_document_toc_placeholder(document: Document, content: str) -> None:
    document.add_heading("目录", level=1)
    for line in content.splitlines():
        if line.startswith("## "):
            document.add_paragraph(line[3:].strip(), style="List Bullet")
        elif line.startswith("### "):
            document.add_paragraph(line[4:].strip(), style="List Bullet 2")
    document.add_page_break()



