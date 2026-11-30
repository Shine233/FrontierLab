import datetime
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import export_knowledge_preview as preview


def write(root, path, content):
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")


def test_build_data_uses_real_records_and_git(tmp_path):
    write(tmp_path, "papers/vision/a.md", "---\ntitle: A\nupdated: 2026-01-02\nextra: {date: 2025-01-01, items: [one, two]}\nopen_source: true\ngithub: https://example.org/a\ntraining_open_source: false\nreproduction: planned\nbuilds_on: [b, missing]\nsupersedes: [b]\nlandmark: true\n---\n# A\n![missing](missing.png)\n![local](../../assets/a.png)\n")
    write(tmp_path, "papers/vision/b.md", "---\ntitle: B\nopen_source: false\n---\n# B\n")
    write(tmp_path, "assets/a.png", "image")
    write(tmp_path, "comparisons/vision/insights.md", "# Insights\ntext\n")
    write(tmp_path, "comparisons/vision/development-survey.md", "---\ntype: development-survey\ntitle: Survey\n---\n# survey\n")
    write(tmp_path, "learning/_template.md", "# Template\n")
    write(tmp_path, "learning/intro.md", "# Intro\n")
    write(tmp_path, "reproductions/_template.md", "---\nstatus: planned\n---\n# Template\n")
    write(tmp_path, "KB-MEMORY.md", "- [ ] Pending\n- [x] Done\n")
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "add", "."], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=Tester", "-c", "user.email=test@example.org", "commit", "-qm", "Initial"], check=True)
    data = preview.build_data(tmp_path, datetime.date(2026, 11, 30))
    paper = data["papers"][0]
    assert paper["updated"] == "2026-01-02"
    assert paper["extra"] == {"date": "2025-01-01", "items": ["one", "two"]}
    assert paper["oss_tier"] == "仅推理开源"
    assert paper["thumbnail"] == "assets/a.png"
    assert paper["markdown"].startswith("# A\n")
    assert [(edge["source"], edge["kind"], edge["resolved"]) for edge in data["lineage"]] == [
        ("b", "builds_on", True), ("missing", "builds_on", False), ("b", "supersedes", True)]
    assert {doc["kind"] for doc in data["documents"]} == {"insight", "survey", "learning"}
    assert data["experiments"] == []
    assert data["stats"]["planned"] == 1
    assert data["as_of"] == "2026-11-30"
    assert data["source_dirty"] is False
    assert set(data["stale_oss_ids"]) == {"a", "b"}
    assert data["stats"]["stale_oss"] == 2
    assert data["stats"]["unresolved_lineage"] == 1
    assert data["tasks"] == [{"title": "Pending", "source": "KB-MEMORY.md", "path": "KB-MEMORY.md"}]
    assert data["source_commit"] == data["commits"][0]["hash"]
    assert data["commits"][0]["subject"] == "Initial"
    assert "papers/vision/a.md" in data["commits"][0]["files"]
    json.dumps(data, allow_nan=False)
    write(tmp_path, "reproductions/vision/run.md", "---\nstatus: blocked\nupdated: 2026-01-02\n---\n# Run\n")
    data = preview.build_data(tmp_path, datetime.date(2026, 11, 30))
    assert data["source_dirty"] is True
    assert data["experiments"][0]["updated"] == "2026-01-02"
    assert data["stats"]["blocked"] == 0
    write(tmp_path, "papers/vision/b.md", "---\ntitle: B\nopen_source: false\nreproduction: blocked-code-unavailable\n---\n# B\n")
    data = preview.build_data(tmp_path, datetime.date(2026, 11, 30))
    assert data["stats"]["blocked"] == 1


def test_cli_escapes_script_content(tmp_path, monkeypatch, capsys):
    output = tmp_path / "data.js"
    monkeypatch.setattr(preview, "build_data", lambda root: {"papers": [], "documents": [], "experiments": [], "commits": [], "text": "</script>&\u2028"})
    monkeypatch.setattr(sys, "argv", ["export_knowledge_preview.py", "--output", str(output)])
    preview.main()
    text = output.read_text(encoding="utf-8")
    assert "</script>" not in text
    assert json.loads(text.removeprefix("window.FRONTIER_DATA = ").removesuffix(";\n"))["text"] == "</script>&\u2028"
    assert "papers=0" in capsys.readouterr().out
