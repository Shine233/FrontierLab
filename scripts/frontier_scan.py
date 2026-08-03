#!/usr/bin/env python3
"""前沿跟踪的 search-history 管理与差分。

不自己抓网络——由 skill 里的 agent 用 WebSearch/arXiv 产出候选清单，本脚本负责：
  1) 记住「已见过/已入库」的论文，避免重复分析；
  2) 差分：给一批候选，只回没见过的（首扫可能几百篇，再扫可能几篇甚至 0）；
  3) 记录每次扫描的时间窗，支撑「上次扫到哪、这次从哪续」。

状态文件：indices/frontier-scans/history.jsonl（每行一次扫描记录，可 git 追踪）。
每次扫描的叙述性摘要写同目录的 <window>.md；KB-MEMORY 只留续扫起点与教训。
已入库论文的 arxiv id 由 frontmatter 自动纳入「已见」，无需手动登记。

用法：
  # 差分：从 stdin 读候选（每行 "arxiv_id\\t标题" 或 "arxiv_id\\t标题\\t方向"），打印其中的新条目
  python3 scripts/frontier_scan.py diff < candidates.tsv
  # 新开一个方向时：只对该方向扫过的 id + 已入库论文差分，其他方向登记过的照样冒出来
  python3 scripts/frontier_scan.py diff --direction video-generation < candidates.tsv
  # 记录一次扫描（扫完后调用，登记这次覆盖的窗口与看过的 id）
  python3 scripts/frontier_scan.py record --window 2026-06-23..2026-07-23 --note "3d-recon 月扫" < candidates.tsv
  # 看历史 / 看某方向扫过什么
  python3 scripts/frontier_scan.py log
  python3 scripts/frontier_scan.py directions

方向元数据（2026-07-31 起）：候选 TSV 第 3 列可写方向，record 存成 {id,title,direction}。

差分两种语义：
  无 --direction（默认）：已见 = 历史全部 id ∪ 已入库 arxiv。日常续扫用这个。
  带 --direction D：已见 = 「登记时方向==D」的 id ∪ 已入库 arxiv。
    历史里的裸 id（2026-07-31 前记录，无方向信息）对 --direction 差分**算未见**，会重新冒出来——
    这是有意的：当初那次扫描是按别的方向做价值判断的，对新方向而言等于没判断过。
    新开方向时用它「从头检索」，代价是要重判一批老候选。
"""
import os
import sys
import json
import glob

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib_frontmatter as fm

HIST = os.path.join("indices", "frontier-scans", "history.jsonl")


def _norm_id(s):
    """归一 arXiv id：去 arxiv: 前缀、去版本号、去空白、小写。"""
    s = str(s or "").strip().lower()
    for p in ("arxiv:", "arxiv ", "abs/", "pdf/"):
        s = s.replace(p, "")
    s = s.strip().rstrip("/")
    if "arxiv.org" in s:
        s = s.split("/")[-1]
    if "v" in s and s.rsplit("v", 1)[-1].isdigit():
        s = s.rsplit("v", 1)[0]
    return s


def _iter_history(repo_root="."):
    """逐条产出历史记录 dict。"""
    hist = os.path.join(repo_root, HIST)
    if not os.path.exists(hist):
        return
    with open(hist, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                continue


def _entry_parts(e):
    """历史 ids 里的一项 → (id, direction)。

    裸字符串是 2026-07-31 前的旧格式，方向未知 → direction=None。
    """
    if isinstance(e, dict):
        return _norm_id(e.get("id")), (e.get("direction") or None)
    return _norm_id(e), None


def library_ids(repo_root="."):
    """已入库论文 frontmatter 的 arxiv id。已建档 = 任何方向下都不该重复冒出。"""
    ids = set()
    for p in fm.load_papers(os.path.join(repo_root, "papers")):
        ax = p.get("arxiv")
        if ax:
            ids.add(_norm_id(ax))
    return ids


def seen_ids(repo_root=".", direction=None):
    """已见 id 集合。

    direction=None：历史全部 id ∪ 已入库（日常续扫语义）。
    direction=D：仅「登记方向==D」的 id ∪ 已入库。旧的裸 id 方向未知，**不计入**——
      当初按别的方向做的价值判断，对新方向等于没判断过，应该重新冒出来重判。
    """
    ids = library_ids(repo_root)
    for rec in _iter_history(repo_root):
        for e in rec.get("ids", []):
            cid, d = _entry_parts(e)
            if not cid:
                continue
            if direction is None or d == direction:
                ids.add(cid)
    return ids


def _read_candidates(stream):
    """stdin 每行 'id<TAB>title' 或 'id<TAB>title<TAB>direction'（后两列可省）。

    返回 [(id, title, direction|None), ...]。
    """
    out = []
    for line in stream:
        line = line.rstrip("\n")
        if not line.strip():
            continue
        parts = line.split("\t")
        cid = _norm_id(parts[0])
        title = parts[1].strip() if len(parts) > 1 else ""
        direction = parts[2].strip() if len(parts) > 2 and parts[2].strip() else None
        if cid:
            out.append((cid, title, direction))
    return out


def _opt(args, name):
    return args[args.index(name) + 1] if name in args else None


def cmd_diff(repo_root, args):
    direction = _opt(args, "--direction")
    seen = seen_ids(repo_root, direction=direction)
    cands = _read_candidates(sys.stdin)
    fresh = [c for c in cands if c[0] not in seen]
    scope = "方向 {} 已扫过的 + 已入库".format(direction) if direction else "全部历史 + 已入库"
    sys.stderr.write("候选 {} 篇，已见 {} 篇（基线：{}），新 {} 篇\n".format(
        len(cands), len(cands) - len(fresh), scope, len(fresh)))
    for cid, title, d in fresh:
        print("\t".join([cid, title] + ([d] if d else [])))


def cmd_record(repo_root, args):
    window = _opt(args, "--window")
    note = _opt(args, "--note") or ""
    default_dir = _opt(args, "--direction")  # 整批兜底方向（TSV 第 3 列优先）
    cands = _read_candidates(sys.stdin)
    entries = []
    for cid, title, d in cands:
        e = {"id": cid}
        if title:
            e["title"] = title
        d = d or default_dir
        if d:
            e["direction"] = d
        entries.append(e)
    rec = {
        "window": window or "",
        "note": note,
        "n": len(entries),
        "ids": entries,
    }
    hist = os.path.join(repo_root, HIST)
    os.makedirs(os.path.dirname(hist), exist_ok=True)
    with open(hist, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    nd = sum(1 for e in entries if "direction" in e)
    sys.stderr.write("已记录扫描：window={} 覆盖 {} 篇（{} 篇带方向）\n".format(window, len(entries), nd))
    if nd < len(entries):
        sys.stderr.write("提示：{} 篇无方向标注，将来新开方向时会重新冒出待判\n".format(len(entries) - nd))


def cmd_log(repo_root, args):
    hist = os.path.join(repo_root, HIST)
    if not os.path.exists(hist):
        print("（无扫描历史）")
        return
    with open(hist, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            dirs = {}
            for e in r.get("ids", []):
                _, d = _entry_parts(e)
                dirs[d or "?"] = dirs.get(d or "?", 0) + 1
            tag = ""
            if set(dirs) - {"?"}:
                tag = "  [" + " ".join(
                    "{}:{}".format(k, v) for k, v in sorted(dirs.items(), key=lambda kv: -kv[1])
                ) + "]"
            print("window={:24} n={:<4} {}{}".format(
                r.get("window", "?"), r.get("n", 0), r.get("note", ""), tag))


def cmd_directions(repo_root, args):
    """按方向汇总历史扫描覆盖，回答「这个方向扫过哪些论文」。"""
    per = {}
    for rec in _iter_history(repo_root):
        for e in rec.get("ids", []):
            cid, d = _entry_parts(e)
            if cid:
                per.setdefault(d or "（未标方向）", set()).add(cid)
    if not per:
        print("（无扫描历史）")
        return
    lib = library_ids(repo_root)
    print("{:<28} {:>6} {:>8}".format("方向", "已扫", "其中已建档"))
    for d, ids in sorted(per.items(), key=lambda kv: -len(kv[1])):
        print("{:<28} {:>6} {:>8}".format(d, len(ids), len(ids & lib)))
    unknown = len(per.get("（未标方向）", set()))
    if unknown:
        print("\n注：{} 篇无方向标注（2026-07-31 前记录）。".format(unknown))
        print("    `diff --direction <新方向>` 时它们会重新冒出待判——这是有意的。")


def main(argv):
    cmds = {"diff": cmd_diff, "record": cmd_record, "log": cmd_log, "directions": cmd_directions}
    if len(argv) < 2 or argv[1] not in cmds:
        print(__doc__)
        return
    cmds[argv[1]](".", argv[2:])


if __name__ == "__main__":
    main(sys.argv)
