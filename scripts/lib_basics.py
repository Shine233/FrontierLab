"""learning/basics-*.md 的锚点扫描与 prerequisites 引用校验。

论文 frontmatter 用 `prerequisites: [basics-3d-geometry#point-map]` 引用基础文档小节。
本模块负责：扫出所有真实存在的锚点，校验引用，聚合反向索引。
ponytail: 正则扫 <a id="..."></a>，不引 markdown 解析器。
"""
import os
import re
import glob

REF_RE = re.compile(r"^(?P<doc>[A-Za-z0-9._-]+)#(?P<anchor>[A-Za-z0-9._-]+)$")
ANCHOR_RE = re.compile(r'<a\s+id="(?P<id>[A-Za-z0-9._-]+)"\s*>\s*</a>')
# 锚点所在行若是标题，取标题文字作为小节名（去掉锚点标签与 # 前缀）
HEADING_RE = re.compile(r"^(?P<hashes>#{1,6})\s+(?P<text>.*)$")


def parse_basics(path):
    """读一篇 basics 文档，返回 {"_doc": slug, "anchors": {id: 小节标题}}。

    非 basics 文件或读失败返回 None，不抛异常。
    """
    try:
        with open(path, "r", encoding="utf-8") as f:
            lines = f.read().splitlines()
    except OSError:
        return None
    anchors = {}
    for line in lines:
        m = ANCHOR_RE.search(line)
        if not m:
            continue
        anchor = m.group("id")
        text = ANCHOR_RE.sub("", line).strip()
        h = HEADING_RE.match(text)
        anchors[anchor] = h.group("text").strip() if h else text
    return {
        "_doc": os.path.splitext(os.path.basename(path))[0],
        "_path": path.replace(os.sep, "/"),
        "anchors": anchors,
    }


def load_basics(learning_dir):
    """扫描 learning_dir 下 basics-*.md，返回 {doc_slug: record}。"""
    out = {}
    for path in sorted(glob.glob(os.path.join(learning_dir, "basics-*.md"))):
        rec = parse_basics(path)
        if rec is not None:
            out[rec["_doc"]] = rec
    return out


def split_ref(ref):
    """'basics-llm#scaling-law' -> ('basics-llm', 'scaling-law')；格式错误返回 None。"""
    m = REF_RE.match(str(ref).strip())
    return (m.group("doc"), m.group("anchor")) if m else None


def validate(papers, basics):
    """校验所有论文的 prerequisites 引用。返回问题字符串列表（空 = 全通过）。"""
    problems = []
    for rec in papers:
        refs = rec.get("prerequisites") or []
        if not isinstance(refs, list):
            refs = [refs]
        for ref in refs:
            parts = split_ref(ref)
            if parts is None:
                problems.append(
                    "{}: prerequisites 格式错误 '{}'（应为 doc#anchor）".format(
                        rec.get("_slug", "?"), ref
                    )
                )
                continue
            doc, anchor = parts
            if doc not in basics:
                problems.append(
                    "{}: 引用了不存在的基础文档 learning/{}.md".format(
                        rec.get("_slug", "?"), doc
                    )
                )
            elif anchor not in basics[doc]["anchors"]:
                problems.append(
                    "{}: learning/{}.md 里没有锚点 #{}".format(
                        rec.get("_slug", "?"), doc, anchor
                    )
                )
    return problems


def reverse_index(papers, basics):
    """聚合 {(doc, anchor): [论文记录]}，只收录锚点真实存在的引用。"""
    index = {}
    for doc, rec in basics.items():
        for anchor in rec["anchors"]:
            index[(doc, anchor)] = []
    for rec in papers:
        refs = rec.get("prerequisites") or []
        if not isinstance(refs, list):
            refs = [refs]
        for ref in refs:
            parts = split_ref(ref)
            if parts is not None and parts in index:
                index[parts].append(rec)
    for key in index:
        index[key].sort(key=lambda r: r.get("_slug", ""))
    return index
