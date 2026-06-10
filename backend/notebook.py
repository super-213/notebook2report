from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from fastapi import HTTPException

from .config import FLOW_ORDER, METRIC_PATTERNS, MODEL_PATTERNS, TAG_LABELS, TAG_RULES
from .common import join_cn, truncate, unique

def parse_notebook(content: str, file_info: dict[str, Any]) -> dict[str, Any]:
    try:
        raw = json.loads(content)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail="Notebook 文件不是合法 JSON，请重新导出 `.ipynb` 后上传") from exc
    if not isinstance(raw.get("cells"), list):
        raise HTTPException(status_code=400, detail="未检测到 Notebook cells 结构，文件可能已损坏")
    cells = [normalize_cell(cell, index + 1) for index, cell in enumerate(raw["cells"])]
    if not any(cell["source"].strip() for cell in cells):
        raise HTTPException(status_code=400, detail="未检测到有效代码或 Markdown 内容")
    code_cells = [cell for cell in cells if cell["cell_type"] == "code"]
    markdown_cells = [cell for cell in cells if cell["cell_type"] == "markdown"]
    all_source = "\n".join(cell["source"] for cell in cells)
    summary = {
        "fileName": file_info.get("name", "未命名 Notebook"),
        "fileSize": file_info.get("size", len(content)),
        "cellCount": len(cells),
        "codeCellCount": len(code_cells),
        "markdownCellCount": len(markdown_cells),
        "detectedModules": unique(tag for cell in cells for tag in cell["tags"] if tag != "unknown"),
        "libraries": extract_libraries(all_source),
        "models": extract_named_patterns(all_source, MODEL_PATTERNS),
        "metrics": extract_named_patterns(all_source, METRIC_PATTERNS),
        "datasets": extract_datasets(all_source),
        "headings": extract_markdown_headings(markdown_cells),
    }
    return {"cells": cells, "summary": summary, "flow": rebuild_flow(cells, summary)}


def normalize_cell(cell: dict[str, Any], position: int) -> dict[str, Any]:
    source = normalize_source(cell.get("source", ""))
    cell_type = cell.get("cell_type") or "unknown"
    tags = classify_source(source) if cell_type == "code" else classify_markdown(source)
    return {
        "cell_id": f"cell_{position:03d}",
        "cell_type": cell_type,
        "execution_count": cell.get("execution_count"),
        "position": position,
        "source": source,
        "summary": summarize_cell(source, tags, cell_type),
        "tags": tags,
        "outputs_summary": summarize_outputs(cell.get("outputs", [])),
        "evidence_level": "high" if source.strip() else "low",
    }


def normalize_source(source: Any) -> str:
    if isinstance(source, list):
        return "".join(str(item) for item in source)
    return source if isinstance(source, str) else ""


def classify_source(source: str) -> list[str]:
    matches = [tag for tag, rules in TAG_RULES.items() if any(rule.search(source) for rule in rules)]
    return unique(matches) or ["unknown"]


def classify_markdown(source: str) -> list[str]:
    if not source.strip():
        return ["unknown"]
    return ["conclusion"]


def summarize_outputs(outputs: list[dict[str, Any]]) -> list[str]:
    summaries = []
    for output in outputs[:8]:
        output_type = output.get("output_type")
        if output_type == "stream":
            summaries.append(truncate(normalize_source(output.get("text", "")), 180) or "文本输出")
        elif output_type == "error":
            summaries.append(f"异常输出：{output.get('ename', 'Error')}")
        elif isinstance(output.get("data"), dict):
            data = output["data"]
            if data.get("image/png") or data.get("image/jpeg"):
                summaries.append("包含可信 Notebook 图像输出")
            elif data.get("text/plain"):
                summaries.append(truncate(normalize_source(data["text/plain"]), 180))
            elif data.get("text/html"):
                summaries.append("包含 HTML/表格输出")
            else:
                summaries.append("包含 Notebook 输出数据")
        else:
            summaries.append(output_type or "输出结果")
    return summaries


def rebuild_flow(cells: list[dict[str, Any]], summary: dict[str, Any]) -> dict[str, Any]:
    steps = []
    for step_type in FLOW_ORDER:
        related = [cell for cell in cells if step_type in cell["tags"]]
        steps.append(
            {
                "step_id": f"step_{step_type}",
                "step_type": step_type,
                "title": TAG_LABELS[step_type],
                "status": "detected" if related else "missing",
                "description": describe_step(step_type, related, summary),
                "evidence_cells": [cell["cell_id"] for cell in related],
            }
        )
    return {"title": infer_title(summary), "detected_step_count": len([s for s in steps if s["status"] == "detected"]), "steps": steps}


def describe_step(step_type: str, related: list[dict[str, Any]], summary: dict[str, Any]) -> str:
    if not related:
        return "未在 Notebook 中检测到对应代码，生成报告时应提示补充。"
    ids = "、".join(cell["cell_id"] for cell in related)
    if step_type == "data_loading" and summary["datasets"]:
        return f"检测到数据读取，涉及 {join_cn(summary['datasets'])}。证据单元：{ids}。"
    if step_type == "modeling" and summary["models"]:
        return f"检测到模型或算法：{join_cn(summary['models'])}。证据单元：{ids}。"
    if step_type == "evaluation" and summary["metrics"]:
        return f"检测到评价指标：{join_cn(summary['metrics'])}。证据单元：{ids}。"
    return f"检测到{TAG_LABELS[step_type]}相关代码。证据单元：{ids}。"


def refresh_analysis_summary(analysis: dict[str, Any]) -> None:
    cells = analysis.get("cells", [])
    all_source = "\n".join(cell.get("source", "") for cell in cells)
    markdown_cells = [cell for cell in cells if cell.get("cell_type") == "markdown"]
    analysis["summary"]["detectedModules"] = unique(tag for cell in cells for tag in cell.get("tags", []) if tag != "unknown")
    analysis["summary"]["libraries"] = extract_libraries(all_source)
    analysis["summary"]["models"] = extract_named_patterns(all_source, MODEL_PATTERNS)
    analysis["summary"]["metrics"] = extract_named_patterns(all_source, METRIC_PATTERNS)
    analysis["summary"]["datasets"] = extract_datasets(all_source)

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
    cleaned = str(value).strip().replace(",", "")
    if cleaned.endswith("%"):
        cleaned = cleaned[:-1]
    try:
        return float(cleaned)
    except ValueError:
        return None


def summarize_cell(source: str, tags: list[str], cell_type: str) -> str:
    if not source.strip():
        return "空单元"
    if cell_type == "markdown":
        return truncate(re.sub(r"^#+\s*", "", source, flags=re.M), 80)
    snippets = {
        "environment_setup": "导入依赖或配置实验环境",
        "data_loading": "读取数据文件或加载数据集",
        "data_overview": "查看数据结构与基本统计信息",
        "data_cleaning": "处理缺失值、重复值或字段类型",
        "feature_engineering": "进行特征构造、编码、标准化或数据划分",
        "eda": "开展探索性数据分析",
        "visualization": "绘制图表或可视化结果",
        "modeling": "定义模型或算法对象",
        "training": "训练模型或拟合数据",
        "evaluation": "计算评价指标或输出评估结果",
        "prediction": "生成预测结果",
        "unknown": "代码功能暂未识别",
    }
    return snippets.get(tags[0], "代码单元")


def extract_libraries(source: str) -> list[str]:
    libs = re.findall(r"^\s*import\s+([a-zA-Z_][\w.]*)", source, flags=re.M)
    libs += re.findall(r"^\s*from\s+([a-zA-Z_][\w.]*)\s+import", source, flags=re.M)
    return unique(lib.split(".")[0] for lib in libs)[:12]


def extract_named_patterns(source: str, patterns: list[str]) -> list[str]:
    lowered = source.lower()
    return [pattern for pattern in patterns if pattern.lower() in lowered]


def extract_datasets(source: str) -> list[str]:
    matches = re.findall(r"read_(?:csv|excel|json|table)\(\s*[\"']([^\"']+)[\"']", source)
    return unique(Path(match).name for match in matches)[:8]


def extract_markdown_headings(markdown_cells: list[dict[str, Any]]) -> list[str]:
    headings = []
    for cell in markdown_cells:
        headings += re.findall(r"^#{1,4}\s+(.+)$", cell["source"], flags=re.M)
    return unique(heading.strip() for heading in headings)[:10]


def infer_title(summary: dict[str, Any]) -> str:
    if summary.get("headings"):
        return summary["headings"][0]
    if summary.get("models"):
        return f"基于{summary['models'][0]}的实验"
    return "Notebook 实验"


def first_heading(markdown: str) -> str:
    for line in markdown.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return ""


def step_text(step: dict[str, Any], fallback: str) -> str:
    if not step or step["status"] == "missing":
        return f"此处未在 Notebook 中检测到对应代码。{fallback}"
    return f"{fallback}{step['description']}"


def join_cn(items: list[Any]) -> str:
    return "、".join(str(item) for item in items if item)


def requirement_keywords(requirements: str) -> list[str]:
    words = re.split(r"[\s，。；：、,.!?\n\r]+", requirements or "")
    stop = {"实验", "报告", "要求", "完成", "说明", "进行", "提交"}
    return unique(word for word in words if 2 <= len(word) <= 20 and word not in stop)[:20]

