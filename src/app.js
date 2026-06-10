const DEFAULT_TEMPLATE = `# {title}

## 一、实验目的
## 二、实验环境
## 三、实验内容
## 四、数据集说明
## 五、实验原理与方法
## 六、实验步骤
### 6.1 数据读取
### 6.2 数据预处理
### 6.3 探索性数据分析
### 6.4 特征工程
### 6.5 模型构建
### 6.6 模型训练
### 6.7 模型评估
## 七、实验结果与分析
## 八、实验总结与不足`;

const REPORT_TEMPLATES = {
  lab_report: DEFAULT_TEMPLATE,
  course_paper: `# {title}

## 摘要
## 关键词
## 一、引言
## 二、相关技术与方法
## 三、数据来源与预处理
## 四、实验设计
## 五、实验结果与分析
## 六、结论与展望`,
  project_summary: `# {title}

## 一、项目背景
## 二、数据说明
## 三、分析目标
## 四、分析流程
## 五、核心发现
## 六、模型与方法
## 七、结果解释
## 八、项目总结`,
  defense_script: `# {title}

## 一、开场介绍
## 二、任务背景
## 三、数据与方法
## 四、实验流程
## 五、结果展示
## 六、亮点与不足
## 七、答辩问答准备`
};

const state = {
  project: null,
  versions: [],
  autoSaveTimer: null,
  lastAutoSaved: ""
};

const els = {
  apiBase: document.querySelector("#apiBase"),
  projectSelect: document.querySelector("#projectSelect"),
  projectName: document.querySelector("#projectName"),
  reportType: document.querySelector("#reportType"),
  reportLanguage: document.querySelector("#reportLanguage"),
  writingStyle: document.querySelector("#writingStyle"),
  modelBaseUrl: document.querySelector("#modelBaseUrl"),
  modelApiKey: document.querySelector("#modelApiKey"),
  textModel: document.querySelector("#textModel"),
  visionModel: document.querySelector("#visionModel"),
  experimentTopic: document.querySelector("#experimentTopic"),
  requirements: document.querySelector("#requirements"),
  requirementsFile: document.querySelector("#requirementsFile"),
  imageFiles: document.querySelector("#imageFiles"),
  csvFile: document.querySelector("#csvFile"),
  fileInput: document.querySelector("#notebookFile"),
  chooseFileButton: document.querySelector("#chooseFileButton"),
  dropZone: document.querySelector("#dropZone"),
  uploadStatus: document.querySelector("#uploadStatus"),
  imageList: document.querySelector("#imageList"),
  summaryGrid: document.querySelector("#summaryGrid"),
  flowList: document.querySelector("#flowList"),
  cellTable: document.querySelector("#cellTable"),
  templateEditor: document.querySelector("#templateEditor"),
  outlineEditor: document.querySelector("#outlineEditor"),
  reportEditor: document.querySelector("#reportEditor"),
  markdownPreview: document.querySelector("#markdownPreview"),
  tocList: document.querySelector("#tocList"),
  qualityList: document.querySelector("#qualityList"),
  versionList: document.querySelector("#versionList"),
  baseVersion: document.querySelector("#baseVersion"),
  headVersion: document.querySelector("#headVersion"),
  diffPanel: document.querySelector("#diffPanel"),
  sectionTitle: document.querySelector("#sectionTitle"),
  sectionInstruction: document.querySelector("#sectionInstruction"),
  uploadCsvButton: document.querySelector("#uploadCsvButton"),
  saveSettingsButton: document.querySelector("#saveSettingsButton"),
  evidenceButton: document.querySelector("#evidenceButton"),
  codeReviewButton: document.querySelector("#codeReviewButton"),
  deliverablesButton: document.querySelector("#deliverablesButton"),
  saveModelConfigButton: document.querySelector("#saveModelConfigButton"),
  checkModelConfigButton: document.querySelector("#checkModelConfigButton"),
  saveSkillButton: document.querySelector("#saveSkillButton"),
  optimizeTextButton: document.querySelector("#optimizeTextButton"),
  optimizeInstruction: document.querySelector("#optimizeInstruction"),
  optimizeSkillSelect: document.querySelector("#optimizeSkillSelect"),
  skillName: document.querySelector("#skillName"),
  skillContent: document.querySelector("#skillContent"),
  skillList: document.querySelector("#skillList"),
  modelStatusPanel: document.querySelector("#modelStatusPanel"),
  imageBindingPanel: document.querySelector("#imageBindingPanel"),
  edaTargetSelect: document.querySelector("#edaTargetSelect"),
  applyEdaTargetButton: document.querySelector("#applyEdaTargetButton"),
  edaCharts: document.querySelector("#edaCharts"),
  edaPanel: document.querySelector("#edaPanel"),
  evidencePanel: document.querySelector("#evidencePanel"),
  codeReviewPanel: document.querySelector("#codeReviewPanel"),
  deliverablesPanel: document.querySelector("#deliverablesPanel")
};

init();

async function init() {
  els.apiBase.value = localStorage.getItem("notebook2report:apiBase") || els.apiBase.value;
  els.templateEditor.value = DEFAULT_TEMPLATE;
  bindEvents();
  await refreshProjects();
  renderPreview();
}

function bindEvents() {
  document.querySelectorAll(".step").forEach((button) => {
    button.addEventListener("click", () => showStep(button.dataset.step));
  });

  els.apiBase.addEventListener("change", () => {
    localStorage.setItem("notebook2report:apiBase", els.apiBase.value.trim());
    refreshProjects();
  });

  document.querySelector("#refreshButton").addEventListener("click", refreshProjects);
  document.querySelector("#createProjectButton").addEventListener("click", createProject);
  document.querySelector("#deleteProjectButton").addEventListener("click", deleteProject);
  els.reportType.addEventListener("change", () => {
    if (!els.templateEditor.value.trim() || Object.values(REPORT_TEMPLATES).includes(els.templateEditor.value.trim())) {
      els.templateEditor.value = REPORT_TEMPLATES[els.reportType.value] || DEFAULT_TEMPLATE;
    }
  });
  els.projectSelect.addEventListener("change", () => {
    if (els.projectSelect.value) loadProject(els.projectSelect.value);
  });

  els.chooseFileButton.addEventListener("click", () => els.fileInput.click());
  els.fileInput.addEventListener("change", (event) => handleNotebook(event.target.files[0]));

  ["dragenter", "dragover"].forEach((name) => {
    els.dropZone.addEventListener(name, (event) => {
      event.preventDefault();
      els.dropZone.classList.add("is-over");
    });
  });

  ["dragleave", "drop"].forEach((name) => {
    els.dropZone.addEventListener(name, (event) => {
      event.preventDefault();
      els.dropZone.classList.remove("is-over");
    });
  });

  els.dropZone.addEventListener("drop", (event) => handleNotebook(event.dataTransfer.files[0]));
  document.querySelector("#uploadRequirementsButton").addEventListener("click", uploadRequirements);
  document.querySelector("#uploadImagesButton").addEventListener("click", uploadImages);
  els.uploadCsvButton.addEventListener("click", uploadCsv);
  els.saveSettingsButton.addEventListener("click", saveSettings);
  els.saveModelConfigButton.addEventListener("click", saveModelConfig);
  els.checkModelConfigButton.addEventListener("click", checkModelConfig);
  els.saveSkillButton.addEventListener("click", saveSkill);
  els.applyEdaTargetButton.addEventListener("click", applyEdaTarget);
  document.querySelector("#buildOutlineButton").addEventListener("click", buildOutline);
  document.querySelector("#saveAnalysisButton").addEventListener("click", saveAnalysisEdits);
  document.querySelector("#buildOutlineButton2").addEventListener("click", buildOutline);
  document.querySelector("#generateReportButton").addEventListener("click", buildReport);
  document.querySelector("#qualityButton").addEventListener("click", renderQuality);
  els.evidenceButton.addEventListener("click", renderEvidence);
  document.querySelector("#saveButton").addEventListener("click", saveReport);
  document.querySelector("#downloadMdButton").addEventListener("click", () => exportReport("md"));
  document.querySelector("#downloadDocxButton").addEventListener("click", () => exportReport("docx"));
  document.querySelector("#compareButton").addEventListener("click", compareVersions);
  document.querySelector("#regenerateSectionButton").addEventListener("click", regenerateSection);
  els.codeReviewButton.addEventListener("click", renderCodeReview);
  els.deliverablesButton.addEventListener("click", renderDeliverables);
  els.optimizeTextButton.addEventListener("click", optimizeSelectedText);

  els.reportEditor.addEventListener("input", () => {
    renderPreview();
    renderToc();
    scheduleAutoSave();
  });
}

async function createProject() {
  try {
    setStatus("正在创建项目...");
    const project = await api("/projects", {
      method: "POST",
      body: JSON.stringify(settings())
    });
    state.project = project;
    els.projectSelect.value = project.project_id;
    await refreshProjects(false);
    renderProject();
    setStatus(`已创建项目：${project.project_name}`);
  } catch (error) {
    setStatus(error.message, true);
  }
}

async function loadProject(projectId) {
  try {
    state.project = await api(`/projects/${projectId}`);
    renderProject();
    await renderVersions();
    loadCurrentReport();
    setStatus(`已加载项目：${state.project.project_name}`);
  } catch (error) {
    setStatus(error.message, true);
  }
}

async function refreshProjects(clearSelection = true) {
  try {
    const result = await api("/projects");
    const current = clearSelection ? "" : state.project?.project_id || els.projectSelect.value;
    els.projectSelect.innerHTML = `<option value="">新建或选择项目</option>${result.projects
      .map((project) => `<option value="${project.project_id}">${escapeHtml(project.project_name)} · ${project.status}</option>`)
      .join("")}`;
    els.projectSelect.value = current;
  } catch (error) {
    setStatus(`后端不可用：${error.message}`, true);
  }
}

async function deleteProject() {
  if (!state.project) {
    setStatus("请先选择项目。", true);
    return;
  }
  if (!confirm("确认删除该项目的全部文件、版本和导出结果？")) return;
  try {
    await api(`/projects/${state.project.project_id}`, { method: "DELETE" });
    state.project = null;
    clearProjectView();
    await refreshProjects();
    setStatus("项目已全部删除。");
  } catch (error) {
    setStatus(error.message, true);
  }
}

async function ensureProject() {
  if (state.project) return state.project;
  await createProject();
  return state.project;
}

async function handleNotebook(file) {
  if (!file) return;
  try {
    await ensureProject();
    setStatus("正在上传并解析 Notebook...");
    await uploadRequirements({ silent: true });
    const data = new FormData();
    data.append("file", file);
    const result = await api(`/projects/${state.project.project_id}/files/notebook`, {
      method: "POST",
      body: data,
      rawBody: true
    });
    state.project.analysis = result.analysis;
    await uploadImages({ silent: true });
    await loadProject(state.project.project_id);
    renderAnalysis();
    showStep("analysis");
    setStatus(`解析完成：${file.name}`);
  } catch (error) {
    setStatus(error.message, true);
  }
}

async function uploadRequirements(options = {}) {
  if (!state.project && !options.silent) await ensureProject();
  if (!state.project) return;
  const file = els.requirementsFile.files[0];
  const text = els.requirements.value.trim();
  if (!file && !text) return;

  const data = new FormData();
  if (file) data.append("file", file);
  data.append("text", text);
  const result = await api(`/projects/${state.project.project_id}/files/requirements`, {
    method: "POST",
    body: data,
    rawBody: true
  });
  state.project.requirements = result.requirements;
  els.requirements.value = result.requirements;
  if (!options.silent) setStatus("实验要求已保存。");
}

async function uploadImages(options = {}) {
  if (!state.project && !options.silent) await ensureProject();
  if (!state.project || els.imageFiles.files.length === 0) return;
  const data = new FormData();
  [...els.imageFiles.files].forEach((file) => data.append("files", file));
  const result = await api(`/projects/${state.project.project_id}/files/images`, {
    method: "POST",
    body: data,
    rawBody: true
  });
  state.project.images = [...(state.project.images || []), ...result.images];
  renderImages();
  if (!options.silent) setStatus("图表图片已保存。");
}

async function uploadCsv(options = {}) {
  if (!state.project && !options.silent) await ensureProject();
  if (!state.project) return;
  const file = els.csvFile.files[0];
  if (!file) {
    if (!options.silent) setStatus("请选择 CSV 文件。", true);
    return;
  }
  try {
    const data = new FormData();
    data.append("file", file);
    const result = await api(`/projects/${state.project.project_id}/files/csv`, {
      method: "POST",
      body: data,
      rawBody: true
    });
    state.project.eda = result.eda;
    renderEda();
    showStep("v2");
    if (!options.silent) setStatus(`CSV EDA 完成：${file.name}`);
  } catch (error) {
    setStatus(error.message, true);
  }
}

async function saveSettings() {
  if (!state.project) await ensureProject();
  if (!state.project) return;
  try {
    state.project = await api(`/projects/${state.project.project_id}/settings`, {
      method: "PATCH",
      body: JSON.stringify({
        ...settings(),
        template_markdown: els.templateEditor.value || DEFAULT_TEMPLATE
      })
    });
    renderProject();
    setStatus("语言、风格和模板设置已保存。");
  } catch (error) {
    setStatus(error.message, true);
  }
}

async function saveModelConfig() {
  if (!state.project) await ensureProject();
  if (!state.project) return;
  try {
    const result = await api(`/projects/${state.project.project_id}/model-config`, {
      method: "PATCH",
      body: JSON.stringify({
        base_url: els.modelBaseUrl.value.trim(),
        api_key: els.modelApiKey.value.trim(),
        text_model: els.textModel.value.trim(),
        vision_model: els.visionModel.value.trim()
      })
    });
    state.project.model_config = result.model_config;
    els.modelApiKey.value = "";
    renderModelConfig();
    setStatus(result.model_config.api_key_configured ? "模型配置已保存。" : "模型配置已保存，但尚未配置 API Key。");
  } catch (error) {
    setStatus(error.message, true);
  }
}

async function checkModelConfig() {
  if (!state.project) await ensureProject();
  if (!state.project) return;
  try {
    const result = await api(`/projects/${state.project.project_id}/model-config/check`, { method: "POST" });
    state.project.model_config = result.model_config;
    renderModelStatus(result.checks);
    setStatus(result.ready ? "模型配置可用。" : "模型配置未完整，未配置时会使用保守模板。");
  } catch (error) {
    setStatus(error.message, true);
  }
}

async function saveSkill() {
  if (!state.project) await ensureProject();
  if (!state.project) return;
  try {
    const result = await api(`/projects/${state.project.project_id}/skills`, {
      method: "POST",
      body: JSON.stringify({
        name: els.skillName.value.trim() || "课程报告规范",
        content: els.skillContent.value.trim(),
        active: true
      })
    });
    state.project.skills = result.skills;
    els.skillContent.value = "";
    renderSkills();
    setStatus(`Skill 已添加：${result.skill.name}`);
  } catch (error) {
    setStatus(error.message, true);
  }
}

async function activateSkill(skillId) {
  if (!state.project || !skillId) return;
  try {
    const result = await api(`/projects/${state.project.project_id}/skills/${skillId}`, {
      method: "PATCH",
      body: JSON.stringify({ active: true })
    });
    state.project.skills = result.skills;
    renderSkills();
    setStatus("Skill 已设为激活。");
  } catch (error) {
    setStatus(error.message, true);
  }
}

async function deleteSkill(skillId) {
  if (!state.project || !skillId) return;
  try {
    const result = await api(`/projects/${state.project.project_id}/skills/${skillId}`, { method: "DELETE" });
    state.project.skills = result.skills;
    renderSkills();
    setStatus("Skill 已删除。");
  } catch (error) {
    setStatus(error.message, true);
  }
}

async function applyEdaTarget() {
  if (!state.project?.eda) {
    setStatus("请先上传 CSV 并完成 EDA。", true);
    return;
  }
  try {
    const result = await api(`/projects/${state.project.project_id}/eda/target`, {
      method: "PATCH",
      body: JSON.stringify({ target_column: els.edaTargetSelect.value })
    });
    state.project.eda = result.eda;
    renderEda();
    setStatus(`目标字段已设置：${result.eda.target_column || "无"}`);
  } catch (error) {
    setStatus(error.message, true);
  }
}

async function saveEvidenceReview(sectionTitle, paragraphId = "") {
  if (!state.project) return;
  const key = reviewDomKey(sectionTitle, paragraphId);
  const panel = document.querySelector(`[data-review-key="${key}"]`);
  if (!panel) return;
  try {
    const result = await api(`/projects/${state.project.project_id}/evidence/review`, {
      method: "PATCH",
      body: JSON.stringify({
        section_title: sectionTitle,
        paragraph_id: paragraphId,
        status: panel.querySelector(".review-status")?.value || "reviewed",
        note: panel.querySelector(".review-note")?.value || ""
      })
    });
    state.project.evidence_reviews = result.reviews;
    await renderEvidence();
    setStatus("证据复核状态已保存。");
  } catch (error) {
    setStatus(error.message, true);
  }
}

async function saveAnalysisEdits() {
  if (!state.project?.analysis) return;
  const cells = [...document.querySelectorAll("[data-cell-id]")]
    .map((row) => ({
      cell_id: row.dataset.cellId,
      summary: row.querySelector(".cell-summary-input")?.value || "",
      tags: splitCsv(row.querySelector(".cell-tags-input")?.value || "")
    }));
  const steps = [...document.querySelectorAll("[data-flow-step]")]
    .map((node) => ({
      step_type: node.dataset.flowStep,
      title: node.querySelector(".flow-title-input")?.value || "",
      status: node.querySelector(".flow-status-input")?.value || "missing",
      description: node.querySelector(".flow-description-input")?.value || "",
      evidence_cells: splitCsv(node.querySelector(".flow-evidence-input")?.value || "")
    }));
  try {
    const result = await api(`/projects/${state.project.project_id}/analysis`, {
      method: "PATCH",
      body: JSON.stringify({ cells, flow: { title: state.project.analysis.flow.title, steps } })
    });
    state.project.analysis = result.analysis;
    renderAnalysis();
    setStatus("解析分类和流程已保存。");
  } catch (error) {
    setStatus(error.message, true);
  }
}

async function saveImageBinding(imageId) {
  const panel = document.querySelector(`[data-image-id="${imageId}"]`);
  if (!state.project || !panel) return;
  try {
    const result = await api(`/projects/${state.project.project_id}/images/${imageId}`, {
      method: "PATCH",
      body: JSON.stringify({
        title: panel.querySelector(".image-title-input")?.value || "",
        description: panel.querySelector(".image-description-input")?.value || "",
        section_title: panel.querySelector(".image-section-input")?.value || ""
      })
    });
    state.project.images = (state.project.images || []).map((image) => (image.image_id === imageId ? result.image : image));
    renderImages();
    setStatus("图表章节关联已保存。");
  } catch (error) {
    setStatus(error.message, true);
  }
}

async function optimizeSelectedText() {
  if (!state.project || !els.reportEditor.value.trim()) return;
  const start = els.reportEditor.selectionStart;
  const end = els.reportEditor.selectionEnd;
  const selected = els.reportEditor.value.slice(start, end);
  if (!selected.trim()) {
    setStatus("请先在报告编辑器中选择一段文本。", true);
    return;
  }
  try {
    const result = await api(`/projects/${state.project.project_id}/text/optimize`, {
      method: "POST",
      body: JSON.stringify({
        selected_text: selected,
        instruction: els.optimizeInstruction.value.trim() || "润色这段文本",
        style: els.writingStyle.value,
        skill_id: els.optimizeSkillSelect.value
      })
    });
    els.reportEditor.setRangeText(result.optimized_text, start, end, "select");
    renderPreview();
    renderToc();
    scheduleAutoSave();
    setStatus("选中文本已优化并替换。");
  } catch (error) {
    setStatus(error.message, true);
  }
}

async function buildOutline() {
  if (!state.project?.analysis) {
    setStatus("请先上传并解析 Notebook。", true);
    showStep("upload");
    return;
  }
  try {
    const result = await api(`/projects/${state.project.project_id}/outline`, {
      method: "POST",
      body: JSON.stringify({ template_markdown: els.templateEditor.value })
    });
    state.project.outline = result.outline;
    els.outlineEditor.value = result.outline;
    showStep("outline");
    setStatus("大纲已生成。");
  } catch (error) {
    setStatus(error.message, true);
  }
}

async function buildReport() {
  if (!state.project?.analysis || !els.outlineEditor.value.trim()) return;
  try {
    setStatus("正在生成报告...");
    const result = await api(`/projects/${state.project.project_id}/report`, {
      method: "POST",
      body: JSON.stringify({ outline: els.outlineEditor.value, use_llm: true })
    });
    els.reportEditor.value = result.content_markdown;
    renderPreview();
    renderToc();
    await renderVersions();
    await renderQuality();
    showStep("editor");
    setStatus(`报告已生成并保存为 ${result.version.version_id}。`);
  } catch (error) {
    setStatus(error.message, true);
  }
}

async function saveReport() {
  if (!state.project || !els.reportEditor.value.trim()) return;
  try {
    const result = await api(`/projects/${state.project.project_id}/report/save`, {
      method: "POST",
      body: JSON.stringify({ content_markdown: els.reportEditor.value, message: "手动保存" })
    });
    state.lastAutoSaved = els.reportEditor.value;
    await renderVersions();
    setStatus(`已保存版本 ${result.version.version_id}。`);
  } catch (error) {
    setStatus(error.message, true);
  }
}

function scheduleAutoSave() {
  clearTimeout(state.autoSaveTimer);
  state.autoSaveTimer = setTimeout(autoSaveReport, 1800);
}

async function autoSaveReport() {
  if (!state.project || !els.reportEditor.value.trim()) return;
  if (els.reportEditor.value === state.lastAutoSaved) return;
  try {
    const result = await api(`/projects/${state.project.project_id}/report/save`, {
      method: "POST",
      body: JSON.stringify({ content_markdown: els.reportEditor.value, message: "自动保存草稿" })
    });
    state.lastAutoSaved = els.reportEditor.value;
    await renderVersions();
    setStatus(`自动保存：${result.version.version_id}`);
  } catch (error) {
    setStatus(`自动保存失败：${error.message}`, true);
  }
}

async function regenerateSection() {
  if (!state.project || !els.sectionTitle.value.trim()) {
    setStatus("请输入要重写的章节标题。", true);
    return;
  }
  try {
    const result = await api(`/projects/${state.project.project_id}/sections/regenerate`, {
      method: "POST",
      body: JSON.stringify({
        section_title: els.sectionTitle.value.trim(),
        instruction: els.sectionInstruction.value.trim(),
        style: els.writingStyle.value
      })
    });
    els.reportEditor.value = result.content_markdown;
    renderPreview();
    renderToc();
    await renderVersions();
    setStatus(`章节已重写并保存为 ${result.version.version_id}。`);
  } catch (error) {
    setStatus(error.message, true);
  }
}

async function renderQuality() {
  if (!state.project || !els.reportEditor.value.trim()) return;
  try {
    await saveReport();
    const result = await api(`/projects/${state.project.project_id}/quality`);
    els.qualityList.innerHTML = result.issues.map((issue) => `<div class="quality-item">${escapeHtml(issue)}</div>`).join("");
  } catch (error) {
    setStatus(error.message, true);
  }
}

async function renderEvidence() {
  if (!state.project?.analysis) {
    setStatus("请先上传并解析 Notebook。", true);
    return;
  }
  try {
    if (els.reportEditor.value.trim()) await saveReport();
    const result = await api(`/projects/${state.project.project_id}/evidence`);
    state.project.evidence = result;
    renderEvidencePanel();
    showStep("v2");
    setStatus("证据追踪已更新。");
  } catch (error) {
    setStatus(error.message, true);
  }
}

async function renderCodeReview() {
  if (!state.project?.analysis) {
    setStatus("请先上传并解析 Notebook。", true);
    return;
  }
  try {
    const result = await api(`/projects/${state.project.project_id}/code-review`);
    state.project.code_review = result;
    renderCodeReviewPanel();
    showStep("v2");
    setStatus("Notebook 代码审查完成。");
  } catch (error) {
    setStatus(error.message, true);
  }
}

async function renderDeliverables() {
  if (!state.project?.analysis) {
    setStatus("请先上传并解析 Notebook。", true);
    return;
  }
  try {
    const result = await api(`/projects/${state.project.project_id}/deliverables`);
    state.project.deliverables = result;
    renderDeliverablesPanel();
    showStep("v2");
    setStatus("PPT 大纲和简历描述已生成。");
  } catch (error) {
    setStatus(error.message, true);
  }
}

async function renderVersions() {
  if (!state.project) return;
  const result = await api(`/projects/${state.project.project_id}/versions`);
  state.versions = result.versions;
  els.versionList.innerHTML =
    state.versions
      .map(
        (version) => `
          <div class="version-item">
            <button type="button" data-version="${version.version_id}">${version.version_id}</button>
            <span>${escapeHtml(version.message)}<br>${new Date(version.created_at).toLocaleString()}</span>
          </div>
        `
      )
      .join("") || "<p>生成或保存报告后显示版本。</p>";
  els.versionList.querySelectorAll("button").forEach((button) => {
    button.addEventListener("click", () => restoreVersion(button.dataset.version));
  });
  const options = state.versions.map((version) => `<option value="${version.version_id}">${version.version_id}</option>`).join("");
  els.baseVersion.innerHTML = options;
  els.headVersion.innerHTML = options;
  if (state.versions.length > 1) {
    els.baseVersion.value = state.versions[state.versions.length - 2].version_id;
    els.headVersion.value = state.versions[state.versions.length - 1].version_id;
  }
}

async function restoreVersion(versionId) {
  if (!state.project || !versionId) return;
  try {
    const result = await api(`/projects/${state.project.project_id}/versions/${versionId}/restore`, { method: "POST" });
    els.reportEditor.value = result.content_markdown;
    renderPreview();
    renderToc();
    await renderVersions();
    setStatus(`已从 ${versionId} 恢复，并创建新版本。`);
  } catch (error) {
    setStatus(error.message, true);
  }
}

async function compareVersions() {
  if (!state.project || !els.baseVersion.value || !els.headVersion.value) return;
  try {
    const result = await api(`/projects/${state.project.project_id}/versions/${els.baseVersion.value}/compare/${els.headVersion.value}`);
    els.diffPanel.textContent = result.diff || "两个版本没有差异。";
  } catch (error) {
    setStatus(error.message, true);
  }
}

function exportReport(format) {
  if (!state.project) return;
  window.location.href = `${apiBase()}/projects/${state.project.project_id}/export?format=${format}`;
}

function renderProject() {
  if (!state.project) return;
  els.projectName.value = state.project.project_name || els.projectName.value;
  els.reportType.value = state.project.report_type || "lab_report";
  els.reportLanguage.value = state.project.language || "zh";
  els.writingStyle.value = state.project.style || "academic";
  els.experimentTopic.value = state.project.topic || "";
  els.requirements.value = state.project.requirements || "";
  els.templateEditor.value = state.project.template_markdown || DEFAULT_TEMPLATE;
  els.outlineEditor.value = state.project.outline || "";
  renderModelConfig();
  renderAnalysis();
  renderImages();
  renderV2();
  loadCurrentReport();
}

function loadCurrentReport() {
  const current = state.project?.current_version;
  if (!current || state.versions.length === 0) return;
  const version = state.versions.find((item) => item.version_id === current);
  if (version) {
    els.reportEditor.value = version.content_markdown;
    state.lastAutoSaved = version.content_markdown;
    renderPreview();
    renderToc();
  }
}

function renderAnalysis() {
  const analysis = state.project?.analysis;
  if (!analysis) return;
  const { summary, flow, cells } = analysis;
  els.summaryGrid.innerHTML = [
    metric(summary.cellCount, "全部单元"),
    metric(summary.codeCellCount, "代码单元"),
    metric(summary.markdownCellCount, "Markdown 单元"),
    metric(flow.detected_step_count, "识别流程")
  ].join("");

  els.flowList.innerHTML = flow.steps
    .map(
      (step) => `
        <div class="flow-item editable-flow ${step.status === "missing" ? "is-missing" : ""}" data-flow-step="${escapeHtml(step.step_type)}">
          <input class="flow-title-input" value="${escapeAttr(step.title)}" />
          <select class="flow-status-input">
            <option value="detected" ${step.status === "detected" ? "selected" : ""}>detected</option>
            <option value="missing" ${step.status === "missing" ? "selected" : ""}>missing</option>
          </select>
          <textarea class="flow-description-input" rows="3">${escapeHtml(step.description)}</textarea>
          <input class="flow-evidence-input" value="${escapeAttr((step.evidence_cells || []).join(", "))}" />
        </div>
      `
    )
    .join("");

  els.cellTable.innerHTML = cells
    .map(
      (cell) => `
        <tr data-cell-id="${escapeAttr(cell.cell_id)}">
          <td><strong>${cell.cell_id}</strong><br><span>${cell.cell_type}</span></td>
          <td><textarea class="cell-summary-input" rows="3">${escapeHtml(cell.summary)}</textarea></td>
          <td><input class="cell-tags-input" value="${escapeAttr(cell.tags.join(", "))}" /></td>
          <td>${escapeHtml((cell.outputs_summary[0] || cell.source.slice(0, 120)).trim())}</td>
        </tr>
      `
    )
    .join("");
}

function renderImages() {
  const images = state.project?.images || [];
  els.imageList.innerHTML = images
    .map(
      (image) => `
        <div class="image-item">
          <strong>${escapeHtml(image.file_name)}</strong>
          <span>${image.status === "explained" ? escapeHtml(image.description) : `已跳过解释：${escapeHtml(image.reason)}`}</span>
        </div>
      `
    )
    .join("");
  renderImageBinding();
}

function renderImageBinding() {
  const images = state.project?.images || [];
  if (!images.length) {
    els.imageBindingPanel.innerHTML = "<p>上传图表图片后可绑定到报告章节，并编辑标题和说明。</p>";
    return;
  }
  els.imageBindingPanel.innerHTML = images
    .map(
      (image) => `
        <div class="dense-item" data-image-id="${escapeAttr(image.image_id)}">
          <strong>${escapeHtml(image.file_name)}</strong>
          <input class="image-section-input" placeholder="关联章节，例如：七、实验结果与分析" value="${escapeAttr(image.section_title || "")}" />
          <input class="image-title-input" placeholder="图表标题" value="${escapeAttr(image.title || image.file_name)}" />
          <textarea class="image-description-input" rows="3" placeholder="图表说明">${escapeHtml(image.description || "")}</textarea>
          <button class="ghost-button full-button" type="button" data-save-image="${escapeAttr(image.image_id)}">保存图表关联</button>
        </div>
      `
    )
    .join("");
  els.imageBindingPanel.querySelectorAll("[data-save-image]").forEach((button) => {
    button.addEventListener("click", () => saveImageBinding(button.dataset.saveImage));
  });
}

function renderV2() {
  renderModelConfig();
  renderSkills();
  renderImageBinding();
  renderEda();
  renderEvidencePanel();
  renderCodeReviewPanel();
  renderDeliverablesPanel();
}

function renderEda() {
  const eda = state.project?.eda;
  if (!eda) {
    els.edaPanel.innerHTML = "<p>上传 CSV 后显示字段概览、缺失值、相关性和图表建议。</p>";
    els.edaTargetSelect.innerHTML = `<option value="">选择目标字段</option>`;
    els.edaCharts.innerHTML = "";
    return;
  }
  els.edaTargetSelect.innerHTML = `<option value="">不设置目标字段</option>${(eda.columns || [])
    .map((column) => `<option value="${escapeAttr(column.name)}" ${eda.target_column === column.name ? "selected" : ""}>${escapeHtml(column.name)}</option>`)
    .join("")}`;
  const columns = (eda.columns || [])
    .slice(0, 8)
    .map((column) => {
      const detail =
        column.type === "numeric"
          ? `均值 ${formatValue(column.mean)}，范围 ${formatValue(column.min)} - ${formatValue(column.max)}`
          : `Top：${(column.top_values || []).map((item) => `${item.value}(${item.count})`).join("、") || "无"}`;
      return `<div class="dense-item"><strong>${escapeHtml(column.name)}</strong><span>${escapeHtml(column.type)} · 缺失 ${column.missing_count} · ${escapeHtml(detail)}</span></div>`;
    })
    .join("");
  const charts = (eda.chart_suggestions || []).map((item) => `<span class="tag-pill">${escapeHtml(item.title)}</span>`).join("");
  els.edaPanel.innerHTML = `
    <div class="metric inline-metric"><strong>${eda.row_count}</strong><span>行数据</span></div>
    <p>${escapeHtml(eda.summary)}</p>
    ${renderTargetAnalysis(eda.target_analysis)}
    <div class="dense-stack">${columns}</div>
    <h5>图表建议</h5>
    <div class="tag-list">${charts}</div>
  `;
  els.edaCharts.innerHTML = renderEdaCharts(eda);
}

function renderModelConfig() {
  const config = state.project?.model_config || {};
  els.modelBaseUrl.value = config.base_url || "";
  els.textModel.value = config.text_model || els.textModel.value || "gpt-4.1-mini";
  els.visionModel.value = config.vision_model || els.visionModel.value || "gpt-4.1-mini";
  els.modelApiKey.placeholder = config.api_key_configured ? "已配置，留空保留" : "留空则使用环境变量或不调用模型";
  renderModelStatus();
}

function renderModelStatus(checks = null) {
  const config = state.project?.model_config || {};
  const items =
    checks ||
    [
      { name: "API Key", status: config.api_key_configured ? "ok" : "missing", message: config.api_key_configured ? "已配置" : "未配置" },
      { name: "文本模型", status: config.text_model ? "ok" : "missing", message: config.text_model || "未设置" },
      { name: "视觉模型", status: config.vision_model ? "ok" : "missing", message: config.vision_model || "未设置" },
      { name: "兼容端点", status: config.base_url ? "ok" : "default", message: config.base_url || "默认端点" }
    ];
  els.modelStatusPanel.innerHTML = items
    .map(
      (item) => `
        <div class="dense-item status-${item.status}">
          <strong>${escapeHtml(item.name)}</strong>
          <span>${escapeHtml(item.message)}</span>
        </div>
      `
    )
    .join("");
}

function renderSkills() {
  const skills = state.project?.skills || [];
  els.optimizeSkillSelect.innerHTML = `<option value="">使用当前激活 Skill</option>${skills
    .map((skill) => `<option value="${escapeAttr(skill.skill_id)}">${escapeHtml(skill.name)}${skill.active ? " · active" : ""}</option>`)
    .join("")}`;
  els.skillList.innerHTML =
    skills
      .slice()
      .reverse()
      .map(
        (skill) => `
          <div class="dense-item">
            <strong>${escapeHtml(skill.name)}${skill.active ? " · active" : ""}</strong>
            <span>${escapeHtml(skill.content.slice(0, 180))}</span>
            <div class="button-row">
              <button class="ghost-button" type="button" data-activate-skill="${escapeAttr(skill.skill_id)}">激活</button>
              <button class="ghost-button" type="button" data-delete-skill="${escapeAttr(skill.skill_id)}">删除</button>
            </div>
          </div>
        `
      )
      .join("") || "<p>添加 Skill 后，报告生成和局部优化会按该规范输出。</p>";
  els.skillList.querySelectorAll("[data-activate-skill]").forEach((button) => {
    button.addEventListener("click", () => activateSkill(button.dataset.activateSkill));
  });
  els.skillList.querySelectorAll("[data-delete-skill]").forEach((button) => {
    button.addEventListener("click", () => deleteSkill(button.dataset.deleteSkill));
  });
}

function renderEvidencePanel() {
  const evidence = state.project?.evidence;
  if (!evidence) {
    els.evidencePanel.innerHTML = "<p>点击“证据追踪”后，按章节显示证据单元和风险提示。</p>";
    return;
  }
  els.evidencePanel.innerHTML = (evidence.sections || [])
    .map(
      (section) => `
        <div class="dense-item ${section.status === "needs_review" ? "is-warning" : ""}">
          <strong>${escapeHtml(section.section_title)}</strong>
          <span>证据：${escapeHtml((section.evidence_cells || []).join("、") || "待确认")}</span>
          ${(section.risk_flags || []).map((flag) => `<em>${escapeHtml(flag)}</em>`).join("")}
          ${renderReviewControls(section.section_title, "", section.review)}
          <div class="paragraph-evidence">
            ${(section.paragraphs || [])
              .map(
                (paragraph) => `
                  <div data-review-key="${reviewDomKey(section.section_title, paragraph.paragraph_id)}">
                    <span>${escapeHtml(paragraph.text)}</span>
                    <small>段落证据：${escapeHtml((paragraph.evidence_cells || []).join("、") || "待确认")}</small>
                    ${renderReviewControls(section.section_title, paragraph.paragraph_id, paragraph.review)}
                  </div>
                `
              )
              .join("")}
          </div>
        </div>
      `
    )
    .join("");
  els.evidencePanel.querySelectorAll("[data-save-review]").forEach((button) => {
    button.addEventListener("click", () => saveEvidenceReview(button.dataset.sectionTitle, button.dataset.paragraphId || ""));
  });
}

function renderCodeReviewPanel() {
  const review = state.project?.code_review;
  if (!review) {
    els.codeReviewPanel.innerHTML = "<p>点击“代码审查”后，检查可复现性、数据泄露、评估缺失和路径可移植性。</p>";
    return;
  }
  els.codeReviewPanel.innerHTML = `
    <div class="metric inline-metric"><strong>${review.score}</strong><span>质量分</span></div>
    <p>${escapeHtml(review.summary)}</p>
    <div class="dense-stack">
      ${(review.findings || [])
        .map(
          (item) => `
            <div class="dense-item severity-${item.severity}">
              <strong>${escapeHtml(item.title)}</strong>
              <span>${escapeHtml(item.message)}</span>
            </div>
          `
        )
        .join("") || "<div class=\"dense-item\"><strong>未发现明显问题</strong><span>仍建议人工核对关键结论。</span></div>"}
    </div>
  `;
}

function renderDeliverablesPanel() {
  const data = state.project?.deliverables;
  if (!data) {
    els.deliverablesPanel.innerHTML = "<p>点击“生成交付物”后，生成答辩 PPT 大纲、简历项目描述和面试问题。</p>";
    return;
  }
  els.deliverablesPanel.innerHTML = `
    <h5>简历描述</h5>
    <p>${escapeHtml(data.resume_description)}</p>
    <h5>PPT 大纲</h5>
    <div class="dense-stack">
      ${(data.ppt_outline || [])
        .map((slide) => `<div class="dense-item"><strong>${slide.slide}. ${escapeHtml(slide.title)}</strong><span>${escapeHtml((slide.bullets || []).join(" / "))}</span></div>`)
        .join("")}
    </div>
    <h5>面试问题</h5>
    <div class="dense-stack">${(data.interview_questions || []).map((q) => `<div class="dense-item"><span>${escapeHtml(q)}</span></div>`).join("")}</div>
  `;
}

function renderTargetAnalysis(target) {
  if (!target) return "";
  return `
    <h5>目标字段分析</h5>
    <div class="dense-item">
      <strong>${escapeHtml(target.target_column)} · ${escapeHtml(target.target_type)}</strong>
      <span>建议指标：${escapeHtml((target.recommended_metrics || []).join("、"))}</span>
      ${(target.related_fields || []).map((item) => `<em>${escapeHtml(item.field)} 相关性 ${escapeHtml(item.correlation)}</em>`).join("")}
      ${(target.warnings || []).map((item) => `<span>${escapeHtml(item)}</span>`).join("")}
    </div>
  `;
}

function renderEdaCharts(eda) {
  const numeric = (eda.columns || []).filter((column) => column.type === "numeric" && column.histogram?.length).slice(0, 2);
  const categorical = (eda.columns || []).filter((column) => column.type === "categorical" && column.top_values?.length).slice(0, 2);
  const correlations = eda.correlations || [];
  return [
    ...numeric.map((column) => chartBlock(`${column.name} 分布`, renderBars(column.histogram, "label", "count"))),
    ...categorical.map((column) => chartBlock(`${column.name} 频数`, renderBars(column.top_values, "value", "count"))),
    correlations.length ? chartBlock("强相关字段", renderCorrelationBars(correlations.slice(0, 6))) : ""
  ].join("");
}

function chartBlock(title, body) {
  return `<section class="chart-block"><h5>${escapeHtml(title)}</h5>${body}</section>`;
}

function renderBars(items, labelKey, valueKey) {
  const max = Math.max(...items.map((item) => Number(item[valueKey]) || 0), 1);
  return `<div class="bar-chart">${items
    .map((item) => {
      const value = Number(item[valueKey]) || 0;
      const width = Math.max(4, (value / max) * 100);
      return `
        <div class="bar-row">
          <span>${escapeHtml(item[labelKey])}</span>
          <div><i style="width:${width}%"></i></div>
          <strong>${escapeHtml(value)}</strong>
        </div>
      `;
    })
    .join("")}</div>`;
}

function renderCorrelationBars(items) {
  return `<div class="bar-chart">${items
    .map((item) => {
      const value = Math.abs(Number(item.correlation) || 0);
      const width = Math.max(4, value * 100);
      return `
        <div class="bar-row">
          <span>${escapeHtml(`${item.left}/${item.right}`)}</span>
          <div><i style="width:${width}%"></i></div>
          <strong>${escapeHtml(item.correlation)}</strong>
        </div>
      `;
    })
    .join("")}</div>`;
}

function renderReviewControls(sectionTitle, paragraphId, review = {}) {
  const key = reviewDomKey(sectionTitle, paragraphId);
  return `
    <div class="review-controls" data-review-key="${key}">
      <select class="review-status">
        ${["reviewed", "pending", "ignored"].map((status) => `<option value="${status}" ${review?.status === status ? "selected" : ""}>${status}</option>`).join("")}
      </select>
      <input class="review-note" placeholder="复核备注" value="${escapeAttr(review?.note || "")}" />
      <button class="ghost-button" type="button" data-save-review data-section-title="${escapeAttr(sectionTitle)}" data-paragraph-id="${escapeAttr(paragraphId)}">保存复核</button>
    </div>
  `;
}

function reviewDomKey(sectionTitle, paragraphId) {
  return btoa(unescape(encodeURIComponent(`${sectionTitle}::${paragraphId}`))).replace(/=/g, "");
}

function renderPreview() {
  els.markdownPreview.innerHTML = markdownToHtml(els.reportEditor.value || "");
}

function renderToc() {
  const headings = (els.reportEditor.value || "")
    .split("\n")
    .filter((line) => /^#{1,3}\s+/.test(line))
    .map((line) => line.replace(/^#{1,3}\s+/, ""));

  els.tocList.innerHTML =
    headings.map((heading) => `<button class="toc-link" type="button">${escapeHtml(heading)}</button>`).join("") ||
    "<p>生成报告后显示目录。</p>";
}

function clearProjectView() {
  els.projectSelect.value = "";
  els.summaryGrid.innerHTML = "";
  els.flowList.innerHTML = "";
  els.cellTable.innerHTML = "";
  els.outlineEditor.value = "";
  els.reportEditor.value = "";
  els.qualityList.innerHTML = "";
  els.versionList.innerHTML = "";
  els.diffPanel.textContent = "";
  els.imageList.innerHTML = "";
  renderV2();
  renderPreview();
  renderToc();
  showStep("upload");
}

function showStep(step) {
  document.querySelectorAll(".workspace-section").forEach((section) => {
    section.classList.toggle("is-visible", section.id === step);
  });
  document.querySelectorAll(".step").forEach((button) => {
    button.classList.toggle("is-active", button.dataset.step === step);
  });
}

function settings() {
  return {
    project_name: els.projectName.value.trim() || "机器学习实验报告",
    report_type: els.reportType.value,
    language: els.reportLanguage.value,
    style: els.writingStyle.value,
    topic: els.experimentTopic.value.trim(),
    template_markdown: els.templateEditor.value || DEFAULT_TEMPLATE
  };
}

async function api(path, options = {}) {
  const headers = options.rawBody ? {} : { "Content-Type": "application/json" };
  const response = await fetch(`${apiBase()}${path}`, {
    method: options.method || "GET",
    headers,
    body: options.body
  });
  if (!response.ok) {
    let message = `HTTP ${response.status}`;
    try {
      const error = await response.json();
      message = error.detail || message;
    } catch {
      message = await response.text();
    }
    throw new Error(message);
  }
  return response.json();
}

function apiBase() {
  return els.apiBase.value.trim().replace(/\/$/, "");
}

function setStatus(message, isError = false) {
  els.uploadStatus.textContent = message;
  els.uploadStatus.classList.toggle("is-error", isError);
}

function metric(value, label) {
  return `<div class="metric"><strong>${value}</strong><span>${label}</span></div>`;
}

function formatValue(value) {
  if (value === null || value === undefined || value === "") return "无";
  return Number.isFinite(Number(value)) ? Number(value).toFixed(2).replace(/\.00$/, "") : String(value);
}

function splitCsv(value) {
  return String(value || "")
    .split(/[,，、\s]+/)
    .map((item) => item.trim())
    .filter(Boolean);
}

function markdownToHtml(markdown) {
  const lines = escapeHtml(markdown).split("\n");
  let inCode = false;

  return lines
    .map((line) => {
      if (line.startsWith("```")) {
        inCode = !inCode;
        return inCode ? "<pre><code>" : "</code></pre>";
      }
      if (inCode) return `${line}\n`;
      if (line.startsWith("# ")) return `<h1>${line.slice(2)}</h1>`;
      if (line.startsWith("## ")) return `<h2>${line.slice(3)}</h2>`;
      if (line.startsWith("### ")) return `<h3>${line.slice(4)}</h3>`;
      if (line.startsWith("- ")) return `<li>${line.slice(2)}</li>`;
      if (!line.trim()) return "";
      return `<p>${line}</p>`;
    })
    .join("");
}

function escapeHtml(value) {
  return String(value || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function escapeAttr(value) {
  return escapeHtml(value).replace(/'/g, "&#39;");
}
