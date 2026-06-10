from __future__ import annotations

import os
import re
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parent.parent
DATA_ROOT = Path(os.getenv("N2R_DATA_DIR", APP_ROOT / "backend" / "data"))
MAX_NOTEBOOK_SIZE = 20 * 1024 * 1024
MAX_SUPPORTING_FILE_SIZE = 25 * 1024 * 1024

DEFAULT_TEMPLATE = """# {title}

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
## 八、实验总结与不足
"""

REPORT_TEMPLATES = {
    "lab_report": DEFAULT_TEMPLATE,
    "course_paper": """# {title}

## 摘要
## 关键词
## 一、引言
## 二、相关技术与方法
## 三、数据来源与预处理
## 四、实验设计
## 五、实验结果与分析
## 六、结论与展望
""",
    "project_summary": """# {title}

## 一、项目背景
## 二、数据说明
## 三、分析目标
## 四、分析流程
## 五、核心发现
## 六、模型与方法
## 七、结果解释
## 八、项目总结
""",
    "defense_script": """# {title}

## 一、开场介绍
## 二、任务背景
## 三、数据与方法
## 四、实验流程
## 五、结果展示
## 六、亮点与不足
## 七、答辩问答准备
""",
}

TAG_RULES: dict[str, list[re.Pattern[str]]] = {
    "environment_setup": [
        re.compile(r"\bimport\s+[a-zA-Z_]"),
        re.compile(r"\bfrom\s+[a-zA-Z_][\w.]*\s+import\b"),
        re.compile(r"pip\s+install"),
        re.compile(r"conda\s+install"),
    ],
    "data_loading": [
        re.compile(r"read_csv"),
        re.compile(r"read_excel"),
        re.compile(r"read_json"),
        re.compile(r"read_table"),
        re.compile(r"load_dataset"),
        re.compile(r"pd\.read_"),
    ],
    "data_overview": [
        re.compile(r"\.head\("),
        re.compile(r"\.info\("),
        re.compile(r"\.describe\("),
        re.compile(r"\.shape\b"),
        re.compile(r"\.columns\b"),
    ],
    "data_cleaning": [
        re.compile(r"isnull|isna|notnull|dropna|fillna|duplicated|drop_duplicates|astype\(|outlier|异常值", re.I),
    ],
    "feature_engineering": [
        re.compile(r"LabelEncoder|OneHotEncoder|get_dummies|StandardScaler|MinMaxScaler|RobustScaler|PolynomialFeatures"),
        re.compile(r"feature|特征|train_test_split", re.I),
    ],
    "eda": [
        re.compile(r"groupby|value_counts|\.corr\(|pivot_table|crosstab|hist\(|describe\("),
    ],
    "visualization": [
        re.compile(r"matplotlib|seaborn|\bplt\.|\bsns\.|\.plot\(|plotly|\bpx\.|imshow|heatmap"),
    ],
    "modeling": [
        re.compile(r"RandomForest|LinearRegression|LogisticRegression|DecisionTree|SVC|SVR|SVM|KMeans"),
        re.compile(r"XGB|LGBM|CatBoost|Prophet|ARIMA|statsmodels|tensorflow|keras|torch|pytorch|model\s*=", re.I),
    ],
    "training": [
        re.compile(r"\.fit\(|\btrain\(|fit_transform|epochs\s*="),
    ],
    "evaluation": [
        re.compile(r"accuracy_score|precision_score|recall_score|f1_score|classification_report|confusion_matrix"),
        re.compile(r"mean_squared_error|mean_absolute_error|r2_score|\bRMSE\b|\bMAE\b|\bMAPE\b|\bR2\b|score\(", re.I),
    ],
    "prediction": [
        re.compile(r"\.predict\(|forecast|predict_proba"),
    ],
}

TAG_LABELS = {
    "environment_setup": "环境配置",
    "data_loading": "数据读取",
    "data_overview": "数据概览",
    "data_cleaning": "数据清洗",
    "feature_engineering": "特征工程",
    "eda": "探索性数据分析",
    "visualization": "可视化",
    "modeling": "模型构建",
    "training": "模型训练",
    "evaluation": "模型评估",
    "prediction": "预测输出",
    "conclusion": "结论总结",
    "unknown": "未识别",
}

FLOW_ORDER = [
    "data_loading",
    "data_overview",
    "data_cleaning",
    "eda",
    "visualization",
    "feature_engineering",
    "modeling",
    "training",
    "evaluation",
    "prediction",
]

MODEL_PATTERNS = [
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
    "SARIMAX",
]

METRIC_PATTERNS = [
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
    "R2",
]

