# Notebook2Report

Notebook2Report v2.0 是一个课程实验报告和数据分析交付工作台：后端使用 FastAPI 保存项目、解析 Notebook、导入实验要求、调用 LLM/视觉模型、导出 Markdown/Word，并保留类似 Git 的报告版本历史；前端保持零构建静态页面。

## v2.0 范围

- 后端 FastAPI、项目服务和本地文件落盘。
- 支持 `.ipynb` 上传与解析，Notebook 已有输出视为可信实验结果。
- 支持实验要求 `.txt`、`.md`、`.docx`、`.pdf` 导入。
- 支持图表图片 `.png`、`.jpg`、`.jpeg` 上传；配置视觉模型后生成解释，无法识别或未配置时保留图片并写明跳过原因。
- 支持图表与报告章节关联，并允许编辑图表标题和说明。
- 支持 CSV 自动 EDA，输出字段类型、缺失值、基础统计、分布直方图、类别频数、相关性、目标字段分析、数据风险和图表建议。
- 支持解析结果编辑，用户可以修改代码单元摘要、分类标签、流程状态和证据单元。
- 支持报告证据追踪，按章节和段落列出 Notebook 证据单元和缺少依据的风险提示，并可保存复核状态和备注。
- 支持 Notebook 静态代码质量审查，检查可复现性、数据泄露、评估缺失、绝对路径和重复代码。
- 支持生成答辩 PPT 大纲、简历项目描述和面试讲解问题。
- 支持局部文本优化，选中报告文本后可按指令润色、扩写、压缩或调整语气。
- 支持中文 / 英文报告生成，以及项目级语言、风格、报告类型和模板设置。
- 支持实验报告、课程论文、项目总结和答辩讲稿的真实报告模板，同时支持自定义 Markdown 模板。
- 支持前端配置和检查 OpenAI 兼容大模型 API，并添加、激活、删除项目级 Skill 规范，让模型按指定输出风格生成或优化文本。
- 允许自动补充原理、算法背景和方法介绍；禁止编造 Notebook 或用户材料中不存在的数据、指标数值、实验结果和参考文献。
- 支持 Markdown / Word 导出；Word 导出包含封面、目录占位、标题层级、中文字体、1.5 倍行距、代码块样式和图表编号。
- 支持历史项目保存、全量删除、手动保存、自动保存、版本恢复和 unified diff 对比。

## 本地运行

建议使用 Python 3.12，并准备 Node.js/npm 用于运行 `package.json` 中的脚本入口。首次安装：

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r backend/requirements.txt
```

准备本地环境变量：

```bash
cp .env.example .env
```

`.env` 不是必须文件；没有配置 API Key 时，系统会使用本地保守模板生成报告。若需要加载 `.env`，可以手动 export，或使用支持 dotenv 的进程管理工具。

启动后端：

```bash
npm run api
```

启动前端：

```bash
npm run serve
```

然后打开：

```text
http://localhost:5173
```

前端默认连接：

```text
http://127.0.0.1:8000/api
```

## AI 配置

没有配置 API Key 时，系统使用保守模板生成，不会调用外部模型。可以在前端侧栏保存 OpenAI 兼容 Base URL、API Key、文本模型和视觉模型；配置会保存到本地项目数据，项目接口只返回脱敏状态。也可以复制 `.env.example` 后配置后端环境变量：

```bash
export OPENAI_API_KEY="..."
export N2R_TEXT_MODEL="gpt-4.1-mini"
export N2R_VISION_MODEL="gpt-4.1-mini"
```

如需 OpenAI 兼容网关：

```bash
export OPENAI_BASE_URL="https://your-compatible-endpoint/v1"
```

## 数据保存

默认数据目录：

```text
backend/data/
```

每个项目包含上传文件、项目元数据、报告版本和导出结果。点击“删除全部”或调用 `DELETE /api/projects/{project_id}` 会删除该项目目录下的全部数据。

## 测试

```bash
npm run test:all
```

测试覆盖：

- 前端本地 Notebook 解析、标签分类、流程重建、报告生成和质量检查。
- 后端 v2.0 闭环：项目创建、实验要求导入、Notebook 解析、解析编辑、图片章节绑定、CSV EDA、目标字段分析、报告生成、段落级证据追踪、证据复核、代码审查、交付物生成、模型配置脱敏和检查、Skill 管理、局部文本优化、英文报告、版本保存、版本对比、专业化 Word 导出和全量删除。
- 后端异常路径和安全约束：非法项目 ID、未解析 Notebook 生成报告、损坏 Notebook、错误上传类型、空 CSV、非法版本号和上传文件名目录逃逸防护。

## 架构

```text
index.html          v2.0 工作台页面
styles.css          响应式界面样式
src/app.js          前端 API 工作流、解析编辑、EDA 可视化、模型/Skill/证据管理、v2.0 面板、版本和导出交互
src/notebook.js     原 MVP 本地解析与测试保留
backend/app.py      FastAPI 应用入口和 CORS 配置
backend/routes.py   API 路由编排
backend/models.py   Pydantic 请求模型
backend/storage.py  项目、上传文件和版本存储
backend/notebook.py Notebook 解析、流程识别和关键词提取
backend/reports.py  报告生成、证据追踪、代码审查、交付物和 LLM 适配
backend/eda.py      CSV 自动 EDA
backend/export.py   实验要求解析和 Markdown / Word 导出
backend/config.py   模板、规则、运行配置和限制
backend/data/       本地项目数据，已加入 .gitignore
tests/              Node 与 pytest 测试
```
