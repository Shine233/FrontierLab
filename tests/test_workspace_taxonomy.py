"""Behavior checks for taxonomy drafts and the existing Publisher review flow."""
import copy
import json
import sys
from concurrent.futures import ThreadPoolExecutor

import pytest
import yaml

sys.path.insert(0, "scripts")

from workspace_agents import AgentManager
from workspace_common import WorkspaceError, connect, digest
from workspace_library import KnowledgeLibrary
from workspace_taxonomy import BUNDLED_PROPOSAL, TaxonomyStore, read_approved_catalog

CATALOG = {
    "directions": [{"id": "geometry", "name": "几何", "aliases": ["Geometry"]},
                   {"id": "vision", "name": "视觉", "aliases": ["Vision"]}],
    "topics": [{"id": "bundle-adjustment", "name": "束调整", "aliases": ["BA", "Bundle Adjustment"],
                "direction_ids": ["geometry", "vision"]}],
}
SOURCE = """---
title: Bundle Adjustment source
direction: [geometry]
prerequisites: [geometry#bundle-adjustment, invented#concept]
custom:
  owner: 保留
  flags: [one, two]
industry: [mapping]
---

# Selected source
BA and [geometry](../../learning/geometry.md#bundle-adjustment).

正文不能改。\x20\x20
"""


def write(root, relative, text):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


@pytest.fixture
def workspace(tmp_path):
    write(tmp_path, "knowledge/taxonomy-proposal.yaml", yaml.safe_dump(CATALOG, allow_unicode=True))
    write(tmp_path, "papers/geometry/source.md", SOURCE)
    write(tmp_path, "learning/geometry.md", '# Geometry\n\n## 束调整 <a id="bundle-adjustment"></a>\nBA\n')
    write(tmp_path, "comparisons/geometry/compare.md", "# Comparison\nBackground only.\n")
    library = KnowledgeLibrary(tmp_path, tmp_path / ".frontierlab")
    library.reindex()
    agents = AgentManager(tmp_path, tmp_path / ".frontierlab")
    return TaxonomyStore(library, agents)


def assignment(asset_id="source"):
    return dict(asset_id=asset_id, direction_ids=["geometry"], topic_ids=["bundle-adjustment"],
                concept_ids=["learning/geometry.md#bundle-adjustment"])


def review(store, values=None, **kwargs):
    return store.create_review([assignment()] if values is None else values, store.snapshot()["revision"], **kwargs)


def test_draft_is_catalog_persistent_and_never_writes_formal_files(workspace):
    store = workspace
    initial = store.snapshot()
    assert initial == {"revision": 0, "draft": CATALOG, "approved": None}
    source = (store.root / "papers/geometry/source.md").read_bytes()
    changed = copy.deepcopy(CATALOG)
    changed["directions"][0]["name"] = "几何研究"
    saved = store.save_draft(changed, 0)
    assert saved == {"revision": 1, "draft": changed, "approved": None}
    reopened = TaxonomyStore(store.library, AgentManager(store.root, store.state_dir))
    assert reopened.snapshot() == saved
    assert reopened.db_path == store.state_dir / "runtime.sqlite3"
    assert not (store.root / "knowledge/taxonomy.yaml").exists()
    assert (store.root / "papers/geometry/source.md").read_bytes() == source
    assert not (store.root / ".git/index").exists()
    with pytest.raises(WorkspaceError) as error:
        reopened.save_draft(CATALOG, 0)
    assert error.value.status == 409


def test_two_instances_use_optimistic_revision(workspace):
    stores = [workspace, TaxonomyStore(workspace.library, workspace.agents)]
    def save(store):
        try:
            return store.save_draft(CATALOG, 0)["revision"]
        except WorkspaceError as exc:
            return exc.status
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(save, stores)) == [1, 409]


@pytest.mark.parametrize("field,value", [
    ("directions", None), ("topics", "x"), ("extra", []),
    ("directions", [{}]), ("directions", [{"id": "Bad ID", "name": "A", "aliases": []}]),
    ("directions", [{"id": "../x", "name": "A", "aliases": []}]),
    ("directions", [{"id": "x" * 65, "name": "A", "aliases": []}]),
    ("directions", [{"id": "x", "name": "A\nB", "aliases": []}]),
    ("directions", [{"id": "x", "name": "bad\ud800", "aliases": []}]),
    ("directions", [{"id": "x", "name": " A ", "aliases": []}]),
    ("directions", [{"id": "x", "name": "A", "aliases": "alias"}]),
    ("directions", [{"id": "x", "name": "A", "aliases": ["one", "ONE"]}]),
    ("directions", [{"id": "x", "name": "A", "aliases": ["a"]}]),
    ("directions", [{"id": "x", "name": "A", "aliases": ["q" * 121]}]),
    ("directions", [{"id": "x", "name": "A", "aliases": [str(i) for i in range(33)]}]),
    ("directions", CATALOG["directions"] * 2),
    ("topics", [{"id": "x", "name": "A", "aliases": [], "direction_ids": ["unknown"]}]),
    ("topics", [{"id": "x", "name": "A", "aliases": [], "direction_ids": ["geometry", "geometry"]}]),
    ("topics", [{"id": "x", "name": "A", "aliases": [], "direction_ids": "geometry"}]),
])
def test_invalid_catalog_is_rejected_without_revision_change(workspace, field, value):
    invalid = copy.deepcopy(CATALOG)
    invalid[field] = value
    with pytest.raises(WorkspaceError):
        workspace.save_draft(invalid, 0)
    assert workspace.snapshot()["revision"] == 0


@pytest.mark.parametrize("expected", [None, True, -1, "0", 0.0])
def test_revision_requires_an_integer(workspace, expected):
    with pytest.raises(WorkspaceError):
        workspace.save_draft(CATALOG, expected)
    with pytest.raises(WorkspaceError):
        workspace.create_review([], expected)


def test_limits_duplicate_names_and_independent_topics(workspace):
    invalid = copy.deepcopy(CATALOG)
    invalid["directions"].append({"id": "other", "name": "Other", "aliases": ["geometry"]})
    with pytest.raises(WorkspaceError):
        workspace.save_draft(invalid, 0)
    invalid["directions"] = [{"id": "d" + str(i), "name": str(i), "aliases": []} for i in range(129)]
    with pytest.raises(WorkspaceError):
        workspace.save_draft(invalid, 0)
    invalid["directions"] = CATALOG["directions"]
    invalid["topics"] = [{"id": "t" + str(i), "name": str(i), "aliases": [], "direction_ids": []} for i in range(513)]
    with pytest.raises(WorkspaceError):
        workspace.save_draft(invalid, 0)
    independent = copy.deepcopy(CATALOG)
    independent["topics"][0]["direction_ids"] = []
    assert workspace.save_draft(independent, 0)["draft"] == independent


def test_read_approved_validates_missing_invalid_and_symlink(tmp_path):
    assert read_approved_catalog(tmp_path) is None
    target = write(tmp_path, "knowledge/taxonomy.yaml", yaml.safe_dump(CATALOG, allow_unicode=True))
    assert read_approved_catalog(tmp_path) == CATALOG
    for content in ("[]", "{directions: [], topics: [], extra: 1}", "directions: [", "directions: []\ndirections: []\ntopics: []\n", "x" * (256 * 1024 + 1)):
        target.write_text(content)
        with pytest.raises(WorkspaceError):
            read_approved_catalog(tmp_path)
    target.unlink()
    target.symlink_to(tmp_path / "missing.yaml")
    with pytest.raises(WorkspaceError):
        read_approved_catalog(tmp_path)


def test_default_bundled_proposal_and_existing_assets_only(tmp_path):
    write(tmp_path, "learning/local.md", "# Local Feature Matching\nLightGlue\n")
    library = KnowledgeLibrary(tmp_path, tmp_path / ".frontierlab")
    library.reindex()
    store = TaxonomyStore(library, AgentManager(tmp_path, library.state_dir))
    assert store.snapshot()["draft"] == yaml.safe_load(BUNDLED_PROPOSAL.read_text())
    assert {term["id"] for term in store.snapshot()["draft"]["directions"]} == {
        "3d-reconstruction", "world-models", "image-matching", "vision-foundation-models", "visual-localization"}
    assert [item["path"] for item in store.suggestions()] == ["learning/local.md"]
    assert store.suggestions()[0]["topic_ids"] == ["local-feature-matching"]
    assert not (tmp_path / "knowledge/taxonomy.yaml").exists()
    assert not (tmp_path / "knowledge/taxonomy-proposal.yaml").exists()


def test_approved_catalog_seeds_new_store_and_is_read_live(tmp_path):
    target = write(tmp_path, "knowledge/taxonomy.yaml", yaml.safe_dump(CATALOG, allow_unicode=True))
    library = KnowledgeLibrary(tmp_path, tmp_path / ".frontierlab")
    store = TaxonomyStore(library, AgentManager(tmp_path, library.state_dir))
    assert store.snapshot()["draft"] == CATALOG
    changed = copy.deepcopy(CATALOG)
    changed["topics"] = []
    target.write_text(yaml.safe_dump(changed, allow_unicode=True))
    assert store.snapshot()["approved"] == changed
    assert store.snapshot()["draft"] == CATALOG


def test_suggestions_explain_explicit_fields_links_terms_and_uncertainty(workspace):
    suggested = workspace.suggestions("source")[0]
    assert suggested["asset_id"] == "source"
    assert suggested["direction_ids"] == ["geometry"]
    assert suggested["topic_ids"] == ["bundle-adjustment"]
    assert "learning/geometry.md#bundle-adjustment" in suggested["concept_ids"]
    assert set(suggested["concept_ids"]) <= {item["id"] for item in workspace.library.concepts()}
    assert any("direction" in reason for reason in suggested["reasons"])
    assert any("术语匹配" in reason for reason in suggested["reasons"])
    assert any("invented#concept" in reason for reason in suggested["uncertainties"])
    assert not suggested["needs_import_review"]
    comparison = next(item for item in workspace.suggestions() if item["path"].startswith("comparisons/"))
    assert comparison["topic_ids"] == []  # BA must not match Background.


def test_link_and_prerequisite_only_use_resolved_stable_concepts(workspace):
    path = workspace.root / "papers/geometry/source.md"
    path.write_text('---\nconcept_ids: [invented]\nprerequisites: [geometry#bundle-adjustment]\n---\n[learn](../../learning/geometry.md#bundle-adjustment)\n')
    suggested = workspace.suggestions("source")[0]
    assert suggested["concept_ids"] == ["learning/geometry.md#bundle-adjustment"]
    path.write_text('[learn](../../learning/geometry.md#bundle-adjustment)\n')
    suggested = workspace.suggestions("source")[0]
    assert suggested["concept_ids"] == ["learning/geometry.md#bundle-adjustment"]
    assert any("Markdown 链接" in reason for reason in suggested["reasons"])


def test_incidental_body_mentions_and_generic_headings_do_not_classify(workspace):
    write(workspace.root, "learning/other.md", "# Theory\n\n## 前置知识\n\n## 常见误区\n")
    path = workspace.root / "papers/geometry/source.md"
    path.write_text('---\ntitle: SIFT\n---\n# SIFT\n\n对比提到 Bundle Adjustment、BA 和 Geometry。\n\n## 前置知识\n\n## 常见误区\n')
    workspace.library.reindex()
    suggested = workspace.suggestions("source")[0]
    assert suggested["direction_ids"] == []
    assert suggested["topic_ids"] == []
    assert suggested["concept_ids"] == []


def test_inbox_suggested_but_rejected_for_classification_writeback(workspace):
    imported = workspace.library.import_text("BA note", "Bundle Adjustment")
    before = {path: path.read_bytes() for path in workspace.library.imports_dir.rglob("*") if path.is_file()}
    suggestion = workspace.suggestions(imported["id"])[0]
    assert {"asset_id", "title", "path", "status", "direction_ids", "topic_ids", "concept_ids", "reasons"} <= suggestion.keys()
    assert suggestion["status"] == "needs_import_review"
    assert suggestion["needs_import_review"] is True
    assert suggestion["topic_ids"] == ["bundle-adjustment"]
    with pytest.raises(WorkspaceError, match="needs_import_review"):
        review(workspace, [assignment(imported["id"])])
    assert all(path.read_bytes() == content for path, content in before.items())
    assert workspace.agents.list_tasks() == []


def test_selected_only_candidates_preserve_metadata_body_and_require_review(workspace):
    store = workspace
    original = (store.root / "papers/geometry/source.md").read_bytes()
    untouched = (store.root / "learning/geometry.md").read_bytes()
    task = review(store)
    assert task["id"] and task["template"] == "manual"
    assert task["review_status"] == "pending" and task["status"] == "succeeded"
    assert task["turns"] == task["attempts"] == []
    revision = task["revisions"][-1]
    assert [item["path"] for item in revision["items"]] == ["knowledge/taxonomy.yaml", "papers/geometry/source.md"]
    candidate = revision["items"][1]
    assert candidate["dependencies"] == [revision["items"][0]["id"]]
    assert candidate["base_hash"] == digest(original)
    assert candidate["sources"] == ["source"]
    assert task["inputs"][0]["markdown"] == original.decode()
    assert not (store.root / "knowledge/taxonomy.yaml").exists()
    assert (store.root / "papers/geometry/source.md").read_bytes() == original
    with pytest.raises(WorkspaceError, match="Missing dependency"):
        store.publisher.preview(revision, [candidate["id"]])
    selected = [item["id"] for item in revision["items"]]
    assert len(store.publisher.preview(revision, selected)["files"]) == 2
    assert store.publisher.apply(revision, selected, operation_id="taxonomy-selected")["status"] == "complete"
    updated = (store.root / candidate["path"]).read_text()
    metadata = yaml.safe_load(updated.split("---", 2)[1])
    assert metadata["custom"] == {"owner": "保留", "flags": ["one", "two"]}
    assert metadata["industry"] == ["mapping"] and metadata["direction"] == ["geometry"]
    assert metadata["direction_ids"] == ["geometry"]
    assert metadata["topic_ids"] == ["bundle-adjustment"]
    assert metadata["concept_ids"] == ["learning/geometry.md#bundle-adjustment"]
    assert updated.split("---", 2)[2] == SOURCE.split("---", 2)[2]
    assert read_approved_catalog(store.root) == CATALOG
    assert (store.root / "learning/geometry.md").read_bytes() == untouched
    assert AgentManager(store.root, store.state_dir).task(task["id"])["revisions"] == task["revisions"]


def test_catalog_only_and_partial_acceptance_leave_other_files_unchanged(workspace):
    task = review(workspace, [])
    revision = task["revisions"][-1]
    assert len(revision["items"]) == 1
    workspace.publisher.apply(revision, ["taxonomy-catalog"], operation_id="catalog-only")
    task = review(workspace)
    revision = task["revisions"][-1]
    workspace.publisher.apply(revision, ["taxonomy-catalog"], operation_id="first-part")
    assert (workspace.root / "papers/geometry/source.md").read_text() == SOURCE
    workspace.publisher.apply(revision, ["taxonomy-asset-1"], operation_id="second-part")
    assert "direction_ids:" in (workspace.root / "papers/geometry/source.md").read_text()


def test_without_catalog_requires_approved_ids_and_guards_current_catalog(workspace):
    with pytest.raises(WorkspaceError):
        review(workspace, include_catalog=False)
    target = write(workspace.root, "knowledge/taxonomy.yaml", yaml.safe_dump(CATALOG, allow_unicode=True))
    original = target.read_bytes()
    changed = copy.deepcopy(CATALOG)
    changed["directions"].append({"id": "draft-only", "name": "草案", "aliases": []})
    workspace.save_draft(changed, 0)
    values = assignment()
    values["direction_ids"] = ["draft-only"]
    with pytest.raises(WorkspaceError, match="未知 ID"):
        review(workspace, [values], include_catalog=False)
    revision = review(workspace, include_catalog=False)["revisions"][-1]
    guard = revision["items"][0]
    assert guard["content"].encode() == original
    assert guard["base_hash"] == digest(original)
    target.write_text(yaml.safe_dump({"directions": [], "topics": []}))
    with pytest.raises(WorkspaceError) as error:
        workspace.publisher.apply(revision, [item["id"] for item in revision["items"]])
    assert error.value.status == 409
    assert (workspace.root / "papers/geometry/source.md").read_text() == SOURCE


@pytest.mark.parametrize("target", ["papers/geometry/source.md", "knowledge/taxonomy.yaml"])
def test_post_review_file_and_catalog_changes_conflict(workspace, target):
    task = review(workspace)
    revision = task["revisions"][-1]
    write(workspace.root, target, "human edit")
    with pytest.raises(WorkspaceError) as error:
        workspace.publisher.apply(revision, [item["id"] for item in revision["items"]])
    assert error.value.status == 409
    assert (workspace.root / target).read_text() == "human edit"


@pytest.mark.parametrize("target", ["papers/geometry/source.md", "knowledge/taxonomy.yaml"])
def test_read_to_manual_snapshot_race_retains_original_hash(workspace, monkeypatch, target):
    original = workspace.agents.create_manual_revision
    def interleave(*args, **kwargs):
        write(workspace.root, target, "human edit during candidate generation")
        return original(*args, **kwargs)
    monkeypatch.setattr(workspace.agents, "create_manual_revision", interleave)
    task = review(workspace)
    revision = task["revisions"][-1]
    candidate = next(item for item in revision["items"] if item["path"] == target)
    expected = digest(SOURCE) if target.endswith("source.md") else None
    assert candidate["base_hash"] == expected
    assert task["base_hashes"][target] == expected
    with pytest.raises(WorkspaceError) as error:
        workspace.publisher.apply(revision, [item["id"] for item in revision["items"]])
    assert error.value.status == 409


@pytest.mark.parametrize("field,value", [("direction_ids", ["unknown"]), ("topic_ids", ["unknown"]),
    ("concept_ids", ["bundle-adjustment"]), ("concept_ids", ["invented"]), ("direction_ids", "geometry"),
    ("topic_ids", ["bundle-adjustment", "bundle-adjustment"]), ("asset_id", "missing")])
def test_invalid_assignment_never_creates_a_task(workspace, field, value):
    values = assignment()
    values[field] = value
    with pytest.raises(WorkspaceError):
        review(workspace, [values])
    assert workspace.agents.list_tasks() == []


def test_empty_duplicate_stale_and_invalid_selection_rejected(workspace):
    for values in (None, {}, [None], [assignment(), assignment()], [assignment()] * 101):
        with pytest.raises(WorkspaceError):
            workspace.create_review(values, 0)
    with pytest.raises(WorkspaceError):
        workspace.create_review([], 0, include_catalog=False)
    with pytest.raises(WorkspaceError):
        workspace.create_review([], 0, include_catalog="true")
    workspace.save_draft(CATALOG, 0)
    with pytest.raises(WorkspaceError) as error:
        workspace.create_review([assignment()], 0)
    assert error.value.status == 409
    assert workspace.agents.list_tasks() == []


@pytest.mark.parametrize("content", ["---\ntitle: A\n", "---\n- list\n---\nBody", "---\ncustom: A\ncustom: B\n---\nBody", "---\nx: [\n---\nBody"])
def test_invalid_frontmatter_is_rejected_instead_of_losing_data(workspace, content):
    target = workspace.root / "papers/geometry/source.md"
    target.write_text(content)
    with pytest.raises(WorkspaceError):
        review(workspace)
    assert target.read_text() == content
    assert workspace.agents.list_tasks() == []


def test_frontmatterless_and_crlf_body_preserved(workspace):
    target = workspace.root / "papers/geometry/source.md"
    for content in ("# Source\n\n原文  \n", "---\r\ncustom: preserved\r\n---\r\n\r\n# 原文\r\nline  \r\n"):
        target.write_bytes(content.encode())
        candidate = review(workspace)["revisions"][-1]["items"][1]
        expected_body = content.split("---\r\n", 2)[2] if content.startswith("---") else content
        assert candidate["content"].endswith(expected_body)
        assert target.read_bytes() == content.encode()


def test_formal_boundary_and_disappeared_assets(workspace):
    target = workspace.root / "papers/geometry/source.md"
    target.unlink()
    assert workspace.suggestions("source") == []
    with pytest.raises(WorkspaceError):
        review(workspace)
    target.symlink_to(workspace.root / "learning/geometry.md")
    with pytest.raises(WorkspaceError):
        review(workspace)
    with connect(workspace.library.index) as db:
        row = json.loads(db.execute("SELECT data FROM assets WHERE id='source'").fetchone()[0])
        row["path"] = "../outside.md"
        db.execute("UPDATE assets SET data=? WHERE id='source'", (json.dumps(row),))
    with pytest.raises(WorkspaceError):
        review(workspace)


def test_yaml_formal_records_are_not_classification_candidates(workspace):
    target = write(workspace.root, "knowledge/capabilities/demo.yaml", "id: yaml-record\nname: Example\n")
    workspace.library.reindex()
    assert not any(item["asset_id"] == "yaml-record" for item in workspace.suggestions())
    with pytest.raises(WorkspaceError, match="Markdown"):
        review(workspace, [assignment("yaml-record")])
    assert target.read_text() == "id: yaml-record\nname: Example\n"


def test_interrupted_manual_finalization_leaves_no_writable_candidate(workspace, monkeypatch):
    original = workspace.agents.create_manual_revision
    def interrupted(*args, **kwargs):
        original(*args, **kwargs)
        raise RuntimeError("interrupted before finalization")
    monkeypatch.setattr(workspace.agents, "create_manual_revision", interrupted)
    with pytest.raises(RuntimeError):
        review(workspace)
    task = workspace.agents.list_tasks()[0]
    assert workspace.agents.revision(task["id"])["items"] == []
    assert (workspace.root / "papers/geometry/source.md").read_text() == SOURCE
    assert not (workspace.root / "knowledge/taxonomy.yaml").exists()


def test_unknown_yaml_merged_fields_preserved(workspace):
    original = '---\nbase: &base\n  owner: old\n  flags: [keep]\ncustom:\n  <<: *base\n  owner: 保留\n---\n\n# 原文\n'
    write(workspace.root, "papers/geometry/source.md", original)
    candidate = review(workspace)["revisions"][-1]["items"][1]
    metadata = yaml.safe_load(candidate["content"].split("---", 2)[1])
    assert metadata["base"] == {"owner": "old", "flags": ["keep"]}
    assert metadata["custom"] == {"owner": "保留", "flags": ["keep"]}
    assert candidate["content"].endswith("\n# 原文\n")


def test_file_and_catalog_size_bounds(workspace):
    invalid = copy.deepcopy(CATALOG)
    invalid["topics"] = [{"id": "t" + str(i), "name": str(i),
        "aliases": [f"{i}-{j}-" + "x" * 100 for j in range(32)], "direction_ids": []} for i in range(512)]
    with pytest.raises(WorkspaceError, match="大小限制"):
        workspace.save_draft(invalid, 0)
    with (workspace.root / "papers/geometry/source.md").open("wb") as file:
        file.truncate(10 * 1024 * 1024 + 1)
    with pytest.raises(WorkspaceError, match="大小限制"):
        review(workspace)
    assert workspace.agents.list_tasks() == []


def test_assignment_targets_and_template_boundaries(workspace):
    with connect(workspace.library.index) as db:
        row = json.loads(db.execute("SELECT data FROM assets WHERE id='source'").fetchone()[0])
        row["id"] = "second-id"
        db.execute("INSERT INTO assets VALUES (?,?)", (row["id"], json.dumps(row)))
    with pytest.raises(WorkspaceError, match="重复文件"):
        review(workspace, [assignment(), assignment("second-id")])
    target = write(workspace.root, "papers/geometry/_template.md", SOURCE)
    with connect(workspace.library.index) as db:
        row["id"] = "source"
        row["path"] = "papers/geometry/_template.md"
        db.execute("UPDATE assets SET data=? WHERE id='source'", (json.dumps(row),))
    with pytest.raises(WorkspaceError, match="Markdown"):
        review(workspace)
    assert target.read_text() == SOURCE
