import concurrent.futures
import json
import sys

import pytest

sys.path.insert(0, "scripts")
from workspace_agents import AgentManager
from workspace_common import WorkspaceError, connect
from workspace_library import KnowledgeLibrary
from workspace_publish import Publisher
from workspace_research import ResearchInbox, decorate_clues


@pytest.fixture
def inbox(tmp_path):
    library = KnowledgeLibrary(tmp_path, tmp_path / ".frontierlab")
    agents = AgentManager(tmp_path, library.state_dir)
    research = ResearchInbox(library, agents)
    item = library.import_text("Method", "# Method\n\n来源：https://example.org\n\n关注问题：核实动态\n", "research_clue", "https://example.org")
    return research, item


def test_overlay_concurrency_archive_and_frozen_task(inbox):
    research, saved = inbox
    identifier = saved["id"]
    original = research.library.original_path(identifier).read_bytes()
    def edit(note):
        try:
            return research.update(identifier, 0, title="新方法", note=note)["research_revision"]
        except WorkspaceError as error:
            return error.status
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(edit, ["one", "two"])) == [1, 409]
    changed = research.list_clues()[0]
    archived = research.update(identifier, 1, archived=True)
    assert research.list_clues() == []
    assert research.list_clues(True)[0]["research_archived"]
    with pytest.raises(WorkspaceError):
        research.analyze(identifier, 2, "analysis")
    restored = research.update(identifier, archived["research_revision"], archived=False)
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        tasks = list(pool.map(lambda _: research.analyze(identifier, restored["research_revision"], "analysis"), range(2)))
    assert tasks[0]["id"] == tasks[1]["id"]
    assert len(research.agents.list_tasks()) == 1
    assert tasks[0]["inputs"][0]["research_note"] == changed["research_note"]
    research.update(identifier, 4, note="later")
    assert research.agents.task(tasks[0]["id"])["inputs"][0]["research_note"] != "later"
    assert research.library.original_path(identifier).read_bytes() == original
    assert json.loads((research.library.imports_dir / identifier / "manifest.json").read_text())["title"] == "Method"


def test_only_accepted_existing_formal_output_counts_as_analyzed(inbox):
    research, source = inbox
    candidate = {"id": "paper", "title": "Result", "kind": "paper", "path": "papers/geometry/result.md", "content": "# Result\n", "sources": [source["id"]], "dependencies": []}
    task = research.agents.create_manual_revision("Analysis", [source], [candidate])
    linked = research.link_task(source["id"], 0, task["id"])
    assert linked["research_state"] == "pending_review"
    research.agents.decide(task["id"], 1, "accepted", ["paper"])
    assert research.list_clues()[0]["research_state"] == "pending_review"
    publisher = Publisher(research.library.root, research.library.state_dir)
    publisher.apply(task["revisions"][0], ["paper"], operation_id="research-test")
    analyzed = research.list_clues()[0]
    assert analyzed["research_state"] == "analyzed"
    assert analyzed["research_outputs"] == [candidate["path"]]
    (research.library.root / candidate["path"]).unlink()
    assert research.list_clues()[0]["research_state"] == "pending_review"
    research.agents.decide(task["id"], 1, "rejected", ["paper"])
    assert research.list_clues()[0]["research_state"] == "rejected"
    with connect(research.database) as db:
        db.execute("UPDATE tasks SET status='failed' WHERE id=?", (task["id"],))
    assert research.list_clues()[0]["research_state"] == "failed"
    with connect(research.database) as db:
        db.execute("UPDATE tasks SET status='cancelled' WHERE id=?", (task["id"],))
    assert research.list_clues()[0]["research_state"] == "cancelled"


def test_validation_and_unrelated_tasks(inbox):
    research, source = inbox
    for changes in ({"title": ""}, {"note": "x" * 1501}, {"archived": 1}, {"unknown": True}, {}):
        with pytest.raises(WorkspaceError):
            research.update(source["id"], 0, **changes)
    for revision in (None, True, -1, "0"):
        with pytest.raises(WorkspaceError):
            research.update(source["id"], revision, note="x")
    for identifier in ("../a", [], "a" * 32):
        with pytest.raises(WorkspaceError):
            research.update(identifier, 0, note="x")
    for template, prompt in (([], ""), ("analysis", None), ("analysis", "x" * 4001)):
        with pytest.raises(WorkspaceError):
            research.analyze(source["id"], 0, template, prompt)
    task = research.agents.create_task("analysis", "other", [])
    with pytest.raises(WorkspaceError):
        research.link_task(source["id"], 0, task["id"])
    assert research.list_clues()[0]["research_state"] == "saved"


def test_decorate_before_runtime_initialization(tmp_path):
    clue = {"id": "a" * 32, "title": "Clue", "kind": "research_clue", "markdown": "关注问题：question"}
    assert decorate_clues(tmp_path, [clue])[0]["research_note"] == "question"
    assert not (tmp_path / "runtime.sqlite3").exists()


def test_overlay_survives_backup_restore(inbox, tmp_path):
    from workspace_backup import create_backup, restore_backup
    research, source = inbox
    research.update(source["id"], 0, title="Retained", note="Retained note", archived=True)
    archive = create_backup(research.library.root, research.library.state_dir)
    target = tmp_path.parent / (tmp_path.name + "-restored")
    restore_backup(archive["path"], target)
    library = KnowledgeLibrary(target, target / ".frontierlab")
    restored = ResearchInbox(library, AgentManager(target, library.state_dir))
    assert restored.list_clues() == []
    assert restored.list_clues(True)[0]["title"] == "Retained"
    assert restored.list_clues(True)[0]["research_note"] == "Retained note"
