import io
import json
import sqlite3
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from workspace_common import WorkspaceError
from workspace_library import KnowledgeLibrary


def test_research_backlog_resolves_existing_papers_not_evaluation(tmp_path):
    write(tmp_path, "reports/research-backlog.yaml", """updated_at: '2026-12-02'
notes: [Historical tier completed]
items:
  - {id: baseline, title: Base, kind: gap, priority: P0, description: Gap, template: deep-analysis, paper_keys: [Base], source: {path: ROADMAP.md, line: 1}}
  - {id: newer, title: New, kind: analysis, priority: P1, description: Read, template: deep-analysis, paper_ids: [2025-new], source: {path: ROADMAP.md, line: 2}}
  - {id: evaluate, title: Base effect, kind: evaluation, priority: P0, description: Measure, template: deep-analysis, paper_keys: [Base], source: {path: ROADMAP.md, line: 3}}
""")
    library = KnowledgeLibrary(tmp_path, tmp_path / ".frontierlab")
    snapshot = {"papers": [{"id": "2024-base", "short_name": "Base", "status": "compared"}, {"id": "2025-new", "status": "planned"}]}
    result = library.research_backlog(snapshot)
    assert result["counts"] == {"pending": 2, "analysis": 1, "evaluation": 1, "gap": 0}
    assert result["items"][0]["paper_ids"] == ["2024-base"]
    assert result["items"][0]["remaining_paper_keys"] == []
    assert [item["status"] for item in result["items"]] == ["analyzed", "pending", "pending"]
    snapshot["papers"][1]["status"] = "analyzed"
    assert library.research_backlog(snapshot)["counts"]["analysis"] == 0


def test_research_backlog_missing_or_invalid_is_visible_without_blocking_library(tmp_path):
    library = KnowledgeLibrary(tmp_path, tmp_path / ".frontierlab")
    assert library.research_backlog({"papers": []})["items"] == []
    write(tmp_path, "reports/research-backlog.yaml", "items: malformed")
    assert "未能加载" in library.research_backlog({"papers": []})["notes"][0]
    write(tmp_path, "reports/research-backlog.yaml", """items:
  - {id: bad, title: Bad, kind: gap, priority: P0, description: Bad, template: deep-analysis, source: {path: ../private.md, line: 1}}
""")
    assert library.research_backlog({"papers": []})["items"] == []


def test_registered_candidates_are_distinct_from_priority_backlog(tmp_path):
    write(tmp_path, "indices/frontier-scans/history.jsonl", '\n' + json.dumps({"window": "2026-07-31", "ids": ["arxiv:2501.12345v2", {"id": "2502.12345", "title": "Pending", "direction": "geometry"}, "2503.12345"]}) + '\n')
    write(tmp_path, "indices/frontier-scans/2026-07-31.md", "| arXiv | 奖项 | 方向 | 标题 | code |\n| 2503.12345 | oral | geometry | Historical title | unknown |\n")
    library = KnowledgeLibrary(tmp_path, tmp_path / ".frontierlab")
    result = library.research_backlog({"papers": [{"id": "base", "arxiv": "https://arxiv.org/abs/2501.12345", "status": "compared"}]})
    assert result["counts"]["pending"] == 0
    assert result["history"]["registered"] == 3
    assert result["history"]["analyzed"] == 1
    assert result["history"]["unfiled"] == 2
    assert result["history"]["items"][0]["source"]["line"] == 2
    assert result["history"]["items"][1]["title"] == "Historical title"
    assert result["history"]["items"][1]["source"]["path"] == "indices/frontier-scans/2026-07-31.md"
    write(tmp_path, "indices/frontier-scans/history.jsonl", "invalid")
    broken = library.research_backlog({"papers": []})
    assert broken["history"]["registered"] == 0
    assert "未能完整读取" in broken["notes"][0]


def pdf_bytes():
    objects = [b'<< /Type /Catalog /Pages 2 0 R >>',
               b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
               b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 300] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',
               b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
    stream = b'BT /F1 14 Tf 30 200 Td (PDF Bundle Adjustment) Tj ET'
    objects.append(b'<< /Length %d >>\nstream\n' % len(stream) + stream + b'\nendstream')
    result = b'%PDF-1.4\n'
    offsets = [0]
    for index, obj in enumerate(objects, 1):
        offsets.append(len(result))
        result += f'{index} 0 obj\n'.encode() + obj + b'\nendobj\n'
    offset = len(result)
    result += f'xref\n0 {len(offsets)}\n0000000000 65535 f \n'.encode()
    result += b''.join(f'{value:010} 00000 n \n'.encode() for value in offsets[1:])
    return result + f'trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{offset}\n%%EOF\n'.encode()


def write(root, relative, text):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def pptx_bytes():
    ns = "http://schemas.openxmlformats.org/drawingml/2006/main"
    slide = f'<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:a="{ns}"><a:t>Bundle Adjustment</a:t></p:sld>'
    notes = f'<p:notes xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:a="{ns}"><a:t>Speaker note</a:t></p:notes>'
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        archive.writestr("ppt/slides/slide1.xml", slide)
        archive.writestr("ppt/notesSlides/notesSlide1.xml", notes)
    return output.getvalue()


def test_reindex_preserves_formal_fields_and_stable_concepts(tmp_path):
    write(tmp_path, "papers/vision/a.md", "---\ntitle: A\ndirection: [vision]\ncustom: 中文\n---\n# A\n")
    write(tmp_path, "learning/geometry.md", "# 束调整\n## BA\n")
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "add", "."], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=Test", "-c", "user.email=test@example.org", "commit", "-qm", "Initial"], check=True)
    library = KnowledgeLibrary(tmp_path, tmp_path / ".frontierlab")
    report = library.reindex()
    assert report["total"] >= 2
    asset = library.asset("a")
    assert asset["metadata"]["custom"] == "中文"
    assert any(item["id"] == "learning/geometry.md#束调整" for item in library.concepts())
    assert any(item["id"] == "learning/geometry.md#ba" for item in library.concepts())
    assert library.snapshot()["source_commit"]
    assert library.search("BA")["total"] >= 1
    assert library.search(scope="formal", direction="vision")["total"] == 1
    assert library.search(scope="formal", kind="paper")["total"] == 1


def test_concept_explicit_anchor_matches_prerequisite_and_line_range(tmp_path):
    write(tmp_path, 'learning/basics-3d-geometry.md',
          '---\ntitle: Geometry\n---\n# Geometry\n\n## 6. Bundle Adjustment（BA） <a id="bundle-adjustment"></a>\nDetails\n### Formula\nMath\n## Next\n')
    library = KnowledgeLibrary(tmp_path, tmp_path / '.frontierlab')
    concepts = library.concepts()
    concept = next(item for item in concepts if item['anchor'] == 'bundle-adjustment')
    assert concept['id'] == 'learning/basics-3d-geometry.md#bundle-adjustment'
    assert concept['title'] == '6. Bundle Adjustment（BA）'
    assert concept['source_type'] == 'explicit_anchor'
    assert concept['locator']['line_start'] == 6
    assert concept['locator']['line_end'] == 9
    assert 'ba' in concept['aliases']
    assert next(item for item in concepts if item['title'] == 'Formula')['source_type'] == 'heading'


def test_imports_are_durable_filtered_and_duplicate_safe(tmp_path):
    library = KnowledgeLibrary(tmp_path, tmp_path / ".frontierlab")
    imported = library.import_text("笔记", "bundle adjustment 的 BA 说明", source_url="https://example.org")
    assert imported["scope"] == "inbox"
    assert imported["metadata"]["source_url"] == "https://example.org"
    duplicate = library.import_text("同一笔记", "bundle adjustment 的 BA 说明")
    assert duplicate["duplicate"] is True
    reopened = KnowledgeLibrary(tmp_path, tmp_path / ".frontierlab")
    assert reopened.asset(imported["id"])["markdown"].startswith("bundle")
    assert reopened.original_path(imported["id"]).is_file()
    assert reopened.search("BA", scope="inbox")["total"] == 1
    with pytest.raises(WorkspaceError):
        reopened.original_path("../etc/passwd")


def test_accepted_material_retains_original_and_inbox_history(tmp_path):
    library = KnowledgeLibrary(tmp_path, tmp_path / '.frontierlab')
    imported = library.import_file('课程.txt', '课程正文'.encode(), kind='course')
    write(tmp_path, 'materials/imported/course.md',
          f"---\nid: material-1\ntitle: 课程\ntype: course\nimport_id: {imported['id']}\nname: 课程.txt\n---\n课程正文\n")
    library.reindex()
    formal = library.asset('material-1')
    assert formal['scope'] == 'formal'
    assert formal['kind'] == 'course'
    assert formal['metadata']['name'] == '课程.txt'
    assert library.original_path(formal['metadata']['import_id']).read_bytes() == '课程正文'.encode()
    assert library.asset(imported['id'])['scope'] == 'inbox'
    assert library.search('课程', scope='formal')['total'] == 1
    assert library.search('课程', scope='inbox')['total'] == 1


def test_file_extractors_and_honest_missing_ocr(tmp_path):
    library = KnowledgeLibrary(tmp_path, tmp_path / ".frontierlab")
    pdf = library.import_file("brief.pdf", b"not a pdf")
    assert pdf["status"] in {"extraction_failed", "needs_extraction"}
    ppt = library.import_file("talk.pptx", pptx_bytes(), kind="talk")
    assert "Bundle Adjustment" in ppt["markdown"]
    assert any(location["part"] == "notes" for location in ppt["metadata"]["locations"])
    image = library.import_file("diagram.png", b"PNG")
    assert image["status"] == "needs_extraction"
    assert image["metadata"]["extraction"]
    with pytest.raises(WorkspaceError):
        library.import_file("old.ppt", b"legacy")


def test_project_preview_is_explicit_and_records_git_state(tmp_path):
    project = tmp_path / "project"
    write(project, "README.md", "# project\n")
    write(project, "src/main.py", "print('ok')\n")
    write(project, "secrets/token.txt", "secret\n")
    write(project, "datasets/raw.txt", "data\n")
    subprocess.run(["git", "init", "-q", str(project)], check=True)
    subprocess.run(["git", "-C", str(project), "add", "README.md", "src/main.py"], check=True)
    subprocess.run(["git", "-C", str(project), "-c", "user.name=Test", "-c", "user.email=test@example.org", "commit", "-qm", "Initial"], check=True)
    library = KnowledgeLibrary(tmp_path, tmp_path / ".frontierlab")
    preview = library.preview_project(project, ["README.md", "src/main.py"])
    assert preview["commit"]
    assert preview["dirty"] is True
    imported = library.import_project(project, ["README.md", "src/main.py"], contribution="implemented the example")
    assert imported["metadata"]["commit"] == preview["commit"]
    assert imported["metadata"]["locations"][1]["path"] == "src/main.py"
    with pytest.raises(WorkspaceError):
        library.preview_project(project, ["secrets/token.txt"])
    with pytest.raises(WorkspaceError):
        library.import_project(project, ["README.md"], contribution="")


def test_project_rejects_git_ignored_file_and_gitlink(tmp_path):
    project = tmp_path / 'project'
    write(project, '.gitignore', '*.txt\n')
    write(project, 'README.txt', 'ignored')
    write(project, 'README.md', 'selected')
    write(project, 'nested/README.md', 'submodule content')
    write(project, 'docs/allowed.md', 'allowed')
    write(project, 'docs/submodule/readme.md', 'other submodule')
    subprocess.run(['git', 'init', '-q', str(project)], check=True)
    subprocess.run(['git', '-C', str(project), 'update-index', '--add', '--cacheinfo',
                    '160000,' + 'a' * 40 + ',nested'], check=True)
    subprocess.run(['git', '-C', str(project), 'update-index', '--add', '--cacheinfo',
                    '160000,' + 'b' * 40 + ',docs/submodule'], check=True)
    library = KnowledgeLibrary(tmp_path, tmp_path / '.frontierlab')
    with pytest.raises(WorkspaceError, match='Git 忽略.*README.txt'):
        library.preview_project(project, ['README.txt'])
    with pytest.raises(WorkspaceError, match='子模块.*nested'):
        library.preview_project(project, ['nested/README.md'])
    assert library.preview_project(project, ['README.md'])['files'][0]['path'] == 'README.md'
    assert library.preview_project(project, ['docs/allowed.md'])['files'][0]['path'] == 'docs/allowed.md'


def test_duplicate_formal_ids_report_paths_and_preserve_index(tmp_path):
    write(tmp_path, 'materials/a.md', '---\nid: repeated\ntitle: First\n---\nfirst\n')
    library = KnowledgeLibrary(tmp_path, tmp_path / '.frontierlab')
    library.reindex()
    write(tmp_path, 'knowledge/b.md', '---\nid: repeated\ntitle: Second\n---\nsecond\n')
    with pytest.raises(WorkspaceError, match='资产 ID 重复: repeated') as error:
        library.reindex()
    assert 'materials/a.md' in str(error.value)
    assert 'knowledge/b.md' in str(error.value)
    assert library.asset('repeated')['title'] == 'First'


def test_formal_metadata_materials_and_filters(tmp_path):
    metadata = "title: 中文课程\ntype: course\ndirection: [vision, mapping]\nindustry: [robotics]\nconcept: [束调整]\nlearning_state: studying\nextra: {nested: [one, two]}\nimport_id: abc123\n"
    write(tmp_path, "materials/course.md", f"---\n{metadata}---\n# 课程\n详细正文\n")
    write(tmp_path, "learning/theory.md", f"---\n{metadata}---\n# 理论\n学习正文\n")
    library = KnowledgeLibrary(tmp_path, tmp_path / '.frontierlab')
    library.reindex()
    item = library.asset('materials/course.md')
    assert item['kind'] == 'course'
    assert item['metadata']['extra'] == {'nested': ['one', 'two']}
    assert item['metadata']['import_id'] == 'abc123'
    assert library.asset('learning/theory.md')['metadata'] == item['metadata']
    assert library.search(direction='mapping', industry='robotics', concept='束调整', learning_state='studying')['total'] == 2
    assert library.search(scope='inbox')['total'] == 0
    with pytest.raises(WorkspaceError):
        library.search(scope='anything')
    with pytest.raises(WorkspaceError):
        library.search(q='a' * 513)


def test_trigram_index_and_short_query_fallback(tmp_path):
    library = KnowledgeLibrary(tmp_path, tmp_path / '.frontierlab')
    item = library.import_text('one', '束调整 and bundle adjustment')
    assert library.search('束调整', scope='inbox')['total'] == 1
    assert library.search('BA', scope='inbox')['total'] == 1
    if library.engine == 'fts5-trigram':
        with sqlite3.connect(library.index) as db:
            db.execute('DELETE FROM asset_fts WHERE id=?', (item['id'],))
        assert library.search('adjustment', scope='inbox')['total'] == 0
        assert library.search('束调', scope='inbox')['total'] == 1
        library.reindex()
        assert library.search('adjustment', scope='inbox')['total'] == 1
    library.engine = 'substring'
    assert library.search('adjustment', scope='inbox')['total'] == 1


def test_imports_preserve_resource_source_type_separately_from_semantic_kind(tmp_path):
    library = KnowledgeLibrary(tmp_path, tmp_path / '.frontierlab')
    article = library.import_text('公众号文章', '正文', kind='note', source_url='https://example.org/a', source_type='wechat-article')
    markdown = library.import_file('notes.md', b'# Notes', kind='note', source_url='https://example.org/m', source_type='markdown')
    webpage = library.import_text('网页快照', '<h1>正文</h1>', kind='note', source_url='https://example.org/w', source_type='webpage')
    assert article['kind'] == markdown['kind'] == webpage['kind'] == 'note'
    assert article['metadata']['source_type'] == 'wechat-article'
    assert markdown['metadata']['source_type'] == 'markdown'
    assert webpage['metadata']['source_type'] == 'webpage'
    assert markdown['metadata']['source_url'] == 'https://example.org/m'


def test_configured_concept_alias_and_project_symlink_exclusion(tmp_path):
    write(tmp_path, 'knowledge/concepts.yaml', 'concepts:\n  - name: 图优化\n    aliases: [graph optimization]\n')
    library = KnowledgeLibrary(tmp_path, tmp_path / '.frontierlab')
    library.import_text('graph', 'graph optimization is useful')
    assert library.search('图优化', scope='inbox')['total'] == 1
    project = tmp_path / 'project'
    write(project, 'README.md', 'content')
    (project / 'link.md').symlink_to(project / 'README.md')
    with pytest.raises(WorkspaceError):
        library.preview_project(project, ['link.md'])
    with pytest.raises(WorkspaceError):
        library.preview_project(project, ['../knowledge/concepts.yaml'])


def test_capabilities_and_goals_keep_metadata_and_expose_canonical_fields(tmp_path):
    write(tmp_path, 'knowledge/capabilities/build.md', """---
title: 实现定位系统
type: capability
concept: [束调整]
source: project-1
contribution: 我负责实现和排障
industry: [robotics]
custom_field: 保留
---
# 实现定位系统
正文证据
""")
    write(tmp_path, 'knowledge/goals/robotics.yaml', """goals:
  - id: goal-1
    title: 机器人定位
    concepts: [图优化]
    source_ids: [course-1, project-1]
    contribution: 学习并验证
    industry: [robotics]
    custom_field: 保留
    markdown: 目标正文
""")
    library = KnowledgeLibrary(tmp_path, tmp_path / '.frontierlab')
    capability = library.capabilities()[0]
    goal = library.goals()[0]
    assert capability['id'] == 'knowledge/capabilities/build.md'
    assert capability['kind'] == 'capability'
    assert capability['title'] == '实现定位系统'
    assert capability['concepts'] == ['束调整']
    assert capability['source_ids'] == ['project-1']
    assert capability['contribution'] == '我负责实现和排障'
    assert capability['industry'] == ['robotics']
    assert capability['custom_field'] == '保留'
    assert '正文证据' in capability['markdown']
    assert goal['id'] == 'goal-1'
    assert goal['kind'] == 'goal'
    assert goal['source_ids'] == ['course-1', 'project-1']
    assert goal['concepts'] == ['图优化']
    assert goal['custom_field'] == '保留'
    library.reindex()
    assert library.search(kind='capability', q='定位')['total'] == 1
    assert library.search(kind='goal', q='机器人')['total'] == 1


@pytest.mark.skipif(not shutil.which('pdftotext'), reason='pdftotext unavailable')
def test_real_pdf_extraction_and_page_locator(tmp_path):
    library = KnowledgeLibrary(tmp_path, tmp_path / '.frontierlab')
    pdf = library.import_file('real.pdf', pdf_bytes())
    assert pdf['status'] == 'searchable'
    assert 'PDF Bundle Adjustment' in pdf['markdown']
    result = library.search('PDF Bundle', scope='inbox')['results'][0]
    assert result['locator']['page'] == 1


def test_pptx_zip_bomb_and_notes_relationship(tmp_path):
    library = KnowledgeLibrary(tmp_path, tmp_path / '.frontierlab')
    output = io.BytesIO()
    with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('ppt/slides/slide1.xml', b'0' * (1024 * 1024))
    with pytest.raises(WorkspaceError, match='超限'):
        library.import_file('bomb.pptx', output.getvalue())
    output = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(pptx_bytes())) as source, zipfile.ZipFile(output, 'w') as archive:
        for name in source.namelist():
            archive.writestr(name.replace('notesSlide1.xml', 'notesSlide7.xml'), source.read(name))
        archive.writestr('ppt/slides/_rels/slide1.xml.rels', '<Relationships><Relationship Type="x/notesSlide" Target="../notesSlides/notesSlide7.xml"/></Relationships>')
    item = library.import_file('notes.pptx', output.getvalue())
    assert any(loc['page'] == 1 and loc['part'] == 'notes' for loc in item['metadata']['locations'])


def test_ocr_when_installed_and_input_limits(tmp_path, monkeypatch):
    import workspace_library as module
    library = KnowledgeLibrary(tmp_path, tmp_path / '.frontierlab')
    original_which = module.shutil.which
    monkeypatch.setattr(module.shutil, 'which', lambda name: '/fake/tesseract' if name == 'tesseract' else original_which(name))
    monkeypatch.setattr(module.subprocess, 'run', lambda *args, **kwargs: subprocess.CompletedProcess(args, 0, b'OCR result', b''))
    image = library.import_file('image.png', b'image')
    assert image['status'] == 'searchable'
    assert image['markdown'] == 'OCR result'
    assert library.extractors()['image_ocr'] is True
    with pytest.raises(WorkspaceError):
        library.import_file('x.txt', 'A' * (((module.LIMIT + 2) // 3) * 4 + 1))
    with pytest.raises(WorkspaceError):
        library.import_text('x' * 513, 'body')
