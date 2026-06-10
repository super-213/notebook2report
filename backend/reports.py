from __future__ import annotations

import base64
import json
import os
import re
from typing import Any

from .ai import openai_client
from .common import active_skill, join_cn, selected_skill, truncate, unique
from .config import METRIC_PATTERNS, MODEL_PATTERNS, TAG_LABELS
from .models import OptimizeTextRequest, RegenerateSectionRequest
from .notebook import extract_libraries, extract_named_patterns, first_heading, requirement_keywords, step_text

def generate_report_deterministic(project: dict[str, Any], analysis: dict[str, Any], outline: str) -> str:
    if project.get("language") == "en":
        return generate_report_english(project, analysis, outline)
    report_type = project.get("report_type", "lab_report")
    if report_type == "course_paper":
        return generate_course_paper_report(project, analysis, outline)
    if report_type == "project_summary":
        return generate_project_summary_report(project, analysis, outline)
    if report_type == "defense_script":
        return generate_defense_script(project, analysis, outline)
    summary = analysis["summary"]
    flow = {step["step_type"]: step for step in analysis["flow"]["steps"]}
    title = first_heading(outline) or project.get("topic") or analysis["flow"]["title"]
    image_lines = image_report_lines(project.get("images", []))
    requirements = project.get("requirements", "")
    requirement_text = f"结合实验要求，报告需覆盖：{join_cn(requirement_keywords(requirements)[:8])}。" if requirements else "未上传实验要求，实验目的需由用户结合课程说明进一步确认。"
    return "\n".join(
        [
            f"# {title}",
            "",
            "## 一、实验目的",
            f"本报告基于用户上传的 Notebook、可信输出结果和实验要求整理实验过程。{requirement_text}原理性介绍可以补充通用方法背景，但所有数据、指标和结果结论均以 Notebook 中的代码与输出为依据。",
            "",
            "## 二、实验环境",
            f"Notebook 共包含 {summary['cellCount']} 个单元，其中代码单元 {summary['codeCellCount']} 个，Markdown 单元 {summary['markdownCellCount']} 个。",
            f"检测到的主要依赖包括：{join_cn(summary['libraries'])}。" if summary["libraries"] else "未检测到明确 import 语句，建议补充 Python 版本、运行环境和主要依赖。",
            "",
            "## 三、实验内容",
            f"从 Notebook 流程看，本次实验覆盖 {join_cn([TAG_LABELS[tag] for tag in summary['detectedModules']]) or '少量可识别步骤'}。",
            "报告不会编造 Notebook 中不存在的数据来源、模型、指标数值或实验结论；缺失信息以补充建议形式保留。",
            "",
            "## 四、数据集说明",
            f"Notebook 中检测到的数据读取对象包括：{join_cn(summary['datasets'])}。{flow['data_loading']['description']}" if summary["datasets"] else "未检测到明确数据文件名或数据来源。建议补充数据集来源、样本规模、字段含义和目标变量。",
            csv_eda_text(project.get("eda")),
            "",
            "## 五、实验原理与方法",
            method_text(summary, flow),
            "",
            "## 六、实验步骤",
            "",
            "### 6.1 数据读取",
            step_text(flow["data_loading"], "实验首先读取原始数据，并为后续清洗、分析或建模提供输入。"),
            "",
            "### 6.2 数据预处理",
            step_text(flow["data_cleaning"], "预处理阶段用于处理缺失值、重复样本、字段类型或异常记录。"),
            "",
            "### 6.3 探索性数据分析",
            step_text(flow["eda"], "探索性分析用于理解变量分布、类别占比、相关关系或分组差异。"),
            "",
            "### 6.4 特征工程",
            step_text(flow["feature_engineering"], "特征工程通常包括编码、标准化、特征构造或训练测试集划分。"),
            "",
            "### 6.5 模型构建",
            step_text(flow["modeling"], f"检测到的模型或算法包括：{join_cn(summary['models'])}。" if summary["models"] else "未检测到明确模型类名。"),
            "",
            "### 6.6 模型训练",
            step_text(flow["training"], "训练阶段使用已有数据拟合模型参数。"),
            "",
            "### 6.7 模型评估",
            step_text(flow["evaluation"], f"检测到的评价指标包括：{join_cn(summary['metrics'])}。" if summary["metrics"] else "未检测到明确评价指标。"),
            "",
            "## 七、实验结果与分析",
            results_text(summary, flow, analysis),
            *image_lines,
            "",
            "## 八、实验总结与不足",
            "本次报告完成了 Notebook 实验过程的结构化整理，并保留了主要证据单元。当前结论应以 Notebook 已有输出为准；若后续补充新的运行结果、图表或实验要求，应重新生成相关章节并进行版本对比。",
        ]
    )


def generate_report_english(project: dict[str, Any], analysis: dict[str, Any], outline: str) -> str:
    summary = analysis["summary"]
    flow = {step["step_type"]: step for step in analysis["flow"]["steps"]}
    title = first_heading(outline) or project.get("topic") or analysis["flow"]["title"]
    datasets = ", ".join(summary["datasets"]) or "not detected"
    models = ", ".join(summary["models"]) or "not detected"
    metrics = ", ".join(summary["metrics"]) or "not detected"
    return "\n".join(
        [
            f"# {title}",
            "",
            "## 1. Objective",
            "This draft is generated from the uploaded Notebook, trusted outputs, and user-provided requirements. It may add general method background, but it must not invent datasets, metric values, or experimental conclusions that are absent from the source materials.",
            "",
            "## 2. Environment",
            f"The Notebook contains {summary['cellCount']} cells, including {summary['codeCellCount']} code cells and {summary['markdownCellCount']} Markdown cells.",
            f"Detected libraries: {', '.join(summary['libraries'])}." if summary["libraries"] else "No explicit import statements were detected; add the Python version and main dependencies manually.",
            "",
            "## 3. Dataset",
            f"Detected dataset files: {datasets}.",
            csv_eda_text_en(project.get("eda")),
            "",
            "## 4. Method",
            f"Detected models or methods: {models}. Evidence cells: {', '.join(flow['modeling']['evidence_cells']) or 'none'}.",
            "",
            "## 5. Experiment Steps",
            f"Data loading: {flow['data_loading']['description']}",
            f"Preprocessing: {flow['data_cleaning']['description']}",
            f"Modeling and training: {flow['modeling']['description']} {flow['training']['description']}",
            f"Evaluation: detected metrics include {metrics}.",
            "",
            "## 6. Results and Discussion",
            results_text_en(summary, flow, analysis),
            "",
            "## 7. Limitations and Next Steps",
            "Review the generated text against the Notebook outputs before submission. Missing steps are intentionally described as items to confirm rather than fabricated results.",
        ]
    )


def generate_course_paper_report(project: dict[str, Any], analysis: dict[str, Any], outline: str) -> str:
    summary = analysis["summary"]
    title = first_heading(outline) or project.get("topic") or analysis["flow"]["title"]
    keywords = unique(summary["models"] + summary["datasets"] + ["Notebook", "实验分析"])[:4]
    return "\n".join(
        [
            f"# {title}",
            "",
            "## 摘要",
            f"本文基于上传的 Notebook 对实验过程进行整理。Notebook 包含 {summary['codeCellCount']} 个代码单元和 {summary['markdownCellCount']} 个 Markdown 单元，主要流程包括 {join_cn([TAG_LABELS[tag] for tag in summary['detectedModules']]) or '待确认流程'}。本文只引用 Notebook 和用户材料中可追溯的信息，不编造实验结果。",
            skill_report_note(project),
            "",
            "## 关键词",
            join_cn(keywords) or "Notebook、数据分析、实验报告",
            "",
            "## 一、引言",
            requirement_context(project),
            "",
            "## 二、相关技术与方法",
            method_text(summary, {step["step_type"]: step for step in analysis["flow"]["steps"]}),
            "",
            "## 三、数据来源与预处理",
            dataset_section_text(project, analysis),
            "",
            "## 四、实验设计",
            flow_design_text(analysis),
            "",
            "## 五、实验结果与分析",
            results_text(summary, {step["step_type"]: step for step in analysis["flow"]["steps"]}, analysis),
            *image_report_lines(project.get("images", [])),
            "",
            "## 六、结论与展望",
            "本文完成了对 Notebook 实验流程的结构化整理。后续需要结合课程要求复核数据来源、指标数值、图表解释和关键结论。",
        ]
    )


def generate_project_summary_report(project: dict[str, Any], analysis: dict[str, Any], outline: str) -> str:
    summary = analysis["summary"]
    title = first_heading(outline) or project.get("topic") or analysis["flow"]["title"]
    return "\n".join(
        [
            f"# {title}",
            "",
            "## 一、项目背景",
            requirement_context(project),
            skill_report_note(project),
            "",
            "## 二、数据说明",
            dataset_section_text(project, analysis),
            "",
            "## 三、分析目标",
            "本项目目标需要围绕用户上传材料进一步确认；当前报告仅依据 Notebook 中出现的数据读取、处理、建模和评估流程进行整理。",
            "",
            "## 四、分析流程",
            flow_design_text(analysis),
            "",
            "## 五、核心发现",
            "核心发现必须来自 Notebook 输出、图表或用户补充说明。未检测到明确输出时，本节保留为待补充内容。",
            "",
            "## 六、模型与方法",
            method_text(summary, {step["step_type"]: step for step in analysis["flow"]["steps"]}),
            "",
            "## 七、结果解释",
            results_text(summary, {step["step_type"]: step for step in analysis["flow"]["steps"]}, analysis),
            *image_report_lines(project.get("images", [])),
            "",
            "## 八、项目总结",
            "项目总结应突出可复现流程、数据处理依据、评价指标和下一步改进方向，避免加入 Notebook 未支撑的业务结论。",
        ]
    )


def generate_defense_script(project: dict[str, Any], analysis: dict[str, Any], outline: str) -> str:
    summary = analysis["summary"]
    title = first_heading(outline) or project.get("topic") or analysis["flow"]["title"]
    return "\n".join(
        [
            f"# {title}",
            "",
            "## 一、开场介绍",
            f"各位老师好，本次展示围绕“{title}”展开，内容来自我上传的 Notebook、实验要求和已有输出。",
            skill_report_note(project),
            "",
            "## 二、任务背景",
            requirement_context(project),
            "",
            "## 三、数据与方法",
            dataset_section_text(project, analysis),
            method_text(summary, {step["step_type"]: step for step in analysis["flow"]["steps"]}),
            "",
            "## 四、实验流程",
            flow_design_text(analysis),
            "",
            "## 五、结果展示",
            results_text(summary, {step["step_type"]: step for step in analysis["flow"]["steps"]}, analysis),
            *image_report_lines(project.get("images", [])),
            "",
            "## 六、亮点与不足",
            "亮点包括流程可追溯、报告内容基于 Notebook 证据；不足包括未自动执行代码，部分结论仍需结合原始输出人工复核。",
            "",
            "## 七、答辩问答准备",
            "- 数据来源和字段含义是什么？\n- 为什么选择当前模型或分析方法？\n- 评价指标是否足以支撑结论？\n- 如何进一步改进实验？",
        ]
    )


def dataset_section_text(project: dict[str, Any], analysis: dict[str, Any]) -> str:
    summary = analysis["summary"]
    flow = {step["step_type"]: step for step in analysis["flow"]["steps"]}
    base = f"Notebook 中检测到的数据读取对象包括：{join_cn(summary['datasets'])}。{flow['data_loading']['description']}" if summary["datasets"] else "未检测到明确数据文件名或数据来源，建议补充数据集来源、样本规模、字段含义和目标变量。"
    return base + csv_eda_text(project.get("eda"))


def flow_design_text(analysis: dict[str, Any]) -> str:
    detected = [f"{step['title']}（证据：{join_cn(step['evidence_cells']) or '待确认'}）" for step in analysis["flow"]["steps"] if step["status"] == "detected"]
    missing = [step["title"] for step in analysis["flow"]["steps"] if step["status"] == "missing"]
    text = f"已识别流程包括：{join_cn(detected) or '暂无明确流程'}。"
    if missing:
        text += f" 未检测到：{join_cn(missing)}，报告中应保持提示性表达。"
    return text


def requirement_context(project: dict[str, Any]) -> str:
    requirements = project.get("requirements", "")
    if requirements:
        return f"结合实验要求，需覆盖：{join_cn(requirement_keywords(requirements)[:8])}。"
    return "未上传实验要求，背景和目标需要用户结合课程任务进一步确认。"


def skill_report_note(project: dict[str, Any]) -> str:
    skill = active_skill(project)
    if not skill:
        return ""
    return f"本文表达需遵循项目 Skill“{skill['name']}”中的写作规范。"


def method_text(summary: dict[str, Any], flow: dict[str, Any]) -> str:
    if summary["models"]:
        return f"代码中检测到 {join_cn(summary['models'])}。本节可以补充这些模型或算法的通用原理、适用场景、输入输出和评价方式，但不扩展到 Notebook 未出现的实验结果。{flow['modeling']['description']}"
    return "Notebook 中未检测到明确模型类名。若本实验是分析型任务，本节可介绍数据处理、统计分析或可视化方法；若包含建模任务，请补充模型选择、参数设置和选择原因。"


def results_text(summary: dict[str, Any], flow: dict[str, Any], analysis: dict[str, Any]) -> str:
    output_hints = [item for cell in analysis["cells"] for item in cell.get("outputs_summary", []) if item]
    lines = []
    if flow["visualization"]["status"] == "detected":
        lines.append(flow["visualization"]["description"])
    else:
        lines.append("未检测到明确可视化代码；如报告需要图表分析，应上传图表图片或补充变量说明。")
    if summary["metrics"]:
        lines.append(f"Notebook 中检测到 {join_cn(summary['metrics'])} 等评价指标。具体数值必须引用 Notebook 可信输出，不应在报告中自行编造。")
    else:
        lines.append("未检测到可验证的指标名称或指标数值，因此不生成准确率、误差或排名结论。")
    if output_hints:
        lines.append(f"可信 Notebook 输出摘要包括：{join_cn(output_hints[:6])}。")
    return "".join(lines)


def results_text_en(summary: dict[str, Any], flow: dict[str, Any], analysis: dict[str, Any]) -> str:
    output_hints = [item for cell in analysis["cells"] for item in cell.get("outputs_summary", []) if item]
    lines = []
    if flow["visualization"]["status"] == "detected":
        lines.append(f"Visualization code was detected. Evidence cells: {', '.join(flow['visualization']['evidence_cells'])}. ")
    else:
        lines.append("No clear visualization code was detected. Add chart screenshots or variable descriptions if chart analysis is required. ")
    if summary["metrics"]:
        lines.append(f"Detected metrics include {', '.join(summary['metrics'])}. Concrete values must come from trusted Notebook outputs. ")
    else:
        lines.append("No verifiable metric names or values were detected, so the report should not invent performance claims. ")
    if output_hints:
        lines.append(f"Trusted output summaries include: {'; '.join(output_hints[:6])}.")
    return "".join(lines)


def csv_eda_text(eda: dict[str, Any] | None) -> str:
    if not eda:
        return ""
    numeric = [col["name"] for col in eda.get("columns", []) if col.get("type") == "numeric"]
    missing = [f"{col['name']} 缺失 {col['missing_count']} 个" for col in eda.get("columns", []) if col.get("missing_count")]
    lines = [
        f"已补充 CSV 自动 EDA：文件 {eda.get('file_name')} 共 {eda.get('row_count')} 行、{eda.get('column_count')} 列。",
    ]
    if numeric:
        lines.append(f"数值字段包括：{join_cn(numeric[:8])}。")
    if missing:
        lines.append(f"缺失值提示：{join_cn(missing[:6])}。")
    return "".join(lines)


def csv_eda_text_en(eda: dict[str, Any] | None) -> str:
    if not eda:
        return ""
    numeric = [col["name"] for col in eda.get("columns", []) if col.get("type") == "numeric"]
    return f"CSV EDA: {eda.get('file_name')} contains {eda.get('row_count')} rows and {eda.get('column_count')} columns. Numeric columns: {', '.join(numeric[:8]) or 'none'}."


def image_report_lines(images: list[dict[str, Any]]) -> list[str]:
    if not images:
        return []
    lines = ["", "### 图表说明"]
    for image in images:
        section = f"（关联章节：{image['section_title']}）" if image.get("section_title") else ""
        if image["status"] == "explained":
            lines.append(f"- {image['title'] or image['file_name']}{section}：{image['description']}")
        else:
            reason = image.get("reason") or "视觉模型无法可靠识别图表含义"
            lines.append(f"- {image['file_name']}{section}：已导出图片本体，但跳过图表解释，原因：{reason}。")
    return lines


def regenerate_section_text(project: dict[str, Any], analysis: dict[str, Any], payload: RegenerateSectionRequest) -> str:
    if llm_available(project):
        content = generate_section_with_llm(project, analysis, payload)
        if content:
            return content
    summary = analysis["summary"]
    return "\n".join(
        [
            f"## {payload.section_title}",
            f"本节根据 Notebook 中可追溯证据重新整理。用户要求：{payload.instruction or '保持原有信息边界并优化表达'}。",
            f"检测到的数据集：{join_cn(summary['datasets']) or '未检测到'}；模型：{join_cn(summary['models']) or '未检测到'}；评价指标：{join_cn(summary['metrics']) or '未检测到'}。",
            "若需要补充结论，必须引用 Notebook 已有输出或用户提供的实验结果。",
        ]
    )


def run_quality_check(report: str, analysis: dict[str, Any], requirements: str) -> list[str]:
    issues = []
    for section in ["实验目的", "实验环境", "实验内容", "数据集说明", "实验原理与方法", "实验步骤", "实验结果", "实验总结"]:
        if section not in report:
            issues.append(f"缺少或未明显包含“{section}”相关章节。")
    summary = analysis["summary"]
    if not summary["models"] and re.search(r"随机森林|线性回归|逻辑回归|SVM|KMeans|模型", report):
        issues.append("报告中出现模型描述，但 Notebook 中未检测到明确模型类名，请人工确认。")
    if not summary["metrics"] and re.search(r"准确率|RMSE|MAE|R²|R2|F1|召回率|精确率", report):
        issues.append("报告中出现评价指标描述，但 Notebook 中未检测到明确指标代码。")
    for keyword in requirement_keywords(requirements)[:8]:
        if keyword not in report:
            issues.append(f"实验要求关键词可能未覆盖：{keyword}。")
    missing = [step["title"] for step in analysis["flow"]["steps"] if step["status"] == "missing"]
    if missing:
        issues.append(f"Notebook 未检测到这些流程：{join_cn(missing)}；报告中相关内容应保持提示性表达。")
    return issues or ["未发现明显缺失。仍建议核对关键结论、数据来源和指标数值。"]


def build_evidence_trace(report: str, analysis: dict[str, Any], project: dict[str, Any]) -> dict[str, Any]:
    sections = split_markdown_sections(report)
    flow_by_title = {step["title"]: step for step in analysis["flow"]["steps"]}
    reviews = project.get("evidence_reviews") or {}
    traces = []
    for section in sections:
        evidence_cells = []
        for title, step in flow_by_title.items():
            if title in section["title"] or title in section["content"]:
                evidence_cells.extend(step["evidence_cells"])
        for cell in analysis["cells"]:
            if cell["cell_id"] in section["content"]:
                evidence_cells.append(cell["cell_id"])
        claims = risky_claims(section["content"], analysis)
        paragraphs = []
        for index, paragraph in enumerate(split_paragraphs(section["content"]), start=1):
            paragraph_cells = paragraph_evidence(paragraph, analysis)
            paragraph_flags = risky_claims(paragraph, analysis)
            paragraph_id = f"p{index:03d}"
            paragraph_review = reviews.get(evidence_review_key(section["title"], paragraph_id), {})
            paragraphs.append(
                {
                    "paragraph_id": paragraph_id,
                    "text": truncate(paragraph, 220),
                    "evidence_cells": paragraph_cells,
                    "risk_flags": paragraph_flags,
                    "review": paragraph_review,
                    "status": "supported" if paragraph_cells and not paragraph_flags else "needs_review",
                }
            )
        section_review = reviews.get(evidence_review_key(section["title"], ""), {})
        traces.append(
            {
                "section_title": section["title"],
                "evidence_cells": unique(evidence_cells),
                "risk_flags": claims,
                "paragraphs": paragraphs,
                "review": section_review,
                "status": "supported" if evidence_cells and not claims else "needs_review",
            }
        )
    global_flags = []
    if project.get("eda"):
        global_flags.append("已接入 CSV EDA，可将字段统计作为数据说明证据。")
    if project.get("images"):
        global_flags.append("已上传图表图片；无视觉解释的图片仍需要人工补充说明。")
    return {"sections": traces, "global_flags": global_flags}


def evidence_review_key(section_title: str, paragraph_id: str) -> str:
    return f"{section_title.strip()}::{paragraph_id.strip()}"


def split_markdown_sections(markdown: str) -> list[dict[str, str]]:
    sections = []
    current = {"title": "未命名段落", "content": ""}
    for line in markdown.splitlines():
        if line.startswith("## "):
            if current["content"].strip():
                sections.append(current)
            current = {"title": line[3:].strip(), "content": ""}
        else:
            current["content"] += line + "\n"
    if current["content"].strip() or not sections:
        sections.append(current)
    return sections


def split_paragraphs(content: str) -> list[str]:
    chunks = []
    current = []
    for line in content.splitlines():
        if line.startswith("### "):
            if current:
                chunks.append("\n".join(current).strip())
                current = []
            current.append(line)
        elif line.strip():
            current.append(line)
        elif current:
            chunks.append("\n".join(current).strip())
            current = []
    if current:
        chunks.append("\n".join(current).strip())
    return [chunk for chunk in chunks if chunk]


def paragraph_evidence(paragraph: str, analysis: dict[str, Any]) -> list[str]:
    evidence = []
    lower = paragraph.lower()
    for cell in analysis["cells"]:
        if cell["cell_id"] in paragraph:
            evidence.append(cell["cell_id"])
            continue
        terms = unique(cell.get("tags", []) + extract_libraries(cell.get("source", "")) + extract_named_patterns(cell.get("source", ""), MODEL_PATTERNS + METRIC_PATTERNS))
        if any(str(term).lower() in lower for term in terms if term and term != "unknown"):
            evidence.append(cell["cell_id"])
    return unique(evidence)[:8]


def risky_claims(text: str, analysis: dict[str, Any]) -> list[str]:
    flags = []
    summary = analysis["summary"]
    if not summary["models"] and re.search(r"随机森林|线性回归|逻辑回归|SVM|KMeans|RandomForest|Regression", text):
        flags.append("模型描述缺少 Notebook 模型类名证据。")
    if not summary["metrics"] and re.search(r"准确率|RMSE|MAE|R2|R²|F1|accuracy|precision|recall", text, re.I):
        flags.append("指标描述缺少 Notebook 指标代码证据。")
    if re.search(r"\b\d{2,3}(?:\.\d+)?%\b", text) and not any("%" in output for cell in analysis["cells"] for output in cell.get("outputs_summary", [])):
        flags.append("百分比结果未在 Notebook 输出摘要中发现。")
    return flags


def review_notebook_code(analysis: dict[str, Any]) -> dict[str, Any]:
    findings = []
    all_source = "\n".join(cell["source"] for cell in analysis["cells"] if cell["cell_type"] == "code")
    if "train_test_split" in all_source and "random_state" not in all_source:
        findings.append(review_item("medium", "可复现实验", "检测到 train_test_split，但未设置 random_state。", ["train_test_split"]))
    if re.search(r"fit_transform\(.+\).*train_test_split", all_source, re.S):
        findings.append(review_item("high", "数据泄露风险", "疑似在划分训练集前对全量数据执行 fit_transform。", ["fit_transform", "train_test_split"]))
    if analysis["summary"]["models"] and not analysis["summary"]["metrics"]:
        findings.append(review_item("high", "评估缺失", "检测到模型代码，但未检测到明确评价指标。", analysis["summary"]["models"]))
    if re.search(r"[\"']/Users/|[\"']C:\\\\|[\"']/Volumes/", all_source):
        findings.append(review_item("low", "路径可移植性", "代码包含本机绝对路径，提交前建议改为相对路径或配置项。", []))
    if "dropna()" in all_source and "isnull" not in all_source and "isna" not in all_source:
        findings.append(review_item("medium", "清洗依据", "使用 dropna 前未检测到缺失值统计代码，建议补充缺失值检查。", ["dropna"]))
    duplicate_count = count_duplicate_code_cells(analysis["cells"])
    if duplicate_count:
        findings.append(review_item("low", "重复代码", f"检测到 {duplicate_count} 个重复代码单元，建议合并。", []))
    return {
        "score": max(60, 100 - sum({"high": 18, "medium": 10, "low": 5}[item["severity"]] for item in findings)),
        "findings": findings,
        "summary": f"发现 {len(findings)} 个代码质量提示。" if findings else "未发现明显代码质量风险。",
    }


def review_item(severity: str, title: str, message: str, evidence: list[str]) -> dict[str, Any]:
    return {"severity": severity, "title": title, "message": message, "evidence": evidence}


def count_duplicate_code_cells(cells: list[dict[str, Any]]) -> int:
    seen = set()
    duplicates = 0
    for cell in cells:
        if cell["cell_type"] != "code":
            continue
        normalized = re.sub(r"\s+", "", cell["source"])
        if not normalized:
            continue
        if normalized in seen:
            duplicates += 1
        seen.add(normalized)
    return duplicates


def build_deliverables(project: dict[str, Any], analysis: dict[str, Any]) -> dict[str, Any]:
    summary = analysis["summary"]
    eda = project.get("eda") or {}
    title = project.get("topic") or analysis["flow"]["title"] or project["project_name"]
    model_text = join_cn(summary["models"]) or "数据分析方法"
    dataset_text = join_cn(summary["datasets"]) or eda.get("file_name") or "课程数据集"
    ppt = [
        {"slide": 1, "title": title, "bullets": ["任务背景", "数据来源", "实验目标"]},
        {"slide": 2, "title": "数据与预处理", "bullets": [f"数据：{dataset_text}", eda.get("summary", "结合 Notebook 说明字段与清洗逻辑")]},
        {"slide": 3, "title": "技术路线", "bullets": [f"方法：{model_text}", "数据读取、清洗、特征处理、建模、评估"]},
        {"slide": 4, "title": "结果与分析", "bullets": [f"指标：{join_cn(summary['metrics']) or '需补充'}", "图表和数值必须引用 Notebook 输出"]},
        {"slide": 5, "title": "总结与改进", "bullets": ["总结已验证流程", "说明不足", "给出后续优化方向"]},
    ]
    resume = f"基于 {dataset_text} 完成 {title}，使用 {model_text} 搭建从数据读取、预处理、建模到评估的完整 Notebook 流程，并将实验输出整理为可追溯报告初稿。"
    interview = [
        "这个项目解决了什么问题，数据从哪里来？",
        "为什么选择当前模型或分析方法？",
        "数据清洗和特征工程如何避免泄露？",
        "评价指标如何解释，结果是否有可信输出支撑？",
    ]
    if project.get("language") == "en":
        resume = f"Built a reproducible Notebook workflow for {title} using {model_text}, covering data loading, preprocessing, modeling, evaluation, and evidence-based report generation."
        interview = [
            "What problem does the project solve and where does the data come from?",
            "Why did you choose the detected model or analysis method?",
            "How did preprocessing avoid data leakage?",
            "Which Notebook outputs support the reported metrics and conclusions?",
        ]
    return {"ppt_outline": ppt, "resume_description": resume, "interview_questions": interview}


def generate_report_with_llm(project: dict[str, Any], analysis: dict[str, Any], outline: str) -> str:
    client = openai_client(project)
    if not client:
        return ""
    skill = active_skill(project)
    prompt = {
        "outline": outline,
        "project": {key: project.get(key) for key in ["project_name", "report_type", "language", "style", "topic", "requirements"]},
        "notebook_summary": analysis["summary"],
        "experiment_flow": analysis["flow"],
        "image_explanations": project.get("images", []),
        "skill": skill,
        "rules": [
            "允许补充实验原理、算法背景、方法解释等通用知识。",
            "不得编造 Notebook 或用户材料中不存在的数据来源、指标数值、实验结果、参考文献。",
            "Notebook outputs 视为可信实验输出；具体数值必须来自 outputs_summary 或用户输入。",
            "无法确认的信息使用补充建议或需要确认的表达。",
            "必须遵循用户选择的报告类型、语言、写作风格和 Skill 规范。",
        ],
    }
    try:
        config = project.get("model_config") or {}
        response = client.chat.completions.create(
            model=config.get("text_model") or os.getenv("N2R_TEXT_MODEL", os.getenv("OPENAI_MODEL", "gpt-4.1-mini")),
            messages=[
                {"role": "system", "content": "你是课程实验报告整理助手，只基于证据生成报告初稿。"},
                {"role": "user", "content": json.dumps(prompt, ensure_ascii=False)},
            ],
            temperature=0.2,
        )
        return response.choices[0].message.content or ""
    except Exception:
        return ""


def generate_section_with_llm(project: dict[str, Any], analysis: dict[str, Any], payload: RegenerateSectionRequest) -> str:
    client = openai_client(project)
    if not client:
        return ""
    prompt = {
        "section_title": payload.section_title,
        "instruction": payload.instruction,
        "style": payload.style,
        "notebook_summary": analysis["summary"],
        "experiment_flow": analysis["flow"],
        "requirements": project.get("requirements", ""),
        "skill": active_skill(project),
        "rules": ["只输出该章节 Markdown", "不得编造假数据或假结果", "无法确认的信息写明需要用户确认", "遵循项目 Skill 规范"],
    }
    try:
        config = project.get("model_config") or {}
        response = client.chat.completions.create(
            model=config.get("text_model") or os.getenv("N2R_TEXT_MODEL", os.getenv("OPENAI_MODEL", "gpt-4.1-mini")),
            messages=[
                {"role": "system", "content": "你是课程实验报告章节重写助手。"},
                {"role": "user", "content": json.dumps(prompt, ensure_ascii=False)},
            ],
            temperature=0.25,
        )
        return response.choices[0].message.content or ""
    except Exception:
        return ""


def optimize_text_with_llm(project: dict[str, Any], payload: OptimizeTextRequest) -> str:
    client = openai_client(project)
    if not client:
        return ""
    skill = selected_skill(project, payload.skill_id) or active_skill(project)
    prompt = {
        "selected_text": payload.selected_text,
        "instruction": payload.instruction,
        "style": payload.style,
        "skill": skill,
        "rules": [
            "只输出优化后的文本，不输出解释。",
            "不得新增 Notebook 或用户材料中不存在的实验结果、指标数值、参考文献。",
            "如信息不足，保留需要用户确认的表达。",
            "遵循 Skill 中定义的输出风格和结构规范。",
        ],
    }
    try:
        config = project.get("model_config") or {}
        response = client.chat.completions.create(
            model=config.get("text_model") or os.getenv("N2R_TEXT_MODEL", os.getenv("OPENAI_MODEL", "gpt-4.1-mini")),
            messages=[
                {"role": "system", "content": "你是课程报告局部文本优化助手。"},
                {"role": "user", "content": json.dumps(prompt, ensure_ascii=False)},
            ],
            temperature=0.2,
        )
        return response.choices[0].message.content or ""
    except Exception:
        return ""


def optimize_text_deterministic(project: dict[str, Any], payload: OptimizeTextRequest) -> str:
    text = payload.selected_text.strip()
    instruction = payload.instruction.lower()
    prefix = ""
    skill = selected_skill(project, payload.skill_id) or active_skill(project)
    if skill:
        prefix = f"（已按“{skill['name']}”规范调整）"
    if "压缩" in instruction or "缩短" in instruction or "100" in instruction:
        compressed = truncate(re.sub(r"\s+", "", text), 120)
        return f"{prefix}{compressed}"
    if "扩写" in instruction or "详细" in instruction:
        return f"{prefix}{text}\n\n进一步说明：该部分应结合 Notebook 中已有代码单元、输出摘要和用户补充材料展开，所有具体数据、指标数值和结论必须以可追溯证据为准。"
    if "答辩" in instruction or payload.style == "presentation":
        return f"{prefix}本部分可以在答辩中这样表述：{text} 需要强调的是，以上内容均来自 Notebook 的可追溯流程，未确认的信息应在展示时说明仍需复核。"
    return f"{prefix}{text}\n\n优化建议：保持课程报告表达，突出实验目的、处理逻辑、证据来源和需要用户确认的信息边界。"


def explain_image(filename: str, content: bytes, project: dict[str, Any]) -> dict[str, str]:
    client = openai_client(project)
    if not client:
        return {"status": "skipped", "reason": "未配置视觉模型 API Key"}
    media_type = "image/png" if filename.lower().endswith(".png") else "image/jpeg"
    data_url = f"data:{media_type};base64,{base64.b64encode(content).decode('ascii')}"
    context = {
        "project": project.get("project_name"),
        "requirements": project.get("requirements", ""),
        "notebook_summary": (project.get("analysis") or {}).get("summary", {}),
    }
    try:
        config = project.get("model_config") or {}
        response = client.chat.completions.create(
            model=config.get("vision_model") or os.getenv("N2R_VISION_MODEL", os.getenv("N2R_TEXT_MODEL", os.getenv("OPENAI_MODEL", "gpt-4.1-mini"))),
            messages=[
                {"role": "system", "content": "你是图表解释助手。只能解释可见图表和上下文中有依据的信息；无法识别时返回 SKIP: 原因。"},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": f"结合上下文解释这张实验图表，输出标题和说明。上下文：{json.dumps(context, ensure_ascii=False)}"},
                        {"type": "image_url", "image_url": {"url": data_url}},
                    ],
                },
            ],
            temperature=0.1,
        )
        text = response.choices[0].message.content or ""
        if text.strip().upper().startswith("SKIP"):
            return {"status": "skipped", "reason": text.split(":", 1)[-1].strip() or "视觉模型无法可靠识别图表含义"}
        return {"status": "explained", "title": filename.rsplit(".", 1)[0], "description": text.strip()}
    except Exception as exc:
        return {"status": "skipped", "reason": f"视觉模型调用失败：{exc.__class__.__name__}"}

