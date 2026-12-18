"""Taxonomy drafts and explicit, human-reviewed classification candidates."""
import fcntl
import json
import posixpath
import re
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import unquote, urlsplit

import yaml

from workspace_common import FORMAL_DIRS, WorkspaceError, connect, digest, safe_path
from workspace_publish import MAX_CONTENT_BYTES, Publisher

CATALOG_PATH = "knowledge/taxonomy.yaml"
PROPOSAL_PATH = "knowledge/taxonomy-proposal.yaml"
BUNDLED_PROPOSAL = Path(__file__).resolve().parents[1] / PROPOSAL_PATH
MAX_CATALOG_BYTES = 256 * 1024
ID_RE = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}\Z")


def _text(value, label, maximum=120):
    if (not isinstance(value, str) or not value or value != value.strip() or len(value) > maximum
            or any(ord(character) < 32 or 127 <= ord(character) <= 159 or 0xD800 <= ord(character) <= 0xDFFF for character in value)):
        raise WorkspaceError(label + "无效或过长")
    return value


def _strings(value, label, maximum, length=120):
    if not isinstance(value, list) or len(value) > maximum:
        raise WorkspaceError(label + "必须是有界列表")
    result = [_text(item, label, length) for item in value]
    if len({item.casefold() for item in result}) != len(result):
        raise WorkspaceError(label + "重复")
    return result


def _catalog(value):
    if not isinstance(value, dict) or set(value) != {"directions", "topics"}:
        raise WorkspaceError("词表必须包含 directions 和 topics")
    clean = {}
    for group, maximum in (("directions", 128), ("topics", 512)):
        entries = value[group]
        if not isinstance(entries, list) or len(entries) > maximum:
            raise WorkspaceError(group + "必须是有界列表")
        ids, names, clean[group] = set(), set(), []
        fields = {"id", "name", "aliases"} | ({"direction_ids"} if group == "topics" else set())
        for entry in entries:
            if not isinstance(entry, dict) or set(entry) != fields:
                raise WorkspaceError(group + "字段无效")
            identifier = _text(entry["id"], "分类 ID", 64)
            if not ID_RE.fullmatch(identifier) or identifier in ids:
                raise WorkspaceError("分类 ID 无效或重复")
            name = _text(entry["name"], "分类名称")
            aliases = _strings(entry["aliases"], "分类别名", 32)
            labels = [name.casefold(), *(alias.casefold() for alias in aliases)]
            if len(set(labels)) != len(labels) or names.intersection(labels):
                raise WorkspaceError("同组分类名称或别名重复")
            ids.add(identifier)
            names.update(labels)
            term = dict(id=identifier, name=name, aliases=aliases)
            if group == "topics":
                term["direction_ids"] = _strings(entry["direction_ids"], "主题关联方向", 128, 64)
            clean[group].append(term)
    directions = {term["id"] for term in clean["directions"]}
    if any(set(term["direction_ids"]) - directions for term in clean["topics"]):
        raise WorkspaceError("主题引用了未知方向")
    if len(json.dumps(clean, ensure_ascii=False).encode("utf-8")) > MAX_CATALOG_BYTES:
        raise WorkspaceError("词表超过大小限制")
    return clean


class _UniqueLoader(yaml.SafeLoader):
    """Reject duplicate keys rather than silently discarding user metadata."""

    def construct_mapping(self, node, deep=False):
        keys = [self.construct_object(key, deep=deep) for key, _ in node.value if key.tag != "tag:yaml.org,2002:merge"]
        try:
            if len(set(keys)) != len(keys):
                raise WorkspaceError("YAML 字段重复")
        except TypeError as exc:
            raise WorkspaceError("YAML 字段名无效") from exc
        return super().construct_mapping(node, deep=deep)


def _load_yaml(text):
    try:
        return yaml.load(text, Loader=_UniqueLoader)
    except (yaml.YAMLError, RecursionError, ValueError) as exc:
        raise WorkspaceError("YAML 无效: " + str(exc)[:200]) from exc


def _read(path, maximum=MAX_CONTENT_BYTES):
    try:
        if path.stat().st_size > maximum:
            raise WorkspaceError("文件超过大小限制")
        data = path.read_bytes()
        if len(data) > maximum:
            raise WorkspaceError("文件超过大小限制")
        return data.decode("utf-8")
    except (OSError, UnicodeError) as exc:
        raise WorkspaceError("无法读取 UTF-8 文件: " + str(path)) from exc


def _read_catalog(path):
    return _catalog(_load_yaml(_read(path, MAX_CATALOG_BYTES)))


def read_approved_catalog(root):
    """Read and validate knowledge/taxonomy.yaml, or return None when absent."""
    path = safe_path(root, CATALOG_PATH)
    return _read_catalog(path) if path.exists() else None


def _frontmatter(text):
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return {}, text
    end = next((index for index in range(1, len(lines)) if lines[index].strip() in ("---", "...")), None)
    if end is None:
        raise WorkspaceError("Markdown frontmatter 未闭合")
    metadata = _load_yaml("".join(lines[1:end]))
    if metadata is None:
        metadata = {}
    if not isinstance(metadata, dict):
        raise WorkspaceError("Markdown frontmatter 必须是对象")
    return metadata, "".join(lines[end + 1:])


def _values(value):
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [item for item in value if isinstance(item, str)]
    return []


def _matches(text, term):
    term = term.casefold()
    if re.fullmatch(r"[a-z0-9 _+./-]+", term):
        return re.search(r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])", text.casefold()) is not None
    return term in text.casefold()


class TaxonomyStore:
    def __init__(self, library, agents):
        self.library, self.agents = library, agents
        self.root, self.state_dir = Path(library.root), Path(library.state_dir)
        if self.root.resolve() != agents.root.resolve() or self.state_dir.resolve() != agents.state_dir.resolve():
            raise WorkspaceError("分类库与任务库必须使用相同根目录和状态目录")
        self.db_path = agents.db_path
        self.publisher = Publisher(self.root, self.state_dir)
        with self._lock(), connect(self.db_path) as db:
            db.execute("CREATE TABLE IF NOT EXISTS taxonomy_draft (id INTEGER PRIMARY KEY CHECK(id=1), revision INTEGER NOT NULL, catalog TEXT NOT NULL)")
            if db.execute("SELECT 1 FROM taxonomy_draft WHERE id=1").fetchone() is None:
                approved = read_approved_catalog(self.root)
                proposal = safe_path(self.root, PROPOSAL_PATH)
                catalog = approved if approved is not None else _read_catalog(proposal if proposal.exists() else BUNDLED_PROPOSAL)
                db.execute("INSERT INTO taxonomy_draft VALUES (1,0,?)", (json.dumps(catalog, ensure_ascii=False),))

    @contextmanager
    def _lock(self):
        with open(self.state_dir / "taxonomy.lock", "a+b") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            yield

    @staticmethod
    def _check_revision(expected, actual):
        if type(expected) is not int or expected < 0:
            raise WorkspaceError("expected_revision 必须是非负整数")
        if expected != actual:
            raise WorkspaceError("分类草案版本冲突，请刷新后重试", 409)

    def snapshot(self):
        with connect(self.db_path) as db:
            row = db.execute("SELECT revision,catalog FROM taxonomy_draft WHERE id=1").fetchone()
        return dict(revision=row["revision"], draft=_catalog(json.loads(row["catalog"])), approved=read_approved_catalog(self.root))

    def save_draft(self, catalog, expected_revision):
        catalog = _catalog(catalog)
        with self._lock(), connect(self.db_path) as db:
            db.execute("BEGIN IMMEDIATE")
            revision = db.execute("SELECT revision FROM taxonomy_draft WHERE id=1").fetchone()[0]
            self._check_revision(expected_revision, revision)
            db.execute("UPDATE taxonomy_draft SET revision=revision+1,catalog=? WHERE id=1", (json.dumps(catalog, ensure_ascii=False),))
            result = dict(revision=revision + 1, draft=catalog, approved=read_approved_catalog(self.root))
        return result

    def _assets(self):
        assets = {item["id"]: item for item in self.library.search(scope="all")["results"]}
        assets.update({item["id"]: item for item in self.library.list_imports()})
        return [assets[key] for key in sorted(assets) if not assets[key].get("research_archived")]

    def suggestions(self, asset_id=None):
        if asset_id is not None:
            _text(asset_id, "资产 ID", 1024)
        catalog = self.snapshot()["draft"]
        concepts = {item["id"]: item for item in self.library.concepts() if isinstance(item, dict) and isinstance(item.get("id"), str) and item["id"]}
        assets = self._assets()
        if asset_id is not None:
            assets = [asset for asset in assets if asset["id"] == asset_id]
            if not assets:
                raise WorkspaceError("资产不存在", 404)
        result = []
        for asset in assets:
            scope, path = asset.get("scope"), asset.get("path", "")
            if scope == "formal":
                try:
                    target = safe_path(self.root, path)
                    if not target.is_file() or target.suffix.lower() != ".md" or Path(path).parts[0] not in FORMAL_DIRS or target.name.startswith("_"):
                        continue
                except WorkspaceError:
                    continue
                metadata, body = _frontmatter(_read(target))
            elif scope == "inbox":
                metadata, body = asset.get("metadata", {}), asset.get("markdown", "")
            else:
                continue
            reasons, uncertainties = [], ["词表名称与主题归属尚未确认；术语出现和链接只提供线索，请核对资料主旨。"]
            suggestion = dict(asset_id=asset["id"], title=asset.get("title", asset["id"]), path=path, scope=scope,
                              kind=asset.get("kind"), direction_ids=[], topic_ids=[], concept_ids=[], reasons=reasons,
                              uncertainties=uncertainties, needs_import_review=scope == "inbox",
                              status="needs_import_review" if scope == "inbox" else "suggested")
            # Incidental comparisons in the body are not evidence of the document's subject.
            text = str(metadata.get("title") or asset.get("title", ""))
            for group, field, legacy in (("directions", "direction_ids", "direction"), ("topics", "topic_ids", "topic")):
                known = {term["id"] for term in catalog[group]}
                explicit = _values(metadata.get(field))
                unknown = set(explicit) - known
                if unknown:
                    uncertainties.append(field + " 含未解析 ID: " + ", ".join(sorted(unknown)))
                for term in catalog[group]:
                    names = [term["id"], term["name"], *term["aliases"]]
                    existing = _values(metadata.get(legacy)) + _values(asset.get(legacy))
                    match = next((value for value in existing if value.casefold() in {name.casefold() for name in names}), None)
                    lexical = next((name for name in names if _matches(text, name)), None)
                    if term["id"] in explicit or match or lexical:
                        suggestion[field].append(term["id"])
                        evidence = field + " 显式字段" if term["id"] in explicit else legacy + " 已有字段/目录: " + match if match else "标题术语匹配: " + lexical
                        reasons.append(term["name"] + " — " + evidence)
            references = [value for field in ("concept_ids", "concepts", "concept", "prerequisites") for value in _values(metadata.get(field))]
            resolved = set()
            for reference in references:
                identifier = reference
                if identifier not in concepts and "#" in identifier and "/" not in identifier:
                    document, anchor = identifier.split("#", 1)
                    identifier = "learning/" + document.removesuffix(".md") + ".md#" + anchor
                if identifier in concepts:
                    resolved.add(identifier)
                else:
                    uncertainties.append("未解析知识点引用: " + reference)
            linked = set()
            for link in re.findall(r"\[[^\]]*\]\(\s*(?:<([^>]+)>|([^\s)]+))", body):
                try:
                    url = urlsplit(link[0] or link[1])
                except ValueError:
                    uncertainties.append("存在无法解析的 Markdown 链接，请核对原文。")
                    continue
                if not url.scheme and not url.netloc and (url.path or url.fragment):
                    relative = posixpath.normpath(posixpath.join(posixpath.dirname(path), unquote(url.path))) if url.path else path
                    linked.add(relative + ("#" + unquote(url.fragment) if url.fragment else ""))
            for identifier in concepts:
                if identifier in resolved or identifier in linked:
                    suggestion["concept_ids"].append(identifier)
                    evidence = "已有显式知识点引用" if identifier in resolved else "已有 Markdown 链接"
                    reasons.append(identifier + " — " + evidence)
            if scope == "inbox":
                uncertainties.append("收件箱原件需要先经过导入审查；本建议不能直接写回原件。")
            if not reasons:
                reasons.append("当前显式字段、链接和术语不足以支持归类，留空待人工选择。")
            else:
                reasons.append("归类仍为草案，术语和链接关联需人工核对。")
            result.append(suggestion)
        return result

    def create_review(self, assignments, expected_revision, include_catalog=True):
        if type(include_catalog) is not bool or not isinstance(assignments, list) or len(assignments) > 100:
            raise WorkspaceError("审查参数无效或选中资料超过 100 条")
        if not assignments and not include_catalog:
            raise WorkspaceError("请明确选择词表或资料候选")
        # Use the publisher lock until the manual revision has its original read hashes.
        with self._lock(), self.agents._lock, self.publisher._lock():
            snapshot = self.snapshot()
            self._check_revision(expected_revision, snapshot["revision"])
            catalog = snapshot["draft"] if include_catalog else snapshot["approved"]
            if catalog is None:
                raise WorkspaceError("尚无正式词表，请将草案一起提交审查")
            terms = {group: {term["id"] for term in catalog[group]} for group in ("directions", "topics")}
            concepts = {item["id"] for item in self.library.concepts() if isinstance(item, dict) and isinstance(item.get("id"), str) and item["id"]}
            assets = {item["id"]: item for item in self._assets()} if assignments else {}
            inputs, items, hashes, seen, paths = [], [], {}, set(), set()
            catalog_path = safe_path(self.root, CATALOG_PATH)
            original_catalog = _read(catalog_path, MAX_CATALOG_BYTES) if catalog_path.exists() else None
            if original_catalog is not None:
                approved = _catalog(_load_yaml(original_catalog))
                if not include_catalog:
                    catalog = approved
                    terms = {group: {term["id"] for term in catalog[group]} for group in ("directions", "topics")}
            elif not include_catalog:
                raise WorkspaceError("正式词表已变化，请刷新后重试", 409)
            # An unchanged approved catalog is a dependency guard when no draft is proposed.
            items.append(dict(id="taxonomy-catalog", title="分类词表草案" if include_catalog else "正式词表依赖校验（内容保持原样）",
                              kind="taxonomy", path=CATALOG_PATH,
                              content=yaml.safe_dump(catalog, allow_unicode=True, sort_keys=False) if include_catalog else original_catalog,
                              dependencies=[], sources=[]))
            hashes[CATALOG_PATH] = digest(original_catalog) if original_catalog is not None else None
            for index, assignment in enumerate(assignments):
                if not isinstance(assignment, dict) or set(assignment) != {"asset_id", "direction_ids", "topic_ids", "concept_ids"}:
                    raise WorkspaceError("资料归类字段无效")
                identifier = _text(assignment["asset_id"], "资产 ID", 1024)
                if identifier in seen:
                    raise WorkspaceError("选中资料重复")
                seen.add(identifier)
                values = {}
                for field, known in (("direction_ids", terms["directions"]), ("topic_ids", terms["topics"]), ("concept_ids", concepts)):
                    values[field] = _strings(assignment[field], field, 128 if field != "topic_ids" else 512, 1024 if field == "concept_ids" else 64)
                    if set(values[field]) - known:
                        raise WorkspaceError(field + " 引用了未知 ID")
                asset = assets.get(identifier)
                if asset is None:
                    raise WorkspaceError("资产不存在", 404)
                path = asset.get("path", "")
                if asset.get("scope") != "formal":
                    raise WorkspaceError("needs_import_review: 收件箱资料必须先经过导入审查")
                target = safe_path(self.root, path)
                if (not path or Path(path).parts[0] not in FORMAL_DIRS or target.suffix.lower() != ".md"
                        or target.name.startswith("_") or not target.is_file()):
                    raise WorkspaceError("仅支持已有正式 Markdown 资料")
                if path in paths:
                    raise WorkspaceError("选中资料指向重复文件")
                paths.add(path)
                original = _read(target)
                metadata, body = _frontmatter(original)
                metadata.update(values)
                newline = "\r\n" if "\r\n" in original else "\n"
                header = yaml.safe_dump(metadata, allow_unicode=True, sort_keys=False).replace("\n", newline)
                content = "---" + newline + header + "---" + newline + body
                if len(content.encode("utf-8")) > MAX_CONTENT_BYTES:
                    raise WorkspaceError("分类候选超过文件大小限制")
                hashes[path] = digest(original)
                inputs.append({**asset, "markdown": original})
                items.append(dict(id="taxonomy-asset-" + str(index + 1), title=asset.get("title") or identifier, kind="classification",
                                  path=path, content=content, dependencies=["taxonomy-catalog"], sources=[identifier]))
            summary = "仅保存人工选中的候选；词表名称与归属尚待确认。"
            candidate = self.agents._candidate(dict(summary=summary, items=items, actions=[], uncertainties=[]), hashes, inputs)
            # A crash before finalization leaves an empty review, never stale writable items.
            task = self.agents.create_manual_revision("分类整理人工审查", inputs, [], summary)
            revision = {**task["revisions"][-1], **candidate}
            task["base_hashes"].update(hashes)
            with connect(self.db_path) as db:
                db.execute("UPDATE revisions SET data=? WHERE task_id=? AND number=?", (json.dumps(revision, ensure_ascii=False), task["id"], revision["number"]))
                db.execute("UPDATE tasks SET base_hashes=? WHERE id=?", (json.dumps(task["base_hashes"], ensure_ascii=False), task["id"]))
            return self.agents.task(task["id"])
