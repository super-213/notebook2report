import assert from "node:assert/strict";
import {
  generateOutline,
  generateReport,
  parseNotebookContent,
  runQualityCheck
} from "../src/notebook.js";

const notebook = {
  cells: [
    {
      cell_type: "markdown",
      source: ["# 房价预测实验\n", "本实验使用随机森林模型完成房价预测。"]
    },
    {
      cell_type: "code",
      execution_count: 1,
      source: ["import pandas as pd\n", "from sklearn.ensemble import RandomForestRegressor\n"]
    },
    {
      cell_type: "code",
      execution_count: 2,
      source: ["df = pd.read_csv('housing.csv')\n", "df.head()\n", "df.describe()\n"]
    },
    {
      cell_type: "code",
      execution_count: 3,
      source: ["df = df.drop_duplicates()\n", "df['area'] = df['area'].fillna(df['area'].mean())\n"]
    },
    {
      cell_type: "code",
      execution_count: 4,
      source: [
        "from sklearn.model_selection import train_test_split\n",
        "X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2)\n",
        "model = RandomForestRegressor()\n",
        "model.fit(X_train, y_train)\n"
      ]
    },
    {
      cell_type: "code",
      execution_count: 5,
      source: [
        "from sklearn.metrics import mean_squared_error, r2_score\n",
        "pred = model.predict(X_test)\n",
        "rmse = mean_squared_error(y_test, pred)\n",
        "r2 = r2_score(y_test, pred)\n"
      ],
      outputs: [
        {
          output_type: "stream",
          text: "RMSE: 1.23 R2: 0.88"
        }
      ]
    }
  ],
  metadata: {},
  nbformat: 4,
  nbformat_minor: 5
};

const analysis = parseNotebookContent(JSON.stringify(notebook), {
  name: "housing.ipynb",
  size: 4096
});

assert.equal(analysis.summary.fileName, "housing.ipynb");
assert.equal(analysis.summary.codeCellCount, 5);
assert.ok(analysis.summary.datasets.includes("housing.csv"));
assert.ok(analysis.summary.models.includes("RandomForestRegressor"));
assert.ok(analysis.summary.metrics.includes("mean_squared_error"));

const detectedSteps = analysis.flow.steps.filter((step) => step.status === "detected").map((step) => step.step_type);
assert.ok(detectedSteps.includes("data_loading"));
assert.ok(detectedSteps.includes("data_cleaning"));
assert.ok(detectedSteps.includes("modeling"));
assert.ok(detectedSteps.includes("evaluation"));

const outline = generateOutline(
  {
    reportType: "lab_report",
    projectName: "房价预测实验报告",
    topic: "房价预测",
    requirements: "需要说明数据预处理、模型训练和模型评估，并按课程报告格式提交。"
  },
  analysis
);

assert.ok(outline.includes("## 六、实验步骤"));
assert.ok(outline.includes("## 附：实验要求覆盖情况"));

const report = generateReport(
  {
    outline,
    projectName: "房价预测实验报告",
    reportType: "lab_report",
    style: "academic",
    requirements: "需要说明数据预处理、模型训练和模型评估。"
  },
  analysis
);

assert.ok(report.includes("RandomForestRegressor"));
assert.ok(report.includes("housing.csv"));
assert.ok(report.includes("mean_squared_error"));
assert.ok(report.includes("证据单元"));

const issues = runQualityCheck(report, analysis, "需要说明数据预处理、模型训练和模型评估。");
assert.ok(Array.isArray(issues));
assert.ok(issues.length > 0);

assert.throws(() => parseNotebookContent("{ broken json"), /合法 JSON/);

console.log("notebook parser tests passed");
