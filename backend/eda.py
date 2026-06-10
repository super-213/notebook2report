from __future__ import annotations

import csv
import io
import statistics
from typing import Any

from fastapi import HTTPException

from .common import to_float, truncate, unique

def analyze_csv(filename: str, content: str) -> dict[str, Any]:
    try:
        sample = content[:4096]
        dialect = csv.Sniffer().sniff(sample) if sample.strip() else csv.excel
    except csv.Error:
        dialect = csv.excel
    reader = csv.DictReader(io.StringIO(content), dialect=dialect)
    if not reader.fieldnames:
        raise HTTPException(status_code=400, detail="CSV 未检测到表头")
    rows = []
    for index, row in enumerate(reader):
        if index >= 5000:
            break
        rows.append({key: (value or "").strip() for key, value in row.items()})
    if not rows:
        raise HTTPException(status_code=400, detail="CSV 未检测到有效数据行")

    columns = []
    numeric_values: dict[str, list[float]] = {}
    for field in reader.fieldnames:
        values = [row.get(field, "") for row in rows]
        non_empty = [value for value in values if value != ""]
        numbers = [to_float(value) for value in non_empty]
        valid_numbers = [value for value in numbers if value is not None]
        is_numeric = bool(non_empty) and len(valid_numbers) / len(non_empty) >= 0.85
        profile = {
            "name": field,
            "type": "numeric" if is_numeric else "categorical",
            "missing_count": len(values) - len(non_empty),
            "unique_count": len(set(non_empty)),
            "sample_values": unique(non_empty)[:5],
        }
        if is_numeric:
            numeric_values[field] = valid_numbers
            profile.update(numeric_stats(valid_numbers))
            profile["histogram"] = histogram_bins(valid_numbers)
            profile["outlier_count"] = outlier_count(valid_numbers)
        else:
            profile["top_values"] = top_values(non_empty)
        columns.append(profile)

    correlations = strongest_correlations(numeric_values)
    warnings = eda_warnings(rows, columns, correlations)
    chart_suggestions = suggest_charts(columns, correlations)
    return {
        "file_name": filename,
        "row_count": len(rows),
        "column_count": len(reader.fieldnames),
        "sample_limit": 5000,
        "columns": columns,
        "correlations": correlations,
        "warnings": warnings,
        "chart_suggestions": chart_suggestions,
        "sample_rows": rows[:20],
        "target_column": "",
        "target_analysis": None,
        "summary": summarize_eda(filename, len(rows), len(reader.fieldnames), columns, warnings),
    }


def numeric_stats(values: list[float]) -> dict[str, Any]:
    if not values:
        return {"min": None, "max": None, "mean": None, "median": None, "std": None}
    return {
        "min": round(min(values), 6),
        "max": round(max(values), 6),
        "mean": round(statistics.fmean(values), 6),
        "median": round(statistics.median(values), 6),
        "std": round(statistics.pstdev(values), 6) if len(values) > 1 else 0,
    }


def top_values(values: list[str]) -> list[dict[str, Any]]:
    counts: dict[str, int] = {}
    for value in values:
        counts[value] = counts.get(value, 0) + 1
    return [{"value": value, "count": count} for value, count in sorted(counts.items(), key=lambda item: item[1], reverse=True)[:5]]


def histogram_bins(values: list[float], bin_count: int = 8) -> list[dict[str, Any]]:
    if not values:
        return []
    low = min(values)
    high = max(values)
    if low == high:
        return [{"label": str(round(low, 3)), "min": low, "max": high, "count": len(values)}]
    width = (high - low) / bin_count
    bins = [{"min": low + index * width, "max": low + (index + 1) * width, "count": 0} for index in range(bin_count)]
    for value in values:
        index = min(int((value - low) / width), bin_count - 1)
        bins[index]["count"] += 1
    for item in bins:
        item["label"] = f"{item['min']:.2f}-{item['max']:.2f}"
        item["min"] = round(item["min"], 6)
        item["max"] = round(item["max"], 6)
    return bins


def outlier_count(values: list[float]) -> int:
    if len(values) < 4:
        return 0
    ordered = sorted(values)
    q1 = percentile(ordered, 0.25)
    q3 = percentile(ordered, 0.75)
    iqr = q3 - q1
    low = q1 - 1.5 * iqr
    high = q3 + 1.5 * iqr
    return len([value for value in values if value < low or value > high])


def percentile(ordered: list[float], ratio: float) -> float:
    if not ordered:
        return 0
    pos = (len(ordered) - 1) * ratio
    lower = int(pos)
    upper = min(lower + 1, len(ordered) - 1)
    weight = pos - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


def strongest_correlations(numeric_values: dict[str, list[float]]) -> list[dict[str, Any]]:
    results = []
    names = list(numeric_values)
    for i, left in enumerate(names):
        for right in names[i + 1 :]:
            corr = pearson(numeric_values[left], numeric_values[right])
            if corr is not None:
                results.append({"left": left, "right": right, "correlation": round(corr, 4)})
    return sorted(results, key=lambda item: abs(item["correlation"]), reverse=True)[:8]


def pearson(left: list[float], right: list[float]) -> float | None:
    size = min(len(left), len(right))
    if size < 3:
        return None
    xs = left[:size]
    ys = right[:size]
    mean_x = statistics.fmean(xs)
    mean_y = statistics.fmean(ys)
    numerator = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    denom_x = sum((x - mean_x) ** 2 for x in xs)
    denom_y = sum((y - mean_y) ** 2 for y in ys)
    denominator = (denom_x * denom_y) ** 0.5
    return numerator / denominator if denominator else None


def eda_warnings(rows: list[dict[str, str]], columns: list[dict[str, Any]], correlations: list[dict[str, Any]]) -> list[str]:
    warnings = []
    for column in columns:
        if column["missing_count"]:
            ratio = column["missing_count"] / len(rows)
            if ratio >= 0.2:
                warnings.append(f"{column['name']} 缺失比例较高（{ratio:.0%}），建模前需要处理。")
        if column["unique_count"] == 1:
            warnings.append(f"{column['name']} 只有一个唯一值，可能对分析贡献有限。")
    strong = [item for item in correlations if abs(item["correlation"]) >= 0.85]
    if strong:
        pair = strong[0]
        warnings.append(f"{pair['left']} 与 {pair['right']} 相关性较高（{pair['correlation']}），建模时需关注共线性。")
    return warnings or ["未发现明显数据质量风险，仍建议结合业务含义复核字段。"]


def suggest_charts(columns: list[dict[str, Any]], correlations: list[dict[str, Any]]) -> list[dict[str, str]]:
    numeric = [column["name"] for column in columns if column["type"] == "numeric"]
    categorical = [column["name"] for column in columns if column["type"] == "categorical"]
    suggestions = []
    for name in numeric[:3]:
        suggestions.append({"chart": "histogram", "title": f"{name} 分布", "fields": name})
    for name in categorical[:3]:
        suggestions.append({"chart": "bar", "title": f"{name} 频数", "fields": name})
    if correlations:
        pair = correlations[0]
        suggestions.append({"chart": "scatter", "title": f"{pair['left']} 与 {pair['right']} 关系", "fields": f"{pair['left']}, {pair['right']}"})
    return suggestions[:6]


def summarize_eda(filename: str, row_count: int, column_count: int, columns: list[dict[str, Any]], warnings: list[str]) -> str:
    numeric_count = len([column for column in columns if column["type"] == "numeric"])
    categorical_count = column_count - numeric_count
    return f"{filename} 包含 {row_count} 行、{column_count} 列，其中数值字段 {numeric_count} 个、类别字段 {categorical_count} 个。{warnings[0] if warnings else ''}"


def build_target_analysis(eda: dict[str, Any], target: str) -> dict[str, Any]:
    columns = eda.get("columns", [])
    target_profile = next((column for column in columns if column["name"] == target), None)
    if not target_profile:
        return {}
    related = []
    for item in eda.get("correlations", []):
        if item["left"] == target:
            related.append({"field": item["right"], "correlation": item["correlation"]})
        elif item["right"] == target:
            related.append({"field": item["left"], "correlation": item["correlation"]})
    related = sorted(related, key=lambda item: abs(item["correlation"]), reverse=True)
    warnings = []
    if target_profile.get("missing_count"):
        warnings.append(f"目标字段 {target} 存在 {target_profile['missing_count']} 个缺失值。")
    if target_profile.get("type") == "categorical" and target_profile.get("top_values"):
        top = target_profile["top_values"][0]
        warnings.append(f"目标字段最高频类别为 {top['value']}，数量 {top['count']}，需检查类别是否不平衡。")
    if target_profile.get("type") == "numeric" and target_profile.get("outlier_count"):
        warnings.append(f"目标字段检测到 {target_profile['outlier_count']} 个可能异常值。")
    return {
        "target_column": target,
        "target_type": target_profile.get("type"),
        "related_fields": related[:8],
        "warnings": warnings or ["目标字段未发现明显质量风险，仍建议结合任务含义复核。"],
        "recommended_metrics": recommended_metrics(target_profile.get("type")),
    }


def recommended_metrics(target_type: str) -> list[str]:
    if target_type == "numeric":
        return ["RMSE", "MAE", "R2"]
    return ["accuracy", "precision", "recall", "F1"]

