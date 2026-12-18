import json
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, "scripts")
from workspace_agents import AgentManager, SKILLS, TEMPLATES
from workspace_common import WorkspaceError, digest


def write(root, relative, text):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def item(path, content="---\ntitle: New\n---\n\nNew material\n"):
    return {
        "id": "new-material",
        "title": "New material",
        "kind": "note",
        "path": path,
        "content": content,
        "dependencies": [],
        "sources": ["input-1"],
    }


@pytest.mark.parametrize("template", SKILLS)
@pytest.mark.parametrize("prompt", ["", " \n "])
def test_skill_task_uses_default_instruction_when_prompt_is_blank(tmp_path, template, prompt):
    skill = f"skills/{template}/SKILL.md"
    write(tmp_path, skill, f"# {template}\nFollow this workflow.")
    manager = AgentManager(tmp_path, tmp_path / ".frontierlab")
    inputs = [{"id": "input-1", "markdown": "Selected evidence"}]
    task = manager.create_task(template, prompt, inputs, "MAGiSt3R")

    assert task["status"] == "queued"
    assert template in task["prompt"] and "MAGiSt3R" in task["prompt"]
    assert task["messages"][0]["content"] == task["turns"][0]["prompt"] == task["prompt"]
    assert task["inputs"] == inputs
    assert skill in task["skill_hashes"]


def test_optional_prompt_preserves_explicit_text_and_rejects_invalid_types(tmp_path):
    write(tmp_path, "skills/paper-read/SKILL.md", "# Paper reading")
    manager = AgentManager(tmp_path, tmp_path / ".frontierlab")
    prompt = "  重点核对证据，不生成复现计划。\n"
    assert manager.create_task("paper-read", prompt, [])["prompt"] == prompt
    assert "paper-read" in manager.create_task("paper-read", "", [])["prompt"]
    for invalid in (None, 42, [], {}):
        with pytest.raises(WorkspaceError, match="任务说明无效"):
            manager.create_task("paper-read", invalid, [])
    with pytest.raises(WorkspaceError, match="模板或输入无效"):
        manager.create_task("unknown", "", [])


def test_public_skills_merge_paper_analysis_and_keep_legacy_template_ids(tmp_path):
    assert SKILLS == (
        "paper-analysis", "material-learning", "course-builder",
        "frontier-tracking", "open-source-tracking", "paper-compare",
        "concept-note", "repro-plan",
    )
    assert TEMPLATES["paper-read"] == "paper-analysis"
    assert TEMPLATES["deep-analysis"] == "paper-analysis"
    assert TEMPLATES["analysis"] == "material-learning"
    write(tmp_path, "skills/paper-analysis/SKILL.md", "# Paper analysis")
    manager = AgentManager(tmp_path, tmp_path / ".frontierlab")
    legacy = manager.create_task("paper-read", "", [])
    canonical = manager.create_task("paper-analysis", "", [])
    assert "paper-read" in legacy["prompt"]
    assert canonical["template"] == "paper-analysis"
    assert "skills/paper-analysis/SKILL.md" in canonical["skill_hashes"]


def test_manual_revision_is_durable_and_reviewable(tmp_path):
    source = write(tmp_path, "materials/source.md", "source text")
    manager = AgentManager(tmp_path, tmp_path / ".frontierlab")
    created = manager.create_manual_revision(
        "Imported source", [{"id": "input-1", "path": "materials/source.md", "markdown": source.read_text()}], [item("materials/imported.md")], "Review this material"
    )

    assert {"id", "template", "title", "status", "review_status", "stage", "created_at", "updated_at", "session_id"} <= created.keys()
    assert created["status"] == "succeeded"
    assert created["review_status"] == "pending"
    revision = manager.revision(created["id"], 1)
    assert revision["items"][0]["base_hash"] is None
    assert manager.task(created["id"])["revisions"] == [revision]
    assert manager.notifications()[0]["type"] == "revision.pending"

    reopened = AgentManager(tmp_path, tmp_path / ".frontierlab")
    assert reopened.task(created["id"])["id"] == created["id"]


def test_frozen_existing_formal_hash_and_candidate_validation(tmp_path):
    source = write(tmp_path, "materials/source.md", "source text")
    write(tmp_path, "skills/deep-analysis/SKILL.md", "skill")
    manager = AgentManager(tmp_path, tmp_path / ".frontierlab")
    created = manager.create_task("analysis", "analyze", [{"id": "input-1", "path": "materials/source.md", "markdown": "source text"}])
    assert created["base_hashes"]["materials/source.md"] == digest(source.read_bytes())
    with pytest.raises(WorkspaceError):
        manager.create_manual_revision("Bad", [], [{**item("materials/bad.md"), "dependencies": ["missing"]}])


def test_only_approved_taxonomy_is_frozen_with_analysis(tmp_path):
    manager = AgentManager(tmp_path, tmp_path / ".frontierlab")
    write(tmp_path, "knowledge/taxonomy-proposal.yaml", "directions: []\ntopics: []\n")
    pending = manager.create_task("analysis", "inspect", [])
    with manager._db() as db:
        assert "knowledge/taxonomy-proposal.yaml" not in json.loads(db.execute("SELECT skill_texts FROM tasks WHERE id=?", (pending["id"],)).fetchone()[0])
    approved = write(tmp_path, "knowledge/taxonomy.yaml", "directions:\n- {id: geometry, name: 几何, aliases: []}\ntopics: []\n")
    task = manager.create_task("analysis", "inspect", [])
    frozen = approved.read_text()
    approved.write_text("directions: []\ntopics: []\n")
    with manager._db() as db:
        references = json.loads(db.execute("SELECT skill_texts FROM tasks WHERE id=?", (task["id"],)).fetchone()[0])
    assert references["knowledge/taxonomy.yaml"] == frozen
    assert task["skill_hashes"]["knowledge/taxonomy.yaml"] == digest(frozen)


def test_settings_are_persistent_and_isolation_is_not_user_configurable(tmp_path, monkeypatch):
    monkeypatch.setattr('workspace_agents.probe_cli', lambda path: {'isolation': 'blocked'})
    manager = AgentManager(tmp_path, tmp_path / ".frontierlab")
    settings = manager.update_settings({"paused": True, "auto_analyze": True, "network": True, "model": "local-choice"})
    assert settings["paused"] is True
    assert settings["auto_analyze"] is True
    assert settings["commit_enabled"] is False
    with pytest.raises(WorkspaceError):
        manager.update_settings({"isolation_verified": True})
    assert manager.probe()["isolation"] == "blocked"
    assert AgentManager(tmp_path, tmp_path / ".frontierlab").settings()["paused"] is True
    for value in ("HIGH", "arbitrary effort", 3):
        with pytest.raises(WorkspaceError):
            manager.update_settings({"reasoning_effort": value})
        with pytest.raises(WorkspaceError):
            manager.update_settings({"template_settings": {"analysis": {"reasoning_effort": value}}})


def test_action_selection_is_deduplicated_and_read_notifications_are_idempotent(tmp_path):
    manager = AgentManager(tmp_path, tmp_path / ".frontierlab")
    task = manager.create_manual_revision("Imported", [{"id": "input-1", "markdown": "source"}], [item("materials/imported.md")])
    revision = manager.revision(task["id"])
    revision["actions"] = [{"id": "a", "title": "A", "template": "chat", "prompt": "p", "input_ids": [], "reason": "r"}]
    with pytest.raises(WorkspaceError):
        manager.select_actions(task["id"], 1, ["a"])
    assert manager.read_notifications([])[0]["read"] == 0
    assert manager.read_notifications()[0]["read"] == 1


def wait_for(manager, task_id, status, timeout=8):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        task = manager.task(task_id)
        if task["status"] == status:
            return task
        time.sleep(.03)
    raise AssertionError(manager.task(task_id))


def test_scheduler_resume_timeout_cancel_and_retry(tmp_path, monkeypatch):
    fake = str(Path(__file__).parent / "fixtures/workspace_fake_codex.py")
    calls = []
    def invoke(settings, job, session_id, schema):
        calls.append((session_id, settings["model"]))
        return [fake], {}
    monkeypatch.setattr("workspace_agents.build_invocation", invoke)
    write(tmp_path, "skills/deep-analysis/SKILL.md", "skill")
    manager = AgentManager(tmp_path, tmp_path / ".frontierlab")
    manager.start()
    try:
        task = manager.create_task("analysis", "first", [])
        finished = wait_for(manager, task["id"], "succeeded")
        assert finished["session_id"] == "11111111-1111-4111-8111-111111111111"
        manager.chat(task["id"], "second")
        deadline = time.monotonic() + 5
        while len(manager.task(task["id"])["revisions"]) < 2 and time.monotonic() < deadline:
            time.sleep(.03)
        assert calls[:2] == [(None, "gpt-6.3-astra"), ("11111111-1111-4111-8111-111111111111", "gpt-6.3-astra")]
        manager.update_settings({"timeout_seconds": 1})
        timed = manager.create_task("analysis", "sleep timeout", [])
        assert wait_for(manager, timed["id"], "failed")["attempts"][-1]["status"] == "timed_out"
        manager.retry(timed["id"])
        assert wait_for(manager, timed["id"], "failed")["attempts"][-1]["number"] == 2
        manager.update_settings({"timeout_seconds": 10})
        cancelled = manager.create_task("analysis", "sleep cancel", [])
        wait_for(manager, cancelled["id"], "running")
        manager.cancel(cancelled["id"])
        assert wait_for(manager, cancelled["id"], "cancelled")["attempts"][-1]["status"] == "cancelled"
    finally:
        manager.stop()


def test_inbox_review_and_partial_decisions(tmp_path):
    manager = AgentManager(tmp_path, tmp_path / ".frontierlab")
    asset = {"id": "input-1", "scope": "inbox", "path": "imports/input-1/original", "markdown": "imported"}
    first = item("materials/first.md", "---\nimport_id: input-1\n---\nimported")
    second = {**item("materials/second.md"), "id": "second"}
    task = manager.create_manual_revision("Import", [asset], [first, second])
    assert manager.decide(task["id"], 1, "accepted", [first["id"]])["review_status"] == "partial"
    result = manager.decide(task["id"], 1, "accepted", ["second"])
    assert result["review_status"] == "accepted"
    assert len(result["decisions"]) == 2
    assert "import_id: input-1" in manager.revision(task["id"])["items"][0]["content"]


def test_parallel_limits_and_backup_guard(tmp_path, monkeypatch):
    fake = str(Path(__file__).parent / "fixtures/workspace_fake_codex.py")
    monkeypatch.setattr("workspace_agents.build_invocation", lambda settings, job, session_id, schema: ([fake], {}))
    write(tmp_path, "skills/deep-analysis/SKILL.md", "skill")
    write(tmp_path, "skills/concept-note/SKILL.md", "skill")
    manager = AgentManager(tmp_path, tmp_path / ".frontierlab")
    manager.start()
    try:
        first = manager.create_task("analysis", "sleep first", [])
        second = manager.create_task("analysis", "sleep second", [])
        third = manager.create_task("chat", "sleep third", [])
        wait_for(manager, first["id"], "running")
        wait_for(manager, third["id"], "running")
        assert manager.task(second["id"])["status"] == "queued"
        with pytest.raises(WorkspaceError) as error:
            with manager.backup_guard():
                pass
        assert error.value.status == 409
        manager.cancel(first["id"])
        manager.cancel(third["id"])
        wait_for(manager, second["id"], "running")
        manager.cancel(second["id"])
    finally:
        manager.stop()


def test_frozen_skill_wrapper_and_template_settings(tmp_path, monkeypatch):
    fake = str(Path(__file__).parent / "fixtures/workspace_fake_codex.py")
    monkeypatch.setattr("workspace_agents.build_invocation", lambda settings, job, session_id, schema: ([fake], {}))
    skill = write(tmp_path, "skills/paper-read/SKILL.md", "original skill")
    template = write(tmp_path, "papers/_template.md", "original template")
    manager = AgentManager(tmp_path, tmp_path / ".frontierlab")
    manager.update_settings({"paused": True, "template_settings": {"paper-read": {"model": "first"}}})
    task = manager.create_task("paper-read", "inspect", [{"id": "asset", "markdown": "selected"}])
    skill.write_text("changed skill")
    template.write_text("changed template")
    manager.update_settings({"paused": False, "template_settings": {"paper-read": {"model": "second"}}})
    manager.start()
    try:
        completed = wait_for(manager, task["id"], "succeeded")
        attempt = completed["attempts"][0]
        assert attempt["settings"]["model"] == "first"
        job = tmp_path / ".frontierlab/jobs" / task["id"] / "attempts/1"
        payload = json.loads((job / "input.json").read_text())
        assert payload["skills"]["skills/paper-read/SKILL.md"] == "original skill"
        assert payload["skills"]["papers/_template.md"] == "original template"
        assert payload["base_hashes"]["papers/_template.md"] == digest("original template")
        assert "Do not write files" in payload["instructions"]
        assert payload["inputs"][0]["id"] == "asset"
        assert (job / "output.jsonl").is_file()
    finally:
        manager.stop()


def test_action_selection_rejects_stale_revision_and_is_idempotent(tmp_path):
    manager = AgentManager(tmp_path, tmp_path / ".frontierlab")
    asset = {"id": "input-1", "markdown": "selected text"}
    task = manager.create_manual_revision("Imported", [asset], [item("materials/imported.md")])
    action = {"id": "a", "title": "Follow up", "template": "analysis", "prompt": "Analyze", "input_ids": ["input-1"], "reason": "Useful"}
    revision = manager.revision(task["id"])
    revision.update(number=2, actions=[action])
    with manager._db() as db:
        db.execute("INSERT INTO revisions VALUES (?,?,?,?)", (task["id"], 2, json.dumps(revision), "2026-01-01"))
    with pytest.raises(WorkspaceError) as exc:
        manager.select_actions(task["id"], 1, [])
    assert exc.value.status == 409
    with pytest.raises(WorkspaceError) as exc:
        manager.decide(task["id"], 1, "rejected", ["new-material"])
    assert exc.value.status == 409
    assert manager.task(task["id"])["review_status"] == "pending"
    manager.update_settings({"template_settings": {"analysis": {"model": "first", "network": True}}})
    selected = manager.select_actions(task["id"], 2, ["a", "a"])
    manager.update_settings({"template_settings": {"analysis": {"model": "second", "network": False}}})
    repeated = manager.select_actions(task["id"], 2, ["a"])
    assert repeated["task_ids"] == selected["task_ids"]
    assert len(selected["task_ids"]) == 1
    with manager._db() as db:
        row = db.execute("SELECT settings FROM turns WHERE task_id=?", (selected["task_ids"][0],)).fetchone()
    assert json.loads(row["settings"])["model"] == "first"
    assert json.loads(row["settings"])["network"] is True
    context = manager.task(selected["task_ids"][0])["context"]
    assert context[0]["task_id"] == task["id"]
    assert context[0]["revision"] == 2


def test_handoff_is_explicit_bounded_frozen_and_sent_to_cli(tmp_path, monkeypatch):
    fake = str(Path(__file__).parent / "fixtures/workspace_fake_codex.py")
    monkeypatch.setattr("workspace_agents.build_invocation", lambda settings, job, session_id, schema: ([fake], {}))
    manager = AgentManager(tmp_path, tmp_path / ".frontierlab")
    parent = manager.create_manual_revision("First research", [{"id": "input-1", "markdown": "secret source only if selected"}], [item("materials/a.md")], "summary" * 600)
    child = manager.create_task("analysis", "Follow up", [], context_task_ids=[parent["id"], parent["id"]])
    context = child["context"]
    assert len(context) == 1 and context[0]["truncated"]
    assert len(context[0]["summary"]) == 3000
    assert context[0]["review_status"] == "pending"
    assert "secret source" not in json.dumps(context)
    assert child["inputs"] == [] and child["session_id"] == ""
    assert manager.create_task("analysis", "Separate", [])["context"] == []
    assert child["turns"][0]["settings"]["model"] == "gpt-6.3-astra"
    for ids in (["missing"], [parent["id"]] * 6, "all", [3]):
        with pytest.raises(WorkspaceError):
            manager.create_task("analysis", "bad", [], context_task_ids=ids)
    with manager._db() as db:
        db.execute("UPDATE tasks SET review_status='accepted' WHERE id=?", (parent["id"],))
    assert manager.task(child["id"])["context"] == context
    manager.start()
    try:
        finished = wait_for(manager, child["id"], "succeeded")
        job = tmp_path / ".frontierlab/jobs" / child["id"] / "attempts/1/input.json"
        assert json.loads(job.read_text())["context"] == context
        assert finished["session_id"]
    finally:
        manager.stop()
    reopened = AgentManager(tmp_path, tmp_path / ".frontierlab")
    assert reopened.task(child["id"])["context"] == context


def test_inherited_model_configuration_is_frozen_when_enqueued(tmp_path, monkeypatch):
    monkeypatch.setattr("workspace_agents.model_catalog", lambda: {"default_model": "host-first", "default_reasoning_effort": "high"})
    manager = AgentManager(tmp_path, tmp_path / ".frontierlab")
    assert manager.settings()["reasoning_effort"] == "ultra"
    default = manager.create_task("analysis", "Default", [])["turns"][0]["settings"]
    assert default["effective_reasoning_effort"] == "ultra"
    manager.update_settings({"model": "", "reasoning_effort": ""})
    task = manager.create_task("analysis", "Analyze", [])
    monkeypatch.setattr("workspace_agents.model_catalog", lambda: {"default_model": "host-second", "default_reasoning_effort": "low"})
    frozen = manager.task(task["id"])["turns"][0]["settings"]
    assert frozen["model"] == "" and frozen["effective_model"] == "host-first"
    assert frozen["effective_reasoning_effort"] == "high"
    manager.update_settings({"model": "explicit", "reasoning_effort": "medium"})
    current = manager.create_task("analysis", "New", [])["turns"][0]["settings"]
    assert current["effective_model"] == "explicit"
    assert current["effective_reasoning_effort"] == "medium"


def test_second_manager_cannot_interrupt_owner(tmp_path, monkeypatch):
    fake = str(Path(__file__).parent / "fixtures/workspace_fake_codex.py")
    monkeypatch.setattr("workspace_agents.build_invocation", lambda settings, job, session_id, schema: ([fake], {}))
    owner = AgentManager(tmp_path, tmp_path / ".frontierlab")
    other = AgentManager(tmp_path, tmp_path / ".frontierlab")
    owner.start()
    try:
        task = owner.create_task("analysis", "sleep first", [])
        wait_for(owner, task["id"], "running")
        with pytest.raises(WorkspaceError) as exc:
            other.start()
        assert exc.value.status == 409
        other.stop()
        assert owner.task(task["id"])["status"] == "running"
        owner.cancel(task["id"])
        wait_for(owner, task["id"], "cancelled")
    finally:
        owner.stop()
    other.start()
    other.stop()


def test_cli_error_diagnostics_are_redacted(tmp_path, monkeypatch):
    fake = str(Path(__file__).parent / "fixtures/workspace_fake_codex.py")
    monkeypatch.setattr("workspace_agents.build_invocation", lambda settings, job, session_id, schema: ([fake], {}))
    manager = AgentManager(tmp_path, tmp_path / ".frontierlab")
    manager.start()
    try:
        task = manager.create_task("analysis", "auth failure", [])
        finished = wait_for(manager, task["id"], "failed")
        attempt = finished["attempts"][0]
        assert attempt["exit_code"] == 1
        assert "authentication" in attempt["error"]
        assert "secret-value" not in attempt["error"]
        assert "secret-value" not in (tmp_path / ".frontierlab/jobs" / task["id"] / "attempts/1/output.jsonl").read_text()
    finally:
        manager.stop()
