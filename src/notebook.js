export const MAX_FILE_SIZE = 20 * 1024 * 1024;

export const TAG_DEFINITIONS = [
  { id: "environment_setup", label: "环境配置" },
  { id: "data_loading", label: "数据读取" },
  { id: "data_overview", label: "数据概览" },
  { id: "data_cleaning", label: "数据清洗" },
  { id: "feature_engineering", label: "特征工程" },
  { id: "eda", label: "探索分析" },
  { id: "visualization", label: "可视化" },
  { id: "modeling", label: "模型构建" },
  { id: "training", label: "模型训练" },
  { id: "evaluation", label: "模型评估" },
  { id: "prediction", label: "预测输出" },
  { id: "conclusion", label: "结论总结" },
  { id: "unknown", label: "未识别" }
];

const TAG_RULES = {
  environment_setup: [
    /\bimport\s+[a-zA-Z_]/,
    /\bfrom\s+[a-zA-Z_][\w.]*\s+import\b/,
    /pip\s+install/,
    /conda\s+install/,
    /os\.chdir/,
    /sys\.path/
  ],
  data_loading: [
    /read_csv/,
    /read_excel/,
    /read_json/,
    /read_table/,
    /load_dataset/,
    /load_boston/,
    /load_iris/,
    /open\(/,
    /pd\.read_/
  ],
  data_overview: [/\.head\(/, /\.info\(/, /\.describe\(/, /\.shape\b/, /\.columns\b/, /\.dtypes\b/],
  data_cleaning: [
    /isnull/,
    /isna/,
    /notnull/,
    /dropna/,
    /fillna/,
    /duplicated/,
    /drop_duplicates/,
    /replace\(/,
    /astype\(/,
    /drop\(/,
    /outlier|异常值/i
  ],
  feature_engineering: [
    /LabelEncoder/,
    /OneHotEncoder/,
    /get_dummies/,
    /StandardScaler/,
    /MinMaxScaler/,
    /RobustScaler/,
    /PolynomialFeatures/,
    /feature|特征/i,
    /train_test_split/
  ],
  eda: [/groupby/, /value_counts/, /\.corr\(/, /pivot_table/, /crosstab/, /hist\(/, /describe\(/],
  visualization: [/matplotlib/, /seaborn/, /\bplt\./, /\bsns\./, /\.plot\(/, /plotly/, /\bpx\./, /imshow/, /heatmap/],
  modeling: [
    /RandomForest/,
    /LinearRegression/,
    /LogisticRegression/,
    /DecisionTree/,
    /SVC|SVR|SVM/,
    /KMeans/,
    /XGB|LGBM|CatBoost/,
    /Prophet/,
    /ARIMA/,
    /statsmodels/,
    /tensorflow|keras|torch|pytorch/i,
    /model\s*=/
  ],
  training: [/\.fit\(/, /\btrain\(/, /fit_transform/, /epochs\s*=/],
  evaluation: [
    /accuracy_score/,
    /precision_score/,
    /recall_score/,
    /f1_score/,
    /classification_report/,
    /confusion_matrix/,
    /mean_squared_error/,
    /mean_absolute_error/,
    /r2_score/,
    /\bRMSE\b/i,
    /\bMAE\b/i,
    /\bMAPE\b/i,
    /\bR2\b/i,
    /score\(/
  ],
  prediction: [/\.predict\(/, /forecast/, /predict_proba/],
  conclusion: [/总结|结论|不足|展望|summary|conclusion/i]
};

const FLOW_ORDER = [
  "data_loading",
  "data_overview",
  "data_cleaning",
  "eda",
  "visualization",
  "feature_engineering",
  "modeling",
  "training",
  "evaluation",
  "prediction"
];

const MODEL_PATTERNS = [
  "RandomForestRegressor",
  "RandomForestClassifier",
  "LinearRegression",
  "LogisticRegression",
  "DecisionTreeRegressor",
  "DecisionTreeClassifier",
  "SVC",
  "SVR",
  "KMeans",
  "XGBRegressor",
  "XGBClassifier",
  "LGBMRegressor",
  "LGBMClassifier",
  "CatBoostRegressor",
  "CatBoostClassifier",
  "Prophet",
  "ARIMA",
  "SARIMAX"
];

const METRIC_PATTERNS = [
  "accuracy_score",
  "precision_score",
  "recall_score",
  "f1_score",
  "classification_report",
  "confusion_matrix",
  "mean_squared_error",
  "mean_absolute_error",
  "r2_score",
  "RMSE",
  "MAE",
  "MAPE",
  "R2"
];

export function parseNotebookContent(content, fileInfo = {}) {
  let raw;
  try {
    raw = JSON.parse(content);
  } catch {
    throw new Error("Notebook 文件不是合法 JSON，请重新导出 `.ipynb` 后上传。");
  }

  if (!Array.isArray(raw.cells)) {
    throw new Error("未检测到 Notebook cells 结构，文件可能已损坏。");
  }

  const cells = raw.cells.map((cell, index) => normalizeCell(cell, index + 1));
  const validCells = cells.filter((cell) => cell.source.trim().length > 0);
  const codeCells = cells.filter((cell) => cell.cell_type === "code");
  const markdownCells = cells.filter((cell) => cell.cell_type === "markdown");

  if (validCells.length === 0 || (codeCells.length === 0 && markdownCells.length === 0)) {
    throw new Error("未检测到有效代码或 Markdown 内容。");
  }

  const allSource = cells.map((cell) => cell.source).join("\n");
  const detectedModules = unique(cells.flatMap((cell) => cell.tags).filter((tag) => tag !== "unknown"));
  const summary = {
    fileName: fileInfo.name || "未命名 Notebook",
    fileSize: fileInfo.size || content.length,
    cellCount: cells.length,
    codeCellCount: codeCells.length,
    markdownCellCount: markdownCells.length,
    detectedModules,
    libraries: extractLibraries(allSource),
    models: extractNamedPatterns(allSource, MODEL_PATTERNS),
    metrics: extractNamedPatterns(allSource, METRIC_PATTERNS),
    datasets: extractDatasets(allSource),
    headings: extractMarkdownHeadings(markdownCells)
  };

  const flow = rebuildExperimentFlow(cells, summary);
  return { cells, summary, flow };
}

export function normalizeCell(cell, position) {
  const source = normalizeSource(cell.source);
  const cellType = cell.cell_type || "unknown";
  const tags = cellType === "code" ? classifySource(source) : classifyMarkdown(source);
  const outputsSummary = summarizeOutputs(cell.outputs || []);

  return {
    cell_id: `cell_${String(position).padStart(3, "0")}`,
    cell_type: cellType,
    execution_count: cell.execution_count ?? null,
    position,
    source,
    summary: summarizeCell(source, tags, cellType),
    tags,
    outputs_summary: outputsSummary,
    evidence_level: source.trim() ? "high" : "low"
  };
}

export function normalizeSource(source) {
  if (Array.isArray(source)) return source.join("");
  return typeof source === "string" ? source : "";
}

export function classifySource(source) {
  const matches = Object.entries(TAG_RULES)
    .filter(([tag, rules]) => tag !== "conclusion" && rules.some((rule) => rule.test(source)))
    .map(([tag]) => tag);

  return matches.length > 0 ? unique(matches) : ["unknown"];
}

export function classifyMarkdown(source) {
  if (TAG_RULES.conclusion.some((rule) => rule.test(source))) return ["conclusion"];
  if (/实验目的|实验内容|任务|要求/.test(source)) return ["conclusion"];
  return source.trim() ? ["conclusion"] : ["unknown"];
}

export function rebuildExperimentFlow(cells, summary = {}) {
  const steps = FLOW_ORDER.map((stepType) => {
    const related = cells.filter((cell) => cell.tags.includes(stepType));
    return {
      step_id: `step_${stepType}`,
      step_type: stepType,
      title: tagLabel(stepType),
      status: related.length > 0 ? "detected" : "missing",
      description: describeStep(stepType, related, summary),
      evidence_cells: related.map((cell) => cell.cell_id)
    };
  });

  return {
    title: inferTitle(summary),
    detected_step_count: steps.filter((step) => step.status === "detected").length,
    steps
  };
}

export function generateOutline({ reportType, projectName, topic, requirements }, analysis) {
  const title = topic?.trim() || analysis?.flow?.title || projectName || "实验报告";
  const requirementSections = extractRequirementSections(requirements);

  if (reportType === "course_paper") {
    return [
      `# ${title}课程论文`,
      "",
      "## 摘要",
      "## 关键词",
      "## 一、引言",
      "## 二、相关技术与方法",
      "## 三、数据来源与预处理",
      "## 四、实验设计",
      "## 五、实验结果与分析",
      "## 六、结论与展望",
      ...requirementSections
    ].join("\n");
  }

  return [
    `# ${title}实验报告`,
    "",
    "## 一、实验目的",
    "## 二、实验环境",
    "## 三、实验内容",
    "## 四、数据集说明",
    "## 五、实验原理与方法",
    "## 六、实验步骤",
    "### 6.1 数据读取",
    "### 6.2 数据预处理",
    "### 6.3 探索性数据分析",
    "### 6.4 特征工程",
    "### 6.5 模型构建与训练",
    "### 6.6 模型评估",
    "## 七、实验结果与分析",
    "## 八、实验总结与不足",
    ...requirementSections
  ].join("\n");
}

export function generateReport({ outline, projectName, reportType, style, requirements }, analysis) {
  const source = buildEvidenceSummary(analysis);
  const styleHint = styleText(style);
  const title = firstHeading(outline) || projectName || analysis.flow.title;

  if (reportType === "course_paper") {
    return coursePaperReport(title, source, styleHint, requirements);
  }

  return labReport(title, source, styleHint, requirements);
}

export function runQualityCheck(report, analysis, requirements = "") {
  const issues = [];
  const requiredSections = ["实验目的", "实验环境", "实验内容", "实验步骤", "实验结果", "总结"];

  requiredSections.forEach((section) => {
    if (!report.includes(section)) {
      issues.push(`缺少或未明显包含“${section}”相关章节。`);
    }
  });

  if (analysis.summary.models.length === 0 && /随机森林|线性回归|逻辑回归|SVM|KMeans|模型/.test(report)) {
    issues.push("报告中出现模型描述，但 Notebook 中未检测到明确模型类名，请人工确认。");
  }

  if (analysis.summary.metrics.length === 0 && /准确率|RMSE|MAE|R²|R2|F1|召回率|精确率/.test(report)) {
    issues.push("报告中出现评价指标描述，但 Notebook 中未检测到明确指标代码。");
  }

  if (requirements.trim()) {
    const keywords = extractRequirementKeywords(requirements);
    const uncovered = keywords.filter((keyword) => !report.includes(keyword));
    if (uncovered.length > 0) {
      issues.push(`实验要求中的关键词可能未覆盖：${uncovered.slice(0, 6).join("、")}。`);
    }
  }

  const missingSteps = analysis.flow.steps
    .filter((step) => step.status === "missing")
    .map((step) => step.title);
  if (missingSteps.length > 0) {
    issues.push(`Notebook 未检测到这些流程：${missingSteps.join("、")}；报告中相关内容应保持提示性表达。`);
  }

  return issues.length > 0 ? issues : ["未发现明显缺失。仍建议核对关键结论、数据来源和指标数值。"];
}

export function tagLabel(tagId) {
  return TAG_DEFINITIONS.find((tag) => tag.id === tagId)?.label || tagId;
}

function summarizeOutputs(outputs) {
  if (!Array.isArray(outputs) || outputs.length === 0) return [];

  return outputs.slice(0, 4).map((output) => {
    if (output.output_type === "stream") {
      return truncate(normalizeSource(output.text), 120) || "文本输出";
    }
    if (output.output_type === "error") {
      return `异常输出：${output.ename || "Error"}`;
    }
    if (output.data) {
      if (output.data["image/png"] || output.data["image/jpeg"]) return "包含图像输出";
      if (output.data["text/plain"]) return truncate(normalizeSource(output.data["text/plain"]), 120);
      if (output.data["text/html"]) return "包含 HTML/表格输出";
    }
    return output.output_type || "输出结果";
  });
}

function summarizeCell(source, tags, cellType) {
  if (!source.trim()) return "空单元";
  if (cellType === "markdown") return truncate(source.replace(/^#+\s*/gm, "").trim(), 80);

  const primary = tags[0];
  const snippets = {
    environment_setup: "导入依赖或配置实验环境",
    data_loading: "读取数据文件或加载数据集",
    data_overview: "查看数据结构与基本统计信息",
    data_cleaning: "处理缺失值、重复值或字段类型",
    feature_engineering: "进行特征构造、编码、标准化或数据划分",
    eda: "开展探索性数据分析",
    visualization: "绘制图表或可视化结果",
    modeling: "定义模型或算法对象",
    training: "训练模型或拟合数据",
    evaluation: "计算评价指标或输出评估结果",
    prediction: "生成预测结果",
    unknown: "代码功能暂未识别"
  };

  return snippets[primary] || "代码单元";
}

function describeStep(stepType, related, summary) {
  if (related.length === 0) return "未在 Notebook 中检测到对应代码，生成报告时应提示补充。";

  const ids = related.map((cell) => cell.cell_id).join("、");
  const hints = {
    data_loading: summary.datasets.length ? `检测到数据读取，可能涉及 ${summary.datasets.join("、")}。` : "检测到数据读取相关代码。",
    data_overview: "检测到数据结构、字段或统计摘要查看步骤。",
    data_cleaning: "检测到缺失值、重复值、字段转换或异常处理相关代码。",
    eda: "检测到分组统计、相关性或分布分析相关代码。",
    visualization: "检测到图表绘制或可视化输出。",
    feature_engineering: "检测到编码、标准化、特征构造或训练测试集划分。",
    modeling: summary.models.length ? `检测到模型或算法：${summary.models.join("、")}。` : "检测到模型构建相关代码。",
    training: "检测到模型拟合或训练步骤。",
    evaluation: summary.metrics.length ? `检测到评价指标：${summary.metrics.join("、")}。` : "检测到模型评估相关代码。",
    prediction: "检测到预测或 forecast 输出。"
  };

  return `${hints[stepType]}证据单元：${ids}。`;
}

function buildEvidenceSummary(analysis) {
  const detected = Object.fromEntries(analysis.flow.steps.map((step) => [step.step_type, step]));
  return {
    title: analysis.flow.title,
    libraries: analysis.summary.libraries,
    models: analysis.summary.models,
    metrics: analysis.summary.metrics,
    datasets: analysis.summary.datasets,
    headings: analysis.summary.headings,
    steps: detected,
    detectedModules: analysis.summary.detectedModules,
    cellCount: analysis.summary.cellCount,
    codeCellCount: analysis.summary.codeCellCount,
    markdownCellCount: analysis.summary.markdownCellCount
  };
}

function labReport(title, source, styleHint, requirements) {
  return [
    `# ${title}`,
    "",
    "## 一、实验目的",
    paragraph([
      "本报告根据上传的 Jupyter Notebook 自动整理实验过程。",
      source.headings.length ? `Notebook 中已有标题包括：${source.headings.slice(0, 5).join("、")}。` : "Notebook 中未检测到明确章节标题，因此实验目的需要用户结合课程要求进一步确认。",
      requirements.trim() ? `结合实验要求，报告需关注：${extractRequirementKeywords(requirements).slice(0, 8).join("、")}。` : "如有教师给出的实验目标，建议在此处补充。"
    ]),
    "",
    "## 二、实验环境",
    paragraph([
      `Notebook 共包含 ${source.cellCount} 个单元，其中代码单元 ${source.codeCellCount} 个，Markdown 单元 ${source.markdownCellCount} 个。`,
      source.libraries.length ? `代码中检测到的主要依赖包括：${source.libraries.join("、")}。` : "未检测到明确的 import 语句，建议补充 Python 版本与主要依赖库。",
      styleHint
    ]),
    "",
    "## 三、实验内容",
    paragraph([
      `从代码流程看，本次实验覆盖了 ${source.detectedModules.map(tagLabel).join("、") || "少量可识别步骤"}。`,
      "报告仅描述 Notebook 中可追溯的流程；未检测到的环节会以补充建议形式保留。"
    ]),
    "",
    "## 四、数据集说明",
    source.datasets.length
      ? paragraph([`Notebook 中检测到的数据读取对象包括：${source.datasets.join("、")}。`, evidenceLine(source.steps.data_loading)])
      : "此处未在 Notebook 中检测到明确的数据文件名或数据来源。建议补充数据集来源、样本规模、字段含义和目标变量。",
    "",
    "## 五、实验原理与方法",
    source.models.length
      ? paragraph([`代码中检测到的模型或算法包括：${source.models.join("、")}。`, "报告可以围绕这些方法说明其适用场景、输入特征、训练方式和评价指标。", evidenceLine(source.steps.modeling)])
      : "Notebook 中未检测到明确的模型类名。若本实验包含建模任务，建议补充所用算法、参数设置和选择原因；若只是 EDA 分析，可将本节改为分析方法说明。",
    "",
    "## 六、实验步骤",
    "",
    "### 6.1 数据读取",
    stepText(source.steps.data_loading, "实验首先读取原始数据，并为后续清洗、分析或建模提供输入。"),
    "",
    "### 6.2 数据预处理",
    stepText(source.steps.data_cleaning, "预处理阶段主要用于处理缺失值、重复样本、字段类型或异常记录，降低数据质量问题对分析结果的影响。"),
    "",
    "### 6.3 探索性数据分析",
    stepText(source.steps.eda, "探索性分析用于理解变量分布、类别占比、相关关系或分组差异。"),
    "",
    "### 6.4 特征工程",
    stepText(source.steps.feature_engineering, "特征工程阶段通常包括编码、标准化、特征构造或训练测试集划分。"),
    "",
    "### 6.5 模型构建与训练",
    stepText(
      source.steps.modeling.status === "detected" ? source.steps.modeling : source.steps.training,
      source.models.length
        ? `本实验检测到 ${source.models.join("、")} 等模型相关代码，并通过训练步骤拟合数据。`
        : "未检测到明确模型构建代码，若有建模内容请在此补充模型选择、参数设置和训练过程。"
    ),
    "",
    "### 6.6 模型评估",
    source.metrics.length
      ? stepText(source.steps.evaluation, `Notebook 中检测到 ${source.metrics.join("、")} 等评价指标，可用于说明模型效果。`)
      : "此处未在 Notebook 中检测到明确模型评估指标，建议补充 RMSE、MAE、R²、准确率、F1 等与任务类型匹配的指标。",
    "",
    "## 七、实验结果与分析",
    paragraph([
      source.steps.visualization.status === "detected" ? `Notebook 中检测到可视化相关代码。${evidenceLine(source.steps.visualization)}` : "未检测到明确可视化代码；如报告需要图表分析，建议补充图表截图或变量说明。",
      source.metrics.length ? `可以围绕 ${source.metrics.join("、")} 的输出解释模型表现，但具体数值需以 Notebook 运行结果为准。` : "未检测到可验证的指标数值，因此不应在报告中编造准确率、误差或排名结论。"
    ]),
    "",
    "## 八、实验总结与不足",
    paragraph([
      "本次报告初稿完成了 Notebook 流程的结构化整理，并保留了主要证据单元。",
      "当前版本没有执行用户代码，也不会推断 Notebook 中不存在的数据结果。",
      "后续建议补充数据来源、关键图表解释、指标数值和对异常结果的原因分析。"
    ])
  ].join("\n");
}

function coursePaperReport(title, source, styleHint, requirements) {
  return [
    `# ${title}`,
    "",
    "## 摘要",
    paragraph([
      `本文基于上传的 Notebook 对实验过程进行整理，Notebook 共包含 ${source.codeCellCount} 个代码单元和 ${source.markdownCellCount} 个 Markdown 单元。`,
      `从代码流程看，主要涉及 ${source.detectedModules.map(tagLabel).join("、") || "待确认实验流程"}。`,
      "本文结论部分仅依据 Notebook 中可追溯的代码与输出信息，不编造未检测到的实验结果。"
    ]),
    "",
    "## 关键词",
    [source.models[0], source.datasets[0], "Notebook", "实验报告生成"].filter(Boolean).slice(0, 4).join("；"),
    "",
    "## 一、引言",
    paragraph([
      requirements.trim() ? `实验要求中强调：${extractRequirementKeywords(requirements).slice(0, 8).join("、")}。` : "本节可结合课程背景补充研究问题和实验意义。",
      "Notebook 为本文提供了可追溯的实验流程，报告生成过程优先使用代码、Markdown 说明和输出摘要作为依据。"
    ]),
    "",
    "## 二、相关技术与方法",
    source.models.length
      ? paragraph([`代码中检测到 ${source.models.join("、")}，因此可围绕这些方法说明算法思想与适用场景。`, styleHint])
      : "未检测到明确模型方法。建议根据 Notebook 实际内容补充数据分析方法、统计方法或算法原理。",
    "",
    "## 三、数据来源与预处理",
    paragraph([
      source.datasets.length ? `检测到的数据读取对象包括：${source.datasets.join("、")}。` : "未检测到明确数据文件名，需补充数据来源和字段说明。",
      source.steps.data_cleaning.status === "detected" ? source.steps.data_cleaning.description : "未检测到明确清洗步骤，需说明是否存在缺失值、重复值或异常值处理。"
    ]),
    "",
    "## 四、实验设计",
    paragraph([
      `检测到的主要流程包括：${source.detectedModules.map(tagLabel).join("、") || "待人工确认"}。`,
      source.metrics.length ? `评价指标包括：${source.metrics.join("、")}。` : "未检测到明确评价指标，建议补充与任务匹配的指标。"
    ]),
    "",
    "## 五、实验结果与分析",
    paragraph([
      source.steps.visualization.status === "detected" ? source.steps.visualization.description : "未检测到明确可视化输出，图表分析需要用户补充。",
      source.metrics.length ? "实验结果分析应引用 Notebook 的实际输出数值，并说明指标变化原因。" : "由于未检测到指标数值，本节不生成虚构结果。"
    ]),
    "",
    "## 六、结论与展望",
    paragraph([
      "本文完成了对 Notebook 实验过程的结构化整理。",
      "不足之处在于当前初稿依赖静态代码识别，无法自动验证运行时结果。",
      "后续可补充图表解释、章节级重新生成和 Word 导出能力。"
    ])
  ].join("\n");
}

function stepText(step, fallback) {
  if (!step || step.status === "missing") {
    return `此处未在 Notebook 中检测到对应代码。${fallback}`;
  }
  return paragraph([fallback, step.description]);
}

function paragraph(sentences) {
  return sentences.filter(Boolean).join("");
}

function evidenceLine(step) {
  return step?.evidence_cells?.length ? `证据单元：${step.evidence_cells.join("、")}。` : "";
}

function styleText(style) {
  const text = {
    concise: "写作时应保持表述简洁，突出步骤和结果。",
    academic: "写作时应采用较正式的课程论文表达，避免口语化描述。",
    detailed: "写作时可增加步骤解释，便于初学者理解实验过程。"
  };
  return text[style] || text.concise;
}

function inferTitle(summary = {}) {
  const heading = summary.headings?.find(Boolean);
  if (heading) return heading.replace(/^#+\s*/, "");
  if (summary.models?.length) return `基于${summary.models[0]}的实验`;
  return "Notebook 实验";
}

function firstHeading(outline) {
  return outline
    .split("\n")
    .find((line) => line.startsWith("# "))
    ?.replace(/^#\s+/, "")
    .trim();
}

function extractLibraries(source) {
  const libs = [];
  for (const match of source.matchAll(/^\s*import\s+([a-zA-Z_][\w.]*)/gm)) libs.push(match[1].split(".")[0]);
  for (const match of source.matchAll(/^\s*from\s+([a-zA-Z_][\w.]*)\s+import/gm)) libs.push(match[1].split(".")[0]);
  return unique(libs).slice(0, 12);
}

function extractNamedPatterns(source, patterns) {
  const lowered = source.toLowerCase();
  return patterns.filter((pattern) => lowered.includes(pattern.toLowerCase()));
}

function extractDatasets(source) {
  const datasets = [];
  const regex = /read_(?:csv|excel|json|table)\(\s*["']([^"']+)["']/g;
  for (const match of source.matchAll(regex)) datasets.push(match[1].split("/").pop());
  return unique(datasets).slice(0, 8);
}

function extractMarkdownHeadings(markdownCells) {
  const headings = [];
  markdownCells.forEach((cell) => {
    for (const match of cell.source.matchAll(/^#{1,4}\s+(.+)$/gm)) {
      headings.push(match[1].trim());
    }
  });
  return unique(headings).slice(0, 10);
}

function extractRequirementSections(requirements = "") {
  if (!requirements.trim()) return [];
  const hasFormat = /格式|章节|报告|提交/.test(requirements);
  return hasFormat ? ["## 附：实验要求覆盖情况"] : [];
}

function extractRequirementKeywords(requirements = "") {
  return unique(
    requirements
      .replace(/[，。；：、,.!?\n\r]/g, " ")
      .split(/\s+/)
      .map((word) => word.trim())
      .filter((word) => word.length >= 2 && word.length <= 20)
      .filter((word) => !["实验", "报告", "要求", "完成", "说明", "进行"].includes(word))
  ).slice(0, 20);
}

function truncate(value, length) {
  const text = String(value || "").replace(/\s+/g, " ").trim();
  return text.length > length ? `${text.slice(0, length)}...` : text;
}

function unique(items) {
  return [...new Set(items.filter(Boolean))];
}
