"""The local write API must reject cross-site and arbitrary file access."""
import json
import sys
import threading
import urllib.error
import urllib.request
from urllib.parse import quote
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from serve_workspace import WorkspaceServer


@pytest.fixture
def server(tmp_path):
    import subprocess
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / "learning").mkdir()
    (tmp_path / "learning/basics-geometry.md").write_text("# 几何\n\n## 束调整\n\nBundle Adjustment 联合优化位姿和点。\n")
    app = WorkspaceServer(("127.0.0.1", 0), tmp_path, start_agents=False)
    thread = threading.Thread(target=app.serve_forever, daemon=True)
    thread.start()
    yield app
    app.shutdown()
    thread.join(3)
    app.server_close()


def request(server, path, body=None, headers=None):
    headers = headers or {}
    data = json.dumps(body).encode() if body is not None else None
    if body is not None:
        headers.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(f"http://127.0.0.1:{server.server_port}{path}", data=data, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            return response.status, response.read(), response.headers
    except urllib.error.HTTPError as error:
        return error.code, error.read(), error.headers


def test_comparison_design_is_read_only_and_allowlisted(server):
    code, raw, _ = request(server, "/designs/comparison/")
    assert code == 200 and "设计样例 · 待确认" in raw.decode()
    for path, content_type in (
        ("/designs/comparison/sketch.js", "text/javascript"),
        ("/designs/comparison/sketch.css", "text/css"),
        ("/designs/001-knowledge-workspace/theme.js", "text/javascript"),
        ("/designs/themes/default.css", "text/css"),
    ):
        code, _, headers = request(server, path)
        assert code == 200 and headers["Content-Type"].startswith(content_type)
    assert request(server, "/designs/comparison/README.md")[0] == 404
    assert request(server, "/designs/../../.frontierlab/runtime.sqlite3")[0] in (400, 404)
    assert not (server.root / ".git/index").exists()


def test_security_boundary_and_persistent_import(server):
    code, raw, _ = request(server, "/api/bootstrap")
    assert code == 200
    bootstrap = json.loads(raw)
    token = bootstrap["csrf_token"]
    assert bootstrap["settings"]["commit_enabled"] is False
    assert request(server, "/api/import/text", {"title": "课程", "text": "束调整课程"})[0] == 403
    assert request(server, "/api/import/text", {"title": "课程", "text": "束调整课程"}, {
        "X-FrontierLab-Token": token, "Origin": "https://evil.example"})[0] == 403
    headers = {"X-FrontierLab-Token": token}
    code, raw, _ = request(server, "/api/import/text", {"title": "课程", "text": "束调整课程", "kind": "course"}, headers)
    assert code == 200, raw
    imported = json.loads(raw)
    assert imported["scope"] == "inbox"
    assert imported["metadata"]["source_type"] == "text"
    assert json.loads(request(server, "/api/search?q=BA&scope=inbox")[1])["total"] == 1
    assert json.loads(request(server, "/api/search?q=BA&scope=formal")[1])["total"] == 1
    assert request(server, "/api/bootstrap", headers={"Host": "evil.example"})[0] == 403
    assert request(server, "/api/bootstrap", headers={"Sec-Fetch-Site": "cross-site"})[0] == 403
    for path in ("/.git/config", "/.frontierlab/runtime.sqlite3", "/../README.md", "/api/file?id=../../etc/passwd"):
        assert request(server, path)[0] in (400, 404)
    code, raw, _ = request(server, "/api/file?id=" + imported["id"])
    assert code == 200 and "束调整" in raw.decode()


def test_import_api_accepts_explicit_resource_source_type(server):
    token = json.loads(request(server, "/api/bootstrap")[1])["csrf_token"]
    headers = {"X-FrontierLab-Token": token}
    code, raw, _ = request(server, "/api/import/text", {
        "title": "公众号文章", "text": "正文", "kind": "note",
        "source_type": "wechat-article", "source_url": "https://example.org/article",
    }, headers)
    assert code == 200, raw
    item = json.loads(raw)
    assert item["metadata"]["source_type"] == "wechat-article"
    assert item["metadata"]["source_url"] == "https://example.org/article"


@pytest.mark.parametrize("optional_prompt", [{}, {"prompt": ""}, {"prompt": " \n "}])
def test_skill_task_api_accepts_missing_or_blank_prompt(server, optional_prompt):
    skill = server.root / "skills/paper-read/SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("# Paper reading")
    token = json.loads(request(server, "/api/bootstrap")[1])["csrf_token"]
    headers = {"X-FrontierLab-Token": token}
    code, raw, _ = request(server, "/api/tasks", {
        "template": "paper-read", "title": "MAGiSt3R", **optional_prompt,
    }, headers)
    assert code == 200, raw
    task = json.loads(raw)
    assert task["status"] == "queued" and not task["attempts"]
    assert "paper-read" in task["prompt"] and "MAGiSt3R" in task["prompt"]
    for invalid in (None, 42, [], {}):
        code, raw, _ = request(server, "/api/tasks", {"template": "paper-read", "prompt": invalid}, headers)
        assert code == 400 and "error" in json.loads(raw)
    assert len(server.agents.list_tasks()) == 1


def test_bad_requests_stay_json_and_do_not_spawn(server):
    token = json.loads(request(server, "/api/bootstrap")[1])["csrf_token"]
    headers = {"X-FrontierLab-Token": token}
    for path, body in (("/api/tasks", {"template": "unknown", "prompt": ""}),
                       ("/api/import/file", {"name": "../secret.txt", "data": "!"}),
                       ("/api/review/apply", {"task_id": "missing", "selected": []}),
                       ("/api/tasks/chat", {"task_id": "missing", "message": "hello"})):
        code, raw, _ = request(server, path, body, headers)
        assert code in (400, 404, 409, 422), (path, code, raw)
        assert "error" in json.loads(raw)
    assert request(server, "/api/review/commit", {}, headers)[0] == 409


def test_research_clue_edit_archive_and_explicit_task_api(server):
    token = json.loads(request(server, "/api/bootstrap")[1])["csrf_token"]
    headers = {"X-FrontierLab-Token": token}
    captured = json.loads(request(server, "/api/research/capture", {
        "url": "https://example.org/method", "title": "方法", "note": "核对速度"}, headers)[1])
    records = json.loads(request(server, "/api/research/clues?include_archived=1")[1])
    clue = records[0]
    original = server.library.original_path(captured["id"]).read_bytes()
    assert request(server, "/api/research/update", {"id": clue["id"], "expected_revision": clue["research_revision"], "note": "修改"})[0] == 403
    changed = json.loads(request(server, "/api/research/update", {
        "id": clue["id"], "expected_revision": clue["research_revision"],
        "title": "几何新方法", "note": "新增检索备注"}, headers)[1])
    assert request(server, "/api/research/update", {
        "id": clue["id"], "expected_revision": clue["research_revision"], "note": "过期修改"}, headers)[0] == 409
    search_url = "/api/search?q=" + quote("新增检索备注") + "&scope=inbox"
    assert json.loads(request(server, search_url)[1])["total"] == 1
    assert server.library.original_path(captured["id"]).read_bytes() == original
    archived = json.loads(request(server, "/api/research/update", {
        "id": clue["id"], "expected_revision": changed["research_revision"], "archived": True}, headers)[1])
    assert json.loads(request(server, "/api/research/clues")[1]) == []
    assert json.loads(request(server, search_url)[1])["total"] == 0
    restored = json.loads(request(server, "/api/research/update", {
        "id": clue["id"], "expected_revision": archived["research_revision"], "archived": False}, headers)[1])
    assert server.agents.list_tasks() == []
    body = {"id": clue["id"], "expected_revision": restored["research_revision"], "template": "analysis", "prompt": "核对一手来源"}
    code, raw, _ = request(server, "/api/research/analyze", body, headers)
    assert code == 200, raw
    assert len(server.agents.list_tasks()) == 1
    assert request(server, "/api/research/analyze", body, headers)[0] == 200
    assert len(server.agents.list_tasks()) == 1
    linked = json.loads(request(server, "/api/research/clues")[1])[0]
    assert linked["research_state"] == "queued"
    task = server.agents.task(linked["research_task_id"])
    assert "新增检索备注" in json.dumps(task["inputs"], ensure_ascii=False)


def test_taxonomy_draft_and_selected_review_api(server):
    bootstrap = json.loads(request(server, "/api/bootstrap")[1])
    headers = {"X-FrontierLab-Token": bootstrap["csrf_token"]}
    original = (server.root / "learning/basics-geometry.md").read_bytes()
    data = json.loads(request(server, "/api/taxonomy")[1])
    catalog = {"directions": [{"id": "geometry", "name": "几何", "aliases": ["Geometry"]}],
               "topics": [{"id": "bundle-adjustment", "name": "束调整", "aliases": ["BA"], "direction_ids": ["geometry"]}]}
    body = {"catalog": catalog, "expected_revision": data["revision"]}
    assert request(server, "/api/taxonomy/draft", body)[0] == 403
    code, raw, _ = request(server, "/api/taxonomy/draft", body, headers)
    assert code == 200, raw
    data = json.loads(raw)
    assert request(server, "/api/taxonomy/draft", body, headers)[0] == 409
    assert not (server.root / "knowledge/taxonomy.yaml").exists()
    assert (server.root / "learning/basics-geometry.md").read_bytes() == original
    asset = next(item for item in bootstrap["assets"] if item["path"] == "learning/basics-geometry.md")
    assignment = {"asset_id": asset["id"], "direction_ids": ["geometry"], "topic_ids": ["bundle-adjustment"], "concept_ids": []}
    code, raw, _ = request(server, "/api/taxonomy/review", {
        "assignments": [assignment], "expected_revision": data["revision"], "include_catalog": True}, headers)
    assert code == 200, raw
    task = json.loads(raw)
    revision = task["revisions"][-1]
    assert len(revision["items"]) == 2
    assert (server.root / "learning/basics-geometry.md").read_bytes() == original
    ids = [item["id"] for item in revision["items"]]
    code, raw, _ = request(server, "/api/review/apply", {
        "task_id": task["id"], "revision": revision["number"], "selected": ids, "operation_id": "taxonomy-api-test"}, headers)
    assert code == 200, raw
    assert (server.root / "knowledge/taxonomy.yaml").exists()
    assert "direction_ids:" in (server.root / "learning/basics-geometry.md").read_text()
    assert json.loads(request(server, "/api/search?scope=formal&topic=BA")[1])["total"] >= 1
    assert not (server.root / ".git/index").exists()


def test_research_capture_validation(server):
    headers = {"X-FrontierLab-Token": json.loads(request(server, "/api/bootstrap")[1])["csrf_token"]}
    path = "/api/research/capture"
    assert request(server, path, {"url": "https://example.org"})[0] == 403
    assert request(server, path, {"url": "https://example.org"}, {**headers, "Origin": "https://evil.example"})[0] == 403
    for body in ({}, {"url": 5}, {"url": "ftp://example.org"}, {"url": "https://"},
                 {"url": "https://user:pass@example.org"}, {"url": "https://example.org/a b"},
                 {"url": "https://example.org/" + "x" * 4097},
                 {"url": "https://example.org", "title": []}, {"url": "https://example.org", "note": None},
                 {"url": "https://example.org", "title": "x" * 241},
                 {"url": "https://example.org", "note": "x" * 1501}):
        code, raw, _ = request(server, path, body, headers.copy())
        assert code == 400, (body, code, raw)
        assert "error" in json.loads(raw)
    assert not server.library.list_imports()


def test_research_capture_persists_without_analysis_or_staging(server, monkeypatch):
    server.agents.update_settings({"auto_analyze": True})
    def unexpected_task(*args, **kwargs):
        pytest.fail("capturing a clue must not create an AI task")
    monkeypatch.setattr(server.agents, "create_task", unexpected_task)
    headers = {"X-FrontierLab-Token": json.loads(request(server, "/api/bootstrap")[1])["csrf_token"]}
    payload = {"url": "https://example.org/paper", "title": "Capture uniqueness", "note": "distinctive evidence question"}
    code, raw, _ = request(server, "/api/research/capture", payload, headers)
    assert code == 200, raw
    saved = json.loads(raw)
    assert (saved["kind"], saved["scope"], saved["status"]) == ("research_clue", "inbox", "searchable")
    assert saved["metadata"]["source_url"] == payload["url"]
    assert payload["note"] in saved["markdown"]
    assert not saved["duplicate"]
    duplicate = json.loads(request(server, "/api/research/capture", payload, headers)[1])
    assert duplicate["duplicate"] and duplicate["id"] == saved["id"]
    for scope, expected in (("inbox", 1), ("formal", 0)):
        result = json.loads(request(server, "/api/search?q=distinctive%20evidence&scope=" + scope)[1])
        assert result["total"] == expected
    restarted = WorkspaceServer(("127.0.0.1", 0), server.root, start_agents=False)
    thread = threading.Thread(target=restarted.serve_forever, daemon=True)
    thread.start()
    try:
        assert [item["id"] for item in restarted.library.list_imports()] == [saved["id"]]
        assert restarted.library.search(q="distinctive evidence", scope="inbox")["total"] == 1
        restarted_headers = {"X-FrontierLab-Token": json.loads(request(restarted, "/api/bootstrap")[1])["csrf_token"]}
        duplicate = json.loads(request(restarted, "/api/research/capture", payload, restarted_headers)[1])
        assert duplicate["duplicate"] and duplicate["id"] == saved["id"]
        assert not restarted.agents.list_tasks()
    finally:
        restarted.shutdown()
        thread.join(3)
        restarted.server_close()
    assert not server.agents.list_tasks()
    assert not (server.root / ".git/index").exists()


def test_manual_import_review_save_and_idempotence(server):
    bootstrap = json.loads(request(server, "/api/bootstrap")[1])
    headers = {"X-FrontierLab-Token": bootstrap["csrf_token"]}
    imported = json.loads(request(server, "/api/import/text", {
        "title": "束调整课程", "text": "# 课程\n\nBundle Adjustment 原始课程笔记。", "kind": "course"}, headers)[1])
    code, raw, _ = request(server, "/api/import/review", {"id": imported["id"]}, headers)
    assert code == 200, raw
    task = json.loads(raw)
    revision = task["revisions"][-1]
    payload = {"task_id": task["id"], "revision": revision["number"], "selected": ["material"], "operation_id": "review-once"}
    code, raw, _ = request(server, "/api/review/preview", payload, headers)
    assert code == 200, raw
    preview = json.loads(raw)
    assert preview["commit_enabled"] is False
    target = server.root / preview["files"][0]["path"]
    assert not target.exists()
    code, raw, _ = request(server, "/api/review/apply", payload, headers)
    assert code == 200, raw
    assert request(server, "/api/review/apply", payload, headers)[0] == 200
    assert target.is_file()
    results = json.loads(request(server, "/api/search?q=BA&scope=formal&kind=course")[1])
    assert results["total"] == 1
    formal = results["results"][0]
    assert formal["metadata"]["import_id"] == imported["id"]
    assert request(server, "/api/file?id=" + formal["id"])[0] == 200
    details = json.loads(request(server, "/api/task?id=" + task["id"])[1])
    assert details["review_status"] == "accepted"
    assert json.loads(request(server, "/api/notifications")[1])[0]["read"] == 0
    assert not (server.root / ".git/index").exists()


def test_evidence_records_require_sources_and_remain_candidates(server):
    bootstrap = json.loads(request(server, "/api/bootstrap")[1])
    headers = {"X-FrontierLab-Token": bootstrap["csrf_token"]}
    source = bootstrap["assets"][0]
    concept = bootstrap["concepts"][0]
    payload = {"record_type": "capability", "title": "束调整实践", "body": "个人实现与适用范围。",
               "concept_ids": [concept["id"]], "source_ids": [source["id"]]}
    assert request(server, "/api/records/review", payload, headers)[0] == 400
    payload["contribution"] = "实现并检查了优化过程；这是测试证据。"
    code, raw, _ = request(server, "/api/records/review", payload, headers)
    assert code == 200, raw
    task = json.loads(raw)
    assert task["review_status"] == "pending"
    revision = task["revisions"][-1]
    target = server.root / revision["items"][0]["path"]
    assert not target.exists()
    apply = {"task_id": task["id"], "revision": 1, "selected": ["record"], "operation_id": "capability-test"}
    assert request(server, "/api/review/apply", apply, headers)[0] == 200
    assert target.is_file()
    refreshed = json.loads(request(server, "/api/bootstrap")[1])
    evidence = refreshed["capabilities"][0]
    assert evidence["source_ids"] == [source["id"]]
    assert evidence["concept_ids"] == [concept["id"]]
    assert evidence["contribution"] == payload["contribution"]
    invalid = {**payload, "concept_ids": ["missing"]}
    assert request(server, "/api/records/review", invalid, headers)[0] == 400
    invalid = {**payload, "source_ids": ["missing"]}
    assert request(server, "/api/records/review", invalid, headers)[0] == 404
    experiment = {"record_type": "experiment", "title": "BA 测量", "body": "缺少原始结果", "source_kind": "local_measured"}
    assert request(server, "/api/records/review", experiment, headers)[0] == 400
    experiment["source_kind"] = "plan"
    code, raw, _ = request(server, "/api/records/review", experiment, headers)
    assert code == 200 and not (server.root / json.loads(raw)["revisions"][0]["items"][0]["path"]).exists()
    goal = {"record_type": "goal", "title": "视觉优化", "body": "学习目标", "required_capabilities": ["束调整"], "industry": "机器人"}
    assert request(server, "/api/records/review", goal, headers)[0] == 200
    assert not (server.root / ".git/index").exists()


def test_reading_routes_storage_and_explicit_ai_scope(server):
    import base64
    from urllib.parse import quote

    bootstrap = json.loads(request(server, '/api/bootstrap')[1])
    asset_id = bootstrap['assets'][0]['id']
    headers = {'X-FrontierLab-Token': bootstrap['csrf_token']}
    code, html, response_headers = request(server, '/read/' + quote(asset_id, safe=''))
    assert code == 200 and b'/reader.js' in html
    assert "worker-src 'self'" in response_headers['Content-Security-Policy']
    assert request(server, '/vendor/pdfjs/build/pdf.mjs')[2]['Content-Type'].startswith('text/javascript')
    code, _, frame_headers = request(server, '/vendor/mermaid/frame.html')
    assert code == 200 and "frame-ancestors 'self'" in frame_headers['Content-Security-Policy']
    assert request(server, '/vendor/mermaid/frame.js')[2]['Cross-Origin-Resource-Policy'] == 'cross-origin'
    opaque = {'Origin': 'null', 'Sec-Fetch-Site': 'cross-site'}
    assert request(server, '/vendor/mermaid/frame.js', headers=opaque)[0] == 200
    assert request(server, '/vendor/mermaid/mermaid.min.js', headers=opaque)[0] == 200
    assert request(server, '/api/reading/document?id=' + quote(asset_id), headers=opaque)[0] == 403
    assert request(server, '/vendor/../../scripts/serve_workspace.py')[0] in (400, 404)
    document = json.loads(request(server, '/api/reading/document?id=' + quote(asset_id))[1])
    annotation = {'asset_id': asset_id, 'body': '人工核实问题', 'anchor': {
        'type': 'document', 'source_hash': document['source_hash']}, 'operation_id': 'note-once'}
    assert request(server, '/api/reading/annotation', annotation)[0] == 403
    code, raw, _ = request(server, '/api/reading/annotation', annotation, headers)
    assert code == 200, raw
    note = json.loads(raw)
    assert json.loads(request(server, '/api/reading/annotation', annotation, headers)[1])['id'] == note['id']
    reply = {'asset_id': asset_id, 'annotation_id': note['id'], 'expected_revision': note['revision'], 'body': '已核实原文', 'operation_id': 'reply-once'}
    assert request(server, '/api/reading/reply', reply, headers)[0] == 200
    assert request(server, '/api/reading/annotation/update', {
        'asset_id': asset_id, 'id': note['id'], 'expected_revision': note['revision'], 'body': '旧标签页'}, headers)[0] == 409
    export = request(server, '/api/reading/export?id=' + quote(asset_id) + '&format=markdown')
    assert export[0] == 200 and '人工核实问题' in export[1].decode()
    assert '已核实原文' in export[1].decode()
    pdf = b'%PDF-1.4\n% source fixture\n%%EOF'
    payload = {'asset_id': asset_id, 'name': 'source.pdf', 'data': base64.b64encode(pdf).decode(), 'version': 'v1'}
    code, raw, _ = request(server, '/api/reading/upload', payload, headers)
    assert code == 200, raw
    attachment = json.loads(raw)
    code, raw, response_headers = request(server, '/api/reading/file?id=' + attachment['id'])
    assert code == 200 and raw == pdf and response_headers['Content-Type'] == 'application/pdf'
    assert request(server, '/api/reading/file?id=../../etc/passwd')[0] in (400, 404)
    assert request(server, '/api/reading/download', {'asset_id': asset_id, 'url': 'http://127.0.0.1/private'}, headers)[0] == 400
    assert request(server, '/api/reading/ai', {'asset_id': asset_id, 'prompt': '分析'}, headers)[0] == 400
    task = json.loads(request(server, '/api/reading/ai', {
        'asset_id': asset_id, 'prompt': '解释', 'quote': '明确选择的片段', 'context': '我的疑问',
        'anchor': {'type': 'markdown', 'prefix': 'PRIVATE_NEIGHBOR', 'suffix': 'PRIVATE_NEIGHBOR'}}, headers)[1])
    assert task['status'] == 'queued'
    frozen = task['inputs'][0]
    assert frozen['metadata']['selection_only'] is True
    assert '明确选择的片段' in frozen['markdown']
    assert 'Bundle Adjustment' not in frozen['markdown']
    assert '人工核实问题' not in json.dumps(task['inputs'], ensure_ascii=False)
    assert 'PRIVATE_NEIGHBOR' not in json.dumps(task['inputs'])
    assert len(server.agents.list_tasks()) == 1
    assert not (server.root / '.git/index').exists()
