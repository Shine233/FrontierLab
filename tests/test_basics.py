import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import lib_basics as lb
import lib_render as r

DOC = """---
type: learning-basics
topic: demo
---

# 基础：演示

## 1. 第一个概念 <a id="first"></a>

正文。

## 2. 第二个概念 <a id="second"></a>

正文。
"""


def _write_learning(tmp_path, name="basics-demo.md", text=DOC):
    d = tmp_path / "learning"
    d.mkdir(exist_ok=True)
    (d / name).write_text(text, encoding="utf-8")
    return d


def test_parse_basics_extracts_anchors_and_titles(tmp_path):
    d = _write_learning(tmp_path)
    rec = lb.parse_basics(str(d / "basics-demo.md"))
    assert rec["_doc"] == "basics-demo"
    assert rec["anchors"] == {"first": "1. 第一个概念", "second": "2. 第二个概念"}


def test_parse_basics_missing_file_returns_none(tmp_path):
    assert lb.parse_basics(str(tmp_path / "nope.md")) is None


def test_load_basics_only_picks_basics_prefix(tmp_path):
    d = _write_learning(tmp_path)
    (d / "3d-reconstruction.md").write_text(
        '# 路线\n\n## x <a id="ignored"></a>\n', encoding="utf-8"
    )
    docs = lb.load_basics(str(d))
    assert set(docs) == {"basics-demo"}


def test_split_ref():
    assert lb.split_ref("basics-demo#first") == ("basics-demo", "first")
    assert lb.split_ref("  basics-demo#first  ") == ("basics-demo", "first")
    assert lb.split_ref("no-anchor") is None
    assert lb.split_ref("a#b#c") is None


def test_validate_passes_on_good_refs(tmp_path):
    d = _write_learning(tmp_path)
    basics = lb.load_basics(str(d))
    papers = [{"_slug": "2025-x", "prerequisites": ["basics-demo#first"]}]
    assert lb.validate(papers, basics) == []


def test_validate_catches_three_failure_modes(tmp_path):
    d = _write_learning(tmp_path)
    basics = lb.load_basics(str(d))
    papers = [
        {"_slug": "bad-format", "prerequisites": ["basics-demo"]},
        {"_slug": "bad-doc", "prerequisites": ["basics-ghost#first"]},
        {"_slug": "bad-anchor", "prerequisites": ["basics-demo#ghost"]},
    ]
    problems = lb.validate(papers, basics)
    assert len(problems) == 3
    assert "格式错误" in problems[0]
    assert "不存在的基础文档" in problems[1]
    assert "没有锚点" in problems[2]


def test_validate_accepts_scalar_and_missing_field(tmp_path):
    d = _write_learning(tmp_path)
    basics = lb.load_basics(str(d))
    papers = [
        {"_slug": "scalar", "prerequisites": "basics-demo#first"},
        {"_slug": "none", "prerequisites": None},
        {"_slug": "absent"},
    ]
    assert lb.validate(papers, basics) == []


def test_reverse_index_groups_and_keeps_empty_anchors(tmp_path):
    d = _write_learning(tmp_path)
    basics = lb.load_basics(str(d))
    papers = [
        {"_slug": "2025-b", "prerequisites": ["basics-demo#first"]},
        {"_slug": "2024-a", "prerequisites": ["basics-demo#first"]},
    ]
    idx = lb.reverse_index(papers, basics)
    assert [p["_slug"] for p in idx[("basics-demo", "first")]] == ["2024-a", "2025-b"]
    assert idx[("basics-demo", "second")] == []


def test_reverse_index_drops_invalid_refs(tmp_path):
    d = _write_learning(tmp_path)
    basics = lb.load_basics(str(d))
    papers = [{"_slug": "x", "prerequisites": ["basics-demo#ghost", "garbage"]}]
    idx = lb.reverse_index(papers, basics)
    assert all(v == [] for v in idx.values())


def test_render_prerequisites_table_and_orphans(tmp_path):
    d = _write_learning(tmp_path)
    basics = lb.load_basics(str(d))
    papers = [
        {
            "_slug": "2025-x",
            "_path": "papers/demo/2025-x.md",
            "short_name": "X",
            "prerequisites": ["basics-demo#first"],
        }
    ]
    out = r.render_prerequisites(lb.reverse_index(papers, basics), basics)
    assert "## learning/basics-demo.md" in out
    assert "[X](../papers/demo/2025-x.md)" in out
    assert "(../learning/basics-demo.md#first)" in out
    # 未被引用的小节进 orphan 清单，被引用的不进
    orphans = out.split("## 尚无论文引用的小节")[1]
    assert "basics-demo.md#second" in orphans
    assert "basics-demo.md#first" not in orphans


def test_render_prerequisites_no_orphans_says_none(tmp_path):
    d = _write_learning(tmp_path, text='# D\n\n## only <a id="only"></a>\n')
    basics = lb.load_basics(str(d))
    papers = [
        {"_slug": "x", "_path": "papers/d/x.md", "prerequisites": ["basics-demo#only"]}
    ]
    out = r.render_prerequisites(lb.reverse_index(papers, basics), basics)
    assert out.rstrip().endswith("（无）")


def test_build_indices_reports_bad_ref(tmp_path, capsys):
    import build_indices as bi

    papers = tmp_path / "papers" / "demo"
    papers.mkdir(parents=True)
    (papers / "2025-x.md").write_text(
        "---\ntitle: X\nyear: 2025\ndirection: [demo]\n"
        "prerequisites: [basics-demo#ghost]\n---\n# X\n",
        encoding="utf-8",
    )
    _write_learning(tmp_path)
    (tmp_path / "indices").mkdir()
    rc = bi.main(str(tmp_path))
    assert rc == 1
    assert "没有锚点" in capsys.readouterr().out
    assert (tmp_path / "indices" / "prerequisites.md").exists()
