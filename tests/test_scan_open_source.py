import datetime
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import scan_open_source as sos

TODAY = datetime.date(2026, 7, 29)


def _p(slug, **kw):
    rec = {"_slug": slug, "github": "https://example.com/r", "open_source": True}
    rec.update(kw)
    return rec


def test_classify_three_buckets():
    assert sos.classify(_p("a", open_source=False)) == "未开源"
    assert sos.classify(_p("b", github="", code="")) == "未开源"
    assert sos.classify(_p("c", training_open_source="\\")) == "仅推理开源"
    assert sos.classify(_p("d", training_open_source=True)) == "训练(部分)开源"
    assert sos.classify(_p("e", training_open_source="partial（脚本在但未发布）")) == "训练(部分)开源"


def test_age_days_accepts_str_and_date():
    assert sos._age_days("2026-07-22", TODAY) == 7
    assert sos._age_days(datetime.date(2026, 7, 22), TODAY) == 7
    assert sos._age_days("", TODAY) is None
    assert sos._age_days(None, TODAY) is None
    assert sos._age_days("not-a-date", TODAY) is None


def test_stale_list_excludes_just_checked():
    """回归：age 为 0 时不能被 `or fallback` 误当成「从未核实」。"""
    fresh = _p("fresh", training_open_source="\\", oss_last_checked=TODAY)
    old = _p("old", training_open_source="\\", oss_last_checked="2026-01-01")
    never = _p("never", training_open_source="\\")
    got = sos.stale_list([fresh, old, never], max_age_days=90, today=TODAY)
    assert [r["_slug"] for r in got] == ["never", "old"]


def test_stale_list_max_age_none_returns_all_flagged():
    fresh = _p("fresh", training_open_source="\\", oss_last_checked=TODAY)
    trained = _p("trained", training_open_source=True, oss_last_checked=TODAY)
    got = sos.stale_list([fresh, trained], max_age_days=None, today=TODAY)
    assert [r["_slug"] for r in got] == ["fresh"]


def test_build_report_lists_all_buckets():
    out = sos.build_report([_p("a", open_source=False), _p("b", training_open_source=True)])
    for bucket in sos.ORDER:
        assert "## {}".format(bucket) in out
    assert "（无）" in out  # 仅推理开源这档为空
