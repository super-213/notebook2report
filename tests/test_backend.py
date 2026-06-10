import json

from fastapi.testclient import TestClient

import backend.app as app_module
import backend.config as config_module


def sample_notebook():
    return {
        "cells": [
            {"cell_type": "markdown", "source": ["# 房价预测实验\n"]},
            {
                "cell_type": "code",
                "execution_count": 1,
                "source": ["import pandas as pd\n", "from sklearn.ensemble import RandomForestRegressor\n"],
            },
            {
                "cell_type": "code",
                "execution_count": 2,
                "source": ["df = pd.read_csv('housing.csv')\n", "df.head()\n", "df.describe()\n"],
            },
            {
                "cell_type": "code",
                "execution_count": 3,
                "source": ["model = RandomForestRegressor()\n", "model.fit(X_train, y_train)\n"],
            },
            {
                "cell_type": "code",
                "execution_count": 4,
                "source": ["pred = model.predict(X_test)\n", "print('RMSE: 1.23')\n"],
                "outputs": [{"output_type": "stream", "text": "RMSE: 1.23"}],
            },
        ],
        "metadata": {},
        "nbformat": 4,
        "nbformat_minor": 5,
    }


def make_client(tmp_path, monkeypatch):
    monkeypatch.setattr(config_module, "DATA_ROOT", tmp_path)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    return TestClient(app_module.app)


def create_project(client, name="异常路径测试"):
    response = client.post("/api/projects", json={"project_name": name})
    assert response.status_code == 200
    return response.json()["project_id"]


def test_v1_backend_flow(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)

    created = client.post("/api/projects", json={"project_name": "房价预测"}).json()
    project_id = created["project_id"]

    requirements = client.post(
        f"/api/projects/{project_id}/files/requirements",
        data={"text": "需要说明数据集、随机森林模型和 RMSE 指标。"},
    )
    assert requirements.status_code == 200
    assert "随机森林模型" in requirements.json()["requirements"]

    notebook_bytes = json.dumps(sample_notebook()).encode("utf-8")
    uploaded = client.post(
        f"/api/projects/{project_id}/files/notebook",
        files={"file": ("housing.ipynb", notebook_bytes, "application/json")},
    )
    assert uploaded.status_code == 200
    analysis = uploaded.json()["analysis"]
    assert analysis["summary"]["datasets"] == ["housing.csv"]
    assert "RandomForestRegressor" in analysis["summary"]["models"]
    assert "RMSE: 1.23" in json.dumps(analysis["cells"], ensure_ascii=False)

    image = client.post(
        f"/api/projects/{project_id}/files/images",
        files={"files": ("chart.png", b"not-really-a-png", "image/png")},
    )
    assert image.status_code == 200
    image_id = image.json()["images"][0]["image_id"]
    assert image.json()["images"][0]["status"] == "skipped"

    image_update = client.patch(
        f"/api/projects/{project_id}/images/{image_id}",
        json={"title": "误差图", "description": "展示模型误差。", "section_title": "五、实验结果与分析"},
    )
    assert image_update.status_code == 200
    assert image_update.json()["image"]["section_title"] == "五、实验结果与分析"

    analysis_update = client.patch(
        f"/api/projects/{project_id}/analysis",
        json={
            "cells": [{"cell_id": "cell_004", "summary": "训练随机森林模型", "tags": ["modeling", "training"]}],
            "flow": {
                "steps": [
                    {
                        "step_type": "modeling",
                        "title": "模型构建",
                        "status": "detected",
                        "description": "手动确认使用随机森林模型。",
                        "evidence_cells": ["cell_004"],
                    }
                ]
            },
        },
    )
    assert analysis_update.status_code == 200
    assert "training" in analysis_update.json()["analysis"]["cells"][3]["tags"]

    outline = client.post(f"/api/projects/{project_id}/outline", json={}).json()["outline"]
    assert "## 五、实验原理与方法" in outline

    csv_result = client.post(
        f"/api/projects/{project_id}/files/csv",
        files={"file": ("housing.csv", b"area,price,city\n80,200,A\n120,310,A\n,280,B\n", "text/csv")},
    )
    assert csv_result.status_code == 200
    eda = csv_result.json()["eda"]
    assert eda["row_count"] == 3
    assert eda["column_count"] == 3
    assert any(column["name"] == "price" and column["type"] == "numeric" for column in eda["columns"])
    assert any(column["name"] == "price" and column["histogram"] for column in eda["columns"])

    target = client.patch(f"/api/projects/{project_id}/eda/target", json={"target_column": "price"})
    assert target.status_code == 200
    assert target.json()["eda"]["target_analysis"]["target_column"] == "price"
    assert "RMSE" in target.json()["eda"]["target_analysis"]["recommended_metrics"]

    report = client.post(f"/api/projects/{project_id}/report", json={"outline": outline, "use_llm": True}).json()
    assert "RMSE: 1.23" in report["content_markdown"]
    assert "CSV 自动 EDA" in report["content_markdown"]
    assert report["version"]["version_id"] == "v0001"

    evidence = client.get(f"/api/projects/{project_id}/evidence")
    assert evidence.status_code == 200
    assert evidence.json()["sections"]
    assert "paragraphs" in evidence.json()["sections"][0]

    review_save = client.patch(
        f"/api/projects/{project_id}/evidence/review",
        json={"section_title": evidence.json()["sections"][0]["section_title"], "paragraph_id": "", "status": "reviewed", "note": "已核对"},
    )
    assert review_save.status_code == 200
    evidence_after_review = client.get(f"/api/projects/{project_id}/evidence").json()
    assert evidence_after_review["sections"][0]["review"]["note"] == "已核对"

    review = client.get(f"/api/projects/{project_id}/code-review")
    assert review.status_code == 200
    assert "score" in review.json()

    deliverables = client.get(f"/api/projects/{project_id}/deliverables")
    assert deliverables.status_code == 200
    assert deliverables.json()["ppt_outline"]
    assert "简历" not in deliverables.json()["resume_description"]

    skill = client.post(
        f"/api/projects/{project_id}/skills",
        json={"name": "保守报告风格", "content": "每段必须标明证据边界，不编造指标。", "active": True},
    )
    assert skill.status_code == 200
    assert skill.json()["skill"]["name"] == "保守报告风格"

    second_skill = client.post(
        f"/api/projects/{project_id}/skills",
        json={"name": "答辩风格", "content": "表达简洁，适合口头讲解。", "active": False},
    )
    assert second_skill.status_code == 200
    activated = client.patch(f"/api/projects/{project_id}/skills/{second_skill.json()['skill']['skill_id']}", json={"active": True})
    assert activated.status_code == 200
    assert [item for item in activated.json()["skills"] if item["active"]][0]["name"] == "答辩风格"
    deleted_skill = client.delete(f"/api/projects/{project_id}/skills/{second_skill.json()['skill']['skill_id']}")
    assert deleted_skill.status_code == 200

    optimized = client.post(
        f"/api/projects/{project_id}/text/optimize",
        json={"selected_text": "模型效果较好。", "instruction": "扩写并保持证据边界", "style": "academic", "skill_id": skill.json()["skill"]["skill_id"]},
    )
    assert optimized.status_code == 200
    assert "证据" in optimized.json()["optimized_text"]

    model_config = client.patch(
        f"/api/projects/{project_id}/model-config",
        json={"base_url": "https://example.test/v1", "api_key": "sk-local", "text_model": "test-text", "vision_model": "test-vision"},
    )
    assert model_config.status_code == 200
    assert model_config.json()["model_config"]["api_key_configured"] is True
    assert "sk-local" not in json.dumps(client.get(f"/api/projects/{project_id}").json())
    model_check = client.post(f"/api/projects/{project_id}/model-config/check")
    assert model_check.status_code == 200
    assert model_check.json()["ready"] is True

    settings = client.patch(
        f"/api/projects/{project_id}/settings",
        json={"report_type": "project_summary", "language": "zh", "style": "academic", "topic": "Housing Price", "template_markdown": ""},
    )
    assert settings.status_code == 200
    project_outline = client.post(f"/api/projects/{project_id}/outline", json={}).json()["outline"]
    assert "## 一、项目背景" in project_outline

    client.patch(
        f"/api/projects/{project_id}/settings",
        json={"report_type": "course_paper", "language": "en", "style": "academic", "topic": "Housing Price", "template_markdown": "# {title}\n"},
    )
    english = client.post(f"/api/projects/{project_id}/report", json={"outline": "# Housing Price\n", "use_llm": False}).json()
    assert "## 1. Objective" in english["content_markdown"]

    saved = client.post(
        f"/api/projects/{project_id}/report/save",
        json={"content_markdown": report["content_markdown"] + "\n\n补充一行。", "message": "测试保存"},
    ).json()
    assert saved["version"]["parent_version"] == "v0002"

    diff = client.get(f"/api/projects/{project_id}/versions/v0002/compare/v0003").json()["diff"]
    assert "补充一行" in diff

    docx = client.get(f"/api/projects/{project_id}/export?format=docx")
    assert docx.status_code == 200
    assert docx.headers["content-type"].startswith("application/vnd.openxmlformats-officedocument")

    deleted = client.delete(f"/api/projects/{project_id}")
    assert deleted.status_code == 200
    assert not (tmp_path / project_id).exists()


def test_rejects_invalid_project_id_and_missing_analysis(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)

    bad_project = client.get("/api/projects/not-a-project")
    assert bad_project.status_code == 400
    assert "项目 ID 格式错误" in bad_project.json()["detail"]

    project_id = create_project(client)
    report = client.post(f"/api/projects/{project_id}/report", json={"outline": "# 未解析\n", "use_llm": False})
    assert report.status_code == 400
    assert "Notebook" in report.json()["detail"]


def test_rejects_bad_uploads_and_bad_version_ids(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)
    project_id = create_project(client)

    wrong_notebook_type = client.post(
        f"/api/projects/{project_id}/files/notebook",
        files={"file": ("notes.txt", b"{}", "text/plain")},
    )
    assert wrong_notebook_type.status_code == 400

    broken_notebook = client.post(
        f"/api/projects/{project_id}/files/notebook",
        files={"file": ("broken.ipynb", b"{ broken json", "application/json")},
    )
    assert broken_notebook.status_code == 400
    assert "合法 JSON" in broken_notebook.json()["detail"]

    unsupported_requirements = client.post(
        f"/api/projects/{project_id}/files/requirements",
        files={"file": ("requirements.exe", b"nope", "application/octet-stream")},
    )
    assert unsupported_requirements.status_code == 400

    empty_csv = client.post(
        f"/api/projects/{project_id}/files/csv",
        files={"file": ("empty.csv", b"", "text/csv")},
    )
    assert empty_csv.status_code == 400

    bad_version = client.get(f"/api/projects/{project_id}/versions/not-version/compare/v0001")
    assert bad_version.status_code == 400


def test_uploaded_filename_is_confined_to_project_files_dir(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)
    project_id = create_project(client)
    notebook_bytes = json.dumps(sample_notebook()).encode("utf-8")

    uploaded = client.post(
        f"/api/projects/{project_id}/files/notebook",
        files={"file": ("../evil.ipynb", notebook_bytes, "application/json")},
    )

    assert uploaded.status_code == 200
    project = client.get(f"/api/projects/{project_id}").json()
    storage_path = project["files"][0]["storage_path"]
    assert storage_path.startswith(str(tmp_path / project_id / "files"))
