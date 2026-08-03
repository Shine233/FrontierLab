import io
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import frontier_scan as fs


def _hist(tmp_path, records):
    d = tmp_path / "indices" / "frontier-scans"
    d.mkdir(parents=True, exist_ok=True)
    (d / "history.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8"
    )
    (tmp_path / "papers").mkdir(exist_ok=True)
    return str(tmp_path)


def test_norm_id_strips_version_and_prefix():
    assert fs._norm_id("arXiv:2607.27194v2") == "2607.27194"
    assert fs._norm_id("https://arxiv.org/abs/2503.11651") == "2503.11651"
    # 不能把 id 里本来的字符当版本号切掉
    assert fs._norm_id("2607.09024") == "2607.09024"


def test_entry_parts_handles_both_formats():
    assert fs._entry_parts("2607.09024") == ("2607.09024", None)
    assert fs._entry_parts({"id": "2607.09024", "direction": "world-models"}) == (
        "2607.09024",
        "world-models",
    )
    # 空 direction 归一成 None，别让 "" 变成一个真方向
    assert fs._entry_parts({"id": "x", "direction": ""})[1] is None


def test_read_candidates_optional_third_column():
    rows = fs._read_candidates(io.StringIO("2607.1\tA\n2607.2\tB\tworld-models\n2607.3\n"))
    assert rows == [
        ("2607.1", "A", None),
        ("2607.2", "B", "world-models"),
        ("2607.3", "", None),
    ]


def test_default_diff_sees_all_history(tmp_path):
    root = _hist(tmp_path, [{"ids": ["2607.09024", {"id": "2607.27194", "direction": "3d-recon"}]}])
    seen = fs.seen_ids(root)
    assert "2607.09024" in seen and "2607.27194" in seen


def test_direction_diff_ignores_other_directions(tmp_path):
    root = _hist(
        tmp_path,
        [{"ids": [
            {"id": "2607.27194", "direction": "3d-recon"},
            {"id": "2607.26037", "direction": "world-models"},
        ]}],
    )
    seen = fs.seen_ids(root, direction="world-models")
    assert "2607.26037" in seen, "同方向登记过的应算已见"
    assert "2607.27194" not in seen, "别的方向登记过的不该压制新方向"


def test_legacy_bare_ids_resurface_for_new_direction(tmp_path):
    """核心回归：旧的裸 id 无方向信息，新开方向时必须重新冒出待判。

    这正是 2026-07-31 修的缺陷——纯 id 集合差分会让 457 篇已登记论文
    对任何未来新方向都永久隐形。
    """
    root = _hist(tmp_path, [{"ids": ["2607.09024"]}])
    assert "2607.09024" in fs.seen_ids(root), "日常续扫仍应视为已见"
    assert "2607.09024" not in fs.seen_ids(root, direction="video-generation"), (
        "新方向差分时旧裸 id 应重新冒出"
    )


def test_library_papers_always_seen_even_for_new_direction(tmp_path):
    """已建档论文是例外：任何方向都不该再冒出来。"""
    root = _hist(tmp_path, [])
    p = tmp_path / "papers" / "3d-reconstruction"
    p.mkdir(parents=True)
    (p / "2026-x.md").write_text(
        '---\ntype: paper-analysis\ntitle: "X"\narxiv: "2512.08924"\n---\n\n# X\n',
        encoding="utf-8",
    )
    for d in (None, "video-generation"):
        assert "2512.08924" in fs.seen_ids(root, direction=d)


def test_record_writes_direction_and_survives_roundtrip(tmp_path, monkeypatch, capsys):
    root = _hist(tmp_path, [])
    monkeypatch.chdir(root)
    monkeypatch.setattr("sys.stdin", io.StringIO("2607.5\tPaper A\tworld-models\n2607.6\tPaper B\n"))
    fs.cmd_record(".", ["--window", "w1", "--note", "n1", "--direction", "fallback-dir"])
    rec = json.loads((tmp_path / "indices" / "frontier-scans" / "history.jsonl").read_text().strip())
    assert rec["n"] == 2
    assert rec["ids"][0] == {"id": "2607.5", "title": "Paper A", "direction": "world-models"}
    # 第 3 列缺失时用 --direction 兜底
    assert rec["ids"][1]["direction"] == "fallback-dir"
    # 回读：兜底方向也参与方向差分
    assert "2607.6" in fs.seen_ids(".", direction="fallback-dir")


def test_record_without_direction_stays_backward_compatible(tmp_path, monkeypatch):
    root = _hist(tmp_path, [])
    monkeypatch.chdir(root)
    monkeypatch.setattr("sys.stdin", io.StringIO("2607.7\tPaper C\n"))
    fs.cmd_record(".", ["--window", "w"])
    rec = json.loads((tmp_path / "indices" / "frontier-scans" / "history.jsonl").read_text().strip())
    assert "direction" not in rec["ids"][0]
    assert "2607.7" in fs.seen_ids(".")
