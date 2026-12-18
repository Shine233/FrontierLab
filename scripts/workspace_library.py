"""Local, rebuildable knowledge index and managed source imports."""
import base64
import json
import re
import shutil
import sqlite3
import subprocess
import tempfile
import uuid
import zipfile
import posixpath
from pathlib import Path
from xml.etree import ElementTree

import yaml

from export_knowledge_preview import build_data, json_safe, read_markdown
from frontier_scan import _entry_parts, _norm_id
from lib_basics import ANCHOR_RE
from workspace_common import WorkspaceError, atomic_write, connect, digest, now, safe_path
from workspace_research import decorate_clues
from workspace_taxonomy import read_approved_catalog


LIMIT = 20 * 1024 * 1024
TOTAL_LIMIT = 100 * 1024 * 1024
SOURCE_TYPES = {
    "wechat-article", "pptx", "markdown", "webpage", "pdf", "image",
    "text", "project",
}
ALIASES = (("束调整", "bundle adjustment", "ba"),)
PROJECT_EXTENSIONS = {".md", ".txt", ".rst", ".py", ".cpp", ".cc", ".c", ".h", ".hpp", ".js", ".ts", ".yaml", ".yml", ".json"}
BLOCKED_PARTS = {".git", ".ssh", ".aws", ".config", "node_modules", "datasets", "dataset", "data", "weights", "checkpoints", "secrets", "credentials"}


def _input(value, name, maximum=512, required=False):
    if not isinstance(value, str) or len(value) > maximum or '\x00' in value or (required and not value.strip()):
        raise WorkspaceError(name + "无效或过长")
    return value


def _anchor(title):
    title = re.sub(r"<[^>]*>|[`*_~]", "", title.strip()).lower()
    return re.sub(r"\s+", "-", re.sub(r"[^\w\-\s\u4e00-\u9fff]", "", title))


def _matches(text, term):
    text, term = text.casefold(), term.casefold()
    if re.fullmatch(r"[a-z0-9]+", term):
        return bool(re.search(r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])", text))
    return term in text


class KnowledgeLibrary:
    def __init__(self, root, state_dir):
        self.root = Path(root).resolve()
        self.state_dir = Path(state_dir).resolve()
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.imports_dir = self.state_dir / "imports"
        self.imports_dir.mkdir(parents=True, exist_ok=True)
        self.index = self.state_dir / "index.sqlite3"
        with connect(self.index) as db:
            db.execute("CREATE TABLE IF NOT EXISTS assets (id TEXT PRIMARY KEY, data TEXT NOT NULL)")
            try:
                db.execute("CREATE VIRTUAL TABLE IF NOT EXISTS asset_fts USING fts5(id UNINDEXED, content, tokenize='trigram')")
                self.engine = "fts5-trigram"
            except sqlite3.OperationalError:
                self.engine = "substring"

    def _snapshot(self):
        try:
            return build_data(self.root)
        except subprocess.CalledProcessError:
            with tempfile.TemporaryDirectory() as directory:
                temporary = Path(directory)
                subprocess.run(["git", "init", "-q", str(temporary)], check=True, capture_output=True)
                subprocess.run(["git", "-C", str(temporary), "-c", "user.name=FrontierLab", "-c", "user.email=local@invalid", "commit", "--allow-empty", "-qm", "Index"], check=True, capture_output=True)
                for name in ("papers", "learning", "comparisons", "reports", "reproductions", "assets", "KB-MEMORY.md"):
                    source = self.root / name
                    if source.exists():
                        (temporary / name).symlink_to(source, target_is_directory=source.is_dir())
                data = build_data(temporary)
                data.update(source_commit=None, source_dirty=False, commits=[])
                return data

    def snapshot(self):
        return self._snapshot()

    def research_backlog(self, snapshot=None):
        papers = (snapshot if snapshot is not None else self.snapshot())["papers"]
        registered = {}
        history_notes = []
        try:
            path = safe_path(self.root, "indices/frontier-scans/history.jsonl")
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines() if path.is_file() else [], 1):
                if not line.strip():
                    continue
                record = json.loads(line)
                if not isinstance(record, dict) or not isinstance(record.get("ids"), list):
                    raise ValueError("扫描历史结构无效")
                for entry in record["ids"]:
                    identifier, direction = _entry_parts(entry)
                    if identifier:
                        previous = registered.get(identifier, {})
                        registered[identifier] = {"id": identifier, "title": (entry.get("title") if isinstance(entry, dict) else "") or previous.get("title") or identifier,
                                                  "direction": direction or previous.get("direction", ""), "window": record.get("window", ""),
                                                  "source": {"path": "indices/frontier-scans/history.jsonl", "line": number}}
        except (OSError, UnicodeError, ValueError, WorkspaceError):
            registered = {}
            history_notes = ["扫描历史未能完整读取，请检查 indices/frontier-scans/history.jsonl。"]
        # Historical report titles are labels, not freshly verified paper metadata.
        for report in sorted((self.root / "indices/frontier-scans").glob("*.md")):
            if report.name == "README.md" or report.is_symlink():
                continue
            try:
                relative = report.relative_to(self.root).as_posix()
                safe_path(self.root, relative)
                columns = []
                for number, line in enumerate(report.read_text(encoding="utf-8").splitlines(), 1):
                    cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
                    if cells[0] == "arXiv":
                        columns = cells
                    identifier = title = ""
                    if re.fullmatch(r"\d{4}\.\d{4,5}(?:v\d+)?", cells[0]) and len(cells) > 1:
                        identifier = _norm_id(cells[0])
                        title = cells[columns.index("标题") if "标题" in columns else columns.index("论文") if "论文" in columns else 1]
                    match = re.match(r"^- `?(\d{4}\.\d{4,5}(?:v\d+)?)`?\s+[—–]\s+(.+)", line)
                    if match:
                        identifier, title = _norm_id(match[1]), match[2].split(" — ")[0]
                    if identifier in registered and title and registered[identifier]["title"] == identifier:
                        registered[identifier].update(title=title.replace("**", ""),
                                                      source={"path": relative, "line": number})
            except (OSError, UnicodeError, IndexError, WorkspaceError):
                history_notes.append("扫描摘要未能读取：" + report.name)
        known = {_norm_id(paper.get("arxiv")) for paper in papers if paper.get("arxiv")}
        history_items = [item for identifier, item in sorted(registered.items()) if identifier not in known]
        result = {"items": [], "counts": {"pending": 0, "analysis": 0, "evaluation": 0, "gap": 0}, "updated_at": "", "notes": history_notes,
                  "history": {"registered": len(registered), "analyzed": len(known & registered.keys()), "unfiled": len(history_items), "items": history_items}}
        try:
            path = safe_path(self.root, "reports/research-backlog.yaml")
            if not path.is_file():
                return result
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or not isinstance(data.get("items"), list) or not isinstance(data.get("notes", []), list) or any(not isinstance(note, str) for note in data.get("notes", [])):
                raise ValueError("清单结构无效")
            analyzed = {paper["id"] for paper in papers if paper.get("status") in ("analyzed", "compared", "reproducing", "reproduced")}
            def key(value):
                return re.sub(r"[^a-z0-9]", "", str(value).casefold())
            by_name = {}
            for paper in papers:
                if paper["id"] in analyzed:
                    for name in (paper["id"], re.sub(r"^\d{4}-", "", paper["id"]), paper.get("short_name", "")):
                        if name:
                            by_name.setdefault(key(name), []).append(paper["id"])
            identifiers = set()
            for raw in data["items"]:
                if not isinstance(raw, dict) or any(not isinstance(raw.get(key), str) or not raw[key].strip() for key in ("id", "title", "kind", "description", "template", "priority")):
                    raise ValueError("待办字段无效")
                if raw["id"] in identifiers or raw["kind"] not in ("analysis", "evaluation", "gap"):
                    raise ValueError("待办分类或 ID 无效")
                identifiers.add(raw["id"])
                paper_ids = raw.get("paper_ids", [])
                paper_keys = raw.get("paper_keys", [])
                source = raw.get("source")
                if not isinstance(paper_ids, list) or any(not isinstance(value, str) for value in paper_ids) or not isinstance(paper_keys, list) or any(not isinstance(value, str) or not key(value) for value in paper_keys) or not isinstance(source, dict) or not isinstance(source.get("path"), str) or type(source.get("line")) is not int or source["line"] < 1:
                    raise ValueError("论文 ID 或来源无效")
                safe_path(self.root, source.get("path"))
                matched = list(dict.fromkeys(paper_ids + [identifier for name in paper_keys for identifier in by_name.get(key(name), [])]))
                remaining = [name for name in paper_keys if key(name) not in by_name]
                complete = ((bool(paper_ids) and all(value in analyzed for value in paper_ids)) or (bool(paper_keys) and all(key(name) in by_name for name in paper_keys)))
                status = "analyzed" if raw["kind"] != "evaluation" and complete else "pending"
                result["items"].append({**raw, "paper_ids": matched, "remaining_paper_keys": remaining, "status": status})
                if status == "pending":
                    result["counts"]["pending"] += 1
                    result["counts"][raw["kind"]] += 1
            result.update(updated_at=str(data.get("updated_at", "")), notes=history_notes + data.get("notes", []))
        except (OSError, UnicodeError, ValueError, yaml.YAMLError, WorkspaceError) as error:
            result.update(items=[], counts=dict.fromkeys(result["counts"], 0), notes=["研究待办未能加载，请检查 reports/research-backlog.yaml：" + str(error)])
        return result

    def _formal(self, snapshot):
        result = []
        for collection in ("papers", "documents", "experiments"):
            for record in snapshot[collection]:
                item = dict(record)
                path = item["path"]
                metadata, body = read_markdown(self.root / path)
                item.update(title=item.get("title") or metadata.get("title") or Path(path).stem,
                            kind=item.get("kind") or ("paper" if collection == "papers" else "experiment"),
                            scope="formal", markdown=body, metadata=json_safe(metadata))
                result.append(item)
        for folder in ("materials", "knowledge"):
            for path in sorted((self.root / folder).rglob("*.md")):
                if path.name.startswith("_") or path.is_symlink():
                    continue
                relative = path.relative_to(self.root).as_posix()
                metadata, body = read_markdown(path)
                heading = re.search(r"^#\s+(.+)$", body, re.MULTILINE)
                result.append(dict(id=metadata.get("id") or relative, path=relative,
                                   title=metadata.get("title") or (heading.group(1) if heading else path.stem),
                                   kind=metadata.get("kind") or metadata.get("type") or ("knowledge" if folder == "knowledge" else "note"),
                                   scope="formal", markdown=body, metadata=json_safe(metadata)))
        for folder in ('capabilities', 'goals'):
            for record in self._records(folder):
                if Path(record['path']).suffix.lower() in ('.yaml', '.yml'):
                    result.append({**record, 'scope': 'formal', 'metadata': dict(record)})
        return result

    def reindex(self):
        assets = self._formal(self._snapshot()) + self.list_imports()
        catalog = read_approved_catalog(self.root) or {}
        terms = {group: {term["id"]: term for term in catalog.get(group, [])}
                 for group in ("directions", "topics")}
        for item in assets:
            metadata = item.get("metadata", {})
            item["classification"] = {}
            for group, field in (("directions", "direction_ids"), ("topics", "topic_ids")):
                ids = metadata.get(field, [])
                if not isinstance(ids, list):
                    ids = []
                approved = [terms[group][key] for key in ids if isinstance(key, str) and key in terms[group]]
                item["classification"][group] = [term["name"] for term in approved]
                item["classification"][group + "_search"] = [value for term in approved for value in
                    [term["id"], term["name"], *term.get("aliases", [])]]
            item["classification"]["state"] = "classified" if any(item["classification"][group] for group in ("directions", "topics")) else "unclassified"
        seen = {}
        for item in assets:
            identifier = item.get('id')
            if not isinstance(identifier, str) or not identifier.strip():
                raise WorkspaceError(f"资产 ID 无效: {item.get('path', '')}")
            if identifier in seen:
                raise WorkspaceError(f"资产 ID 重复: {identifier} ({seen[identifier]}, {item.get('path', '')})")
            seen[identifier] = item.get('path', '')
        with connect(self.index) as db:
            db.execute("DELETE FROM assets")
            if self.engine == "fts5-trigram":
                db.execute("DELETE FROM asset_fts")
            for item in assets:
                data = json.dumps(item, ensure_ascii=False)
                db.execute("INSERT INTO assets VALUES (?, ?)", (item["id"], data))
                if self.engine == "fts5-trigram":
                    db.execute("INSERT INTO asset_fts VALUES (?, ?)", (item["id"], data))
        return {"total": len(assets), "engine": self.engine}

    def asset(self, id):
        with connect(self.index) as db:
            row = db.execute("SELECT data FROM assets WHERE id=?", (id,)).fetchone()
        if not row:
            raise WorkspaceError("资产不存在", 404)
        item = json.loads(row[0])
        return decorate_clues(self.state_dir, [item], self.root)[0] if item.get("kind") == "research_clue" else item

    def search(self, q='', scope='formal', kind='', direction='', industry='', concept='', learning_state='', topic=''):
        for name, value in (("q", q), ("scope", scope), ("kind", kind), ("direction", direction), ("topic", topic), ("industry", industry), ("concept", concept), ("learning_state", learning_state)):
            _input(value, name)
        if scope not in ('', 'all', 'formal', 'inbox'):
            raise WorkspaceError("搜索范围无效")
        terms = [q.strip()] if q.strip() else []
        alias_groups = list(ALIASES)
        for entry in self.concepts():
            if isinstance(entry, dict) and isinstance(entry.get('aliases'), list):
                names = [entry.get('title') or entry.get('name'), *entry['aliases']]
                names = [name for name in names if isinstance(name, str) and name]
                if names:
                    alias_groups.append(names)
        for aliases in alias_groups:
            if terms and any(_matches(terms[0], alias) for alias in aliases):
                terms = list(aliases)
                break
        with connect(self.index) as db:
            if terms and self.engine == 'fts5-trigram':
                clauses, params = [], []
                for term in terms:
                    if len(term) >= 3:
                        clauses.append('id IN (SELECT id FROM asset_fts WHERE asset_fts MATCH ?)')
                        params.append('"' + term.replace('"', '""') + '"')
                    else:
                        clauses.append('instr(lower(data), lower(?)) > 0')
                        params.append(term)
                rows = db.execute('SELECT data FROM assets WHERE ' + ' OR '.join(clauses) + ' ORDER BY id', params).fetchall()
            else:
                rows = db.execute("SELECT data FROM assets ORDER BY id").fetchall()
        results, groups = [], {}
        for row in rows:
            item = json.loads(row[0])
            if item.get("kind") == "research_clue":
                item = decorate_clues(self.state_dir, [item], self.root)[0]
                if item.get("research_archived"):
                    continue
            metadata = item.get("metadata", {})
            if scope not in ('', 'all') and item.get("scope") != scope:
                continue
            if kind and item.get("kind") != kind:
                continue
            classification = item.get("classification", {})
            def values(key):
                base = metadata.get(key, metadata.get("concepts", metadata.get("concept_ids", "")) if key == "concept" else item.get(key, ""))
                group = {"direction": "directions_search", "topic": "topics_search"}.get(key)
                return [base, classification.get(group, [])] if group else base
            if any(value and not _matches(json.dumps(values(key), ensure_ascii=False), value)
                   for key, value in (("direction", direction), ("topic", topic), ("industry", industry), ("concept", concept), ("learning_state", learning_state))):
                continue
            searchable = json.dumps(item, ensure_ascii=False)
            matched = next((term for term in terms if _matches(searchable, term)), None)
            if terms and not matched:
                continue
            text = item.get("markdown", "")
            position = text.casefold().find(matched.casefold()) if matched else -1
            start = max(0, position - 80)
            result = dict(item, excerpt=text[start:start + 240], locator=item.get("path", ""),
                          match_reason=("alias: " + matched if matched and matched.casefold() != q.casefold() else "text"))
            if position >= 0:
                locations = metadata.get("locations", [])
                for location in locations:
                    if location.get("start", 0) <= position < location.get("end", 0):
                        result["locator"] = location
                        break
            results.append(result)
            groups[item["kind"]] = groups.get(item["kind"], 0) + 1
        return dict(results=results, total=len(results), groups=groups, engine=self.engine)

    def list_imports(self):
        result = []
        for path in sorted(self.imports_dir.glob("*/manifest.json")):
            if not path.is_symlink() and not path.parent.is_symlink():
                result.append(json.loads(path.read_text(encoding="utf-8")))
        return decorate_clues(self.state_dir, result, self.root)

    def _save(self, title, data, kind, name, markdown, status, metadata):
        checksum = digest(data)
        for existing in self.list_imports():
            if existing["metadata"].get("sha256") == checksum:
                return dict(existing, duplicate=True)
        current_total = sum(path.stat().st_size for path in self.imports_dir.glob("*/original") if path.is_file() and not path.is_symlink() and not path.parent.is_symlink())
        if current_total + len(data) > TOTAL_LIMIT:
            raise WorkspaceError("受管导入总量超过限制")
        id = uuid.uuid4().hex
        directory = self.imports_dir / id
        directory.mkdir()
        atomic_write(directory / "original", data)
        item = dict(id=id, title=title, kind=kind, status=status, scope="inbox", path=f"imports/{id}/original",
                    markdown=markdown, metadata={**metadata, "name": name, "sha256": checksum, "imported_at": now()}, duplicate=False)
        atomic_write(directory / "manifest.json", json.dumps(item, ensure_ascii=False))
        with connect(self.index) as db:
            encoded = json.dumps(item, ensure_ascii=False)
            db.execute("INSERT INTO assets VALUES (?, ?)", (id, encoded))
            if self.engine == "fts5-trigram":
                db.execute("INSERT INTO asset_fts VALUES (?, ?)", (id, encoded))
        return item

    @staticmethod
    def _source_type(value, default):
        value = value or default
        if not isinstance(value, str) or value not in SOURCE_TYPES:
            raise WorkspaceError("资料来源类型无效")
        return value

    def import_text(self, title, text, kind='note', source_url='', source_type='text'):
        _input(title, '标题', required=True)
        _input(text, '正文', LIMIT)
        _input(kind, '类型', 100, required=True)
        _input(source_url, '来源', 4096)
        source_type = self._source_type(source_type, 'text')
        data = text.encode('utf-8')
        if len(data) > LIMIT:
            raise WorkspaceError("文件超过 20 MB")
        return self._save(title, data, kind, title + ".txt", text, "searchable", {"format": "text", "source_url": source_url, "source_type": source_type})

    def import_file(self, name, data, kind='note', source_url='', source_type=''):
        _input(name, '文件名', 255, required=True)
        _input(kind, '类型', 100, required=True)
        _input(source_url, '来源', 4096)
        if not isinstance(name, str) or not name or Path(name).name != name or '\\' in name:
            raise WorkspaceError("文件名无效")
        if isinstance(data, str):
            if len(data) > ((LIMIT + 2) // 3) * 4:
                raise WorkspaceError("文件超过 20 MB")
            try:
                data = base64.b64decode(data, validate=True)
            except (ValueError, TypeError) as error:
                raise WorkspaceError("Base64 数据无效") from error
        if not isinstance(data, bytes) or len(data) > LIMIT:
            raise WorkspaceError("文件无效或超过 20 MB")
        suffix = Path(name).suffix.lower()
        inferred_source_type = {
            '.md': 'markdown', '.markdown': 'markdown', '.pdf': 'pdf',
            '.pptx': 'pptx', '.png': 'image', '.jpg': 'image',
            '.jpeg': 'image', '.webp': 'image', '.tif': 'image',
            '.tiff': 'image',
        }.get(suffix, 'text')
        source_type = self._source_type(source_type, inferred_source_type)
        metadata = {"format": suffix.lstrip('.'), "source_url": source_url, "source_type": source_type}
        status, text = "searchable", ""
        if suffix in {'.txt', '.md', '.markdown', '.rst'}:
            try:
                text = data.decode('utf-8-sig')
            except UnicodeDecodeError as error:
                raise WorkspaceError("文本必须为 UTF-8") from error
        elif suffix == '.pdf':
            if not shutil.which('pdftotext'):
                status = 'needs_extraction'
            else:
                try:
                    process = subprocess.run(['pdftotext', '-layout', '-', '-'], input=data, capture_output=True, timeout=60)
                    if process.returncode:
                        status = 'extraction_failed'
                    else:
                        pages = process.stdout.decode('utf-8', errors='replace').split('\f')
                        text, metadata['locations'] = self._sections([(dict(page=index + 1), page) for index, page in enumerate(pages) if page.strip()])
                        if not text.strip():
                            status = 'needs_extraction'
                except subprocess.TimeoutExpired:
                    status = 'extraction_failed'
        elif suffix == '.pptx':
            text, metadata['locations'] = self._pptx(data)
            if not text.strip():
                status = 'needs_extraction'
        elif suffix in {'.png', '.jpg', '.jpeg', '.webp', '.tif', '.tiff'}:
            status = 'needs_extraction'
            if shutil.which('tesseract'):
                try:
                    with tempfile.TemporaryDirectory() as directory:
                        source = Path(directory) / ('image' + suffix)
                        source.write_bytes(data)
                        process = subprocess.run(['tesseract', str(source), 'stdout'], capture_output=True, timeout=60)
                    if process.returncode == 0:
                        text = process.stdout.decode('utf-8', errors='replace').strip()
                        if text:
                            status = 'searchable'
                    else:
                        status = 'extraction_failed'
                except (OSError, subprocess.TimeoutExpired):
                    status = 'extraction_failed'
                metadata['extraction'] = 'tesseract OCR'
            else:
                metadata['extraction'] = 'OCR unavailable'
        elif suffix == '.ppt':
            raise WorkspaceError("旧版 PPT 不支持，请转换为 PPTX")
        else:
            raise WorkspaceError("不支持的文件格式")
        return self._save(name, data, kind, name, text, status, metadata)

    @staticmethod
    def _sections(sections):
        text, locations = '', []
        for locator, body in sections:
            if text:
                text += '\n\n'
            start = len(text)
            text += body.strip()
            locations.append({**locator, 'start': start, 'end': len(text)})
        return text, locations

    def _pptx(self, data):
        import io
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                entries = archive.infolist()
                if len(entries) > 10000 or sum(entry.file_size for entry in entries) > TOTAL_LIMIT or any(entry.file_size > LIMIT or (entry.file_size and not entry.compress_size) or (entry.compress_size and entry.file_size / entry.compress_size > 200) for entry in entries):
                    raise WorkspaceError("PPTX 解压大小超限")
                names = {entry.filename for entry in entries}
                if len(names) != len(entries):
                    raise WorkspaceError("PPTX 包含重复文件")
                parts = []
                for entry in entries:
                    match = re.fullmatch(r'ppt/slides/slide(\d+)\.xml', entry.filename)
                    if match:
                        xml = ElementTree.fromstring(archive.read(entry))
                        body = '\n'.join(node.text for node in xml.iter() if node.tag.endswith('}t') and node.text)
                        page = int(match.group(1))
                        parts.append((page, False, body))
                        rels = f'ppt/slides/_rels/slide{page}.xml.rels'
                        notes_path = None
                        if rels in names:
                            root = ElementTree.fromstring(archive.read(rels))
                            for relation in root:
                                if relation.get('Type', '').endswith('/notesSlide') and relation.get('TargetMode') != 'External':
                                    notes_path = posixpath.normpath(posixpath.join('ppt/slides', relation.get('Target', '')))
                                    break
                        else:
                            notes_path = f'ppt/notesSlides/notesSlide{page}.xml'
                        if notes_path and re.fullmatch(r'ppt/notesSlides/notesSlide\d+\.xml', notes_path) and notes_path in names:
                            notes = ElementTree.fromstring(archive.read(notes_path))
                            body = '\n'.join(node.text for node in notes.iter() if node.tag.endswith('}t') and node.text)
                            parts.append((page, True, body))
                return self._sections([(dict(page=page, part='notes' if notes else 'slide'), body) for page, notes, body in sorted(parts) if body])
        except (zipfile.BadZipFile, ElementTree.ParseError, RuntimeError) as error:
            raise WorkspaceError("PPTX 格式无效") from error

    def original_path(self, id):
        if not isinstance(id, str) or not re.fullmatch(r'[0-9a-f]{32}', id):
            raise WorkspaceError("原件不存在", 404)
        path = safe_path(self.imports_dir, id + '/original')
        if not path.is_file() or not (path.parent / 'manifest.json').is_file():
            raise WorkspaceError("原件不存在", 404)
        return path

    def preview_project(self, path, files):
        if not isinstance(path, (str, Path)):
            raise WorkspaceError("项目路径无效")
        _input(str(path), '项目路径', 4096, required=True)
        original = Path(path).absolute()
        if any(part.is_symlink() for part in (original, *original.parents)):
            raise WorkspaceError("不允许跟随软链接")
        root = Path(path).resolve()
        if not root.is_dir() or not isinstance(files, list) or not files or len(files) > 1000 or any(not isinstance(item, str) for item in files) or len(set(files)) != len(files):
            raise WorkspaceError("需要项目目录和明确选择的文件")
        for relative in files:
            _input(relative, '项目文件路径', 4096, required=True)
            safe_path(root, relative)
        probe = subprocess.run(['git', '-C', str(root), 'rev-parse', '--is-inside-work-tree'], capture_output=True)
        if probe.returncode == 0 and probe.stdout.strip() == b'true':
            ancestors = sorted({Path(*Path(relative).parts[:index]).as_posix()
                                for relative in files for index in range(1, len(Path(relative).parts))})
            if ancestors:
                gitlinks = subprocess.run(['git', '-C', str(root), '--literal-pathspecs', 'ls-files', '--stage', '-z', '--', *ancestors], capture_output=True)
                if gitlinks.returncode:
                    raise WorkspaceError("无法检查项目子模块")
                for entry in gitlinks.stdout.split(b'\0'):
                    if entry.startswith(b'160000 '):
                        submodule = entry.partition(b'\t')[2].decode('utf-8', errors='replace')
                        if any(relative == submodule or relative.startswith(submodule + '/') for relative in files):
                            raise WorkspaceError("项目文件位于子模块，已排除: " + submodule)
            ignored = subprocess.run(['git', '-C', str(root), 'check-ignore', '--stdin', '-z'],
                                     input=b''.join(relative.encode('utf-8') + b'\0' for relative in files), capture_output=True)
            if ignored.returncode not in (0, 1):
                raise WorkspaceError("无法检查项目 Git 忽略规则")
            if ignored.stdout:
                name = ignored.stdout.split(b'\0', 1)[0].decode('utf-8', errors='replace')
                raise WorkspaceError("项目文件被 Git 忽略规则排除: " + name)
        selected, total = [], 0
        for relative in files:
            if not isinstance(relative, str):
                raise WorkspaceError("项目文件路径无效")
            _input(relative, '项目文件路径', 4096, required=True)
            parts = Path(relative).parts
            if any(part.lower() in BLOCKED_PARTS or part.startswith('.') for part in parts) or Path(relative).suffix.lower() not in PROJECT_EXTENSIONS or re.search(r'(secret|credential|password|token|private.?key|\.env)', relative, re.I):
                raise WorkspaceError("项目文件被排除: " + relative)
            target = safe_path(root, relative)
            if not target.is_file():
                raise WorkspaceError("项目文件不存在: " + relative)
            if target.stat().st_size > LIMIT:
                raise WorkspaceError("项目文件大小超限")
            data = target.read_bytes()
            total += len(data)
            if len(data) > LIMIT or total > TOTAL_LIMIT:
                raise WorkspaceError("项目文件大小超限")
            try:
                data.decode('utf-8')
            except UnicodeDecodeError as error:
                raise WorkspaceError("项目文件必须为 UTF-8: " + relative) from error
            selected.append(dict(path=relative, size=len(data), sha256=digest(data)))
        def git(*args):
            result = subprocess.run(['git', '-C', str(root), *args], capture_output=True, text=True)
            return result.stdout.strip() if result.returncode == 0 else None
        return dict(path=str(root), files=selected, total_bytes=total, commit=git('rev-parse', 'HEAD'), dirty=bool(git('status', '--porcelain')) if git('rev-parse', '--is-inside-work-tree') else None)

    def import_project(self, path, files, origin='personal', contribution=''):
        _input(contribution, '贡献', 10000)
        if origin not in ('personal', 'external') or (origin == 'personal' and not contribution.strip()):
            raise WorkspaceError("个人项目必须说明贡献")
        preview = self.preview_project(path, files)
        sections = []
        for item in preview['files']:
            data = safe_path(Path(preview['path']), item['path']).read_bytes()
            if digest(data) != item['sha256']:
                raise WorkspaceError("项目文件已变化，请重新预览")
            sections.append((dict(path=item['path'], commit=preview['commit'], line_start=1, line_end=len(data.decode('utf-8').splitlines())), data.decode('utf-8')))
        text, locations = self._sections(sections)
        payload = json.dumps(dict(files=[{**entry, 'content': body} for entry, (_, body) in zip(preview['files'], sections)], commit=preview['commit']), ensure_ascii=False).encode('utf-8')
        return self._save(Path(preview['path']).name, payload, 'project', 'project.json', text, 'searchable', {**preview, 'origin': origin, 'contribution': contribution, 'format': 'project', 'source_type': 'project', 'locations': locations})

    def concepts(self):
        result = []
        for path in sorted((self.root / 'learning').rglob('*.md')):
            if path.name.startswith('_'):
                continue
            _, body = read_markdown(path)
            raw = path.read_text(encoding='utf-8')
            line_offset = raw[:-len(body)].count('\n') if body else 0
            headings = list(re.finditer(r'^(#{1,6})[ \t]+(.+?)[ \t]*#*[ \t]*$', body, re.MULTILINE))
            seen = {}
            for index, match in enumerate(headings):
                explicit = ANCHOR_RE.search(match.group(2))
                title = ANCHOR_RE.sub('', match.group(2)).strip()
                slug = _anchor(title)
                count = seen.get(slug, 0)
                seen[slug] = count + 1
                anchor = explicit.group('id') if explicit else slug + ('-' + str(count) if count else '')
                relative = path.relative_to(self.root).as_posix()
                aliases = next((list(group) for group in ALIASES if any(_matches(title, name) for name in group)), [])
                end = next((following.start() for following in headings[index + 1:]
                            if len(following.group(1)) <= len(match.group(1))), len(body))
                line_start = line_offset + body.count('\n', 0, match.start()) + 1
                line_end = line_offset + body.count('\n', 0, end) + (0 if end and body[end - 1] == '\n' else 1)
                result.append(dict(id=relative + '#' + anchor, title=title, path=relative, anchor=anchor,
                                   aliases=aliases, source_type='explicit_anchor' if explicit else 'heading',
                                   locator=dict(path=relative, anchor=anchor, line_start=line_start, line_end=line_end)))
        config = self.root / 'knowledge' / 'concepts.yaml'
        if config.is_file():
            data = yaml.safe_load(config.read_text(encoding='utf-8')) or []
            result.extend(data.get('concepts', []) if isinstance(data, dict) else data)
        return result

    def _records(self, folder):
        result = []
        for path in sorted((self.root / 'knowledge' / folder).rglob('*')):
            if not path.is_file() or path.is_symlink():
                continue
            relative = path.relative_to(self.root).as_posix()
            if path.suffix == '.md':
                metadata, body = read_markdown(path)
                heading = re.search(r'^#\s+(.+?)\s*#*\s*$', body, re.MULTILINE)
                result.append(self._record(folder, relative, metadata, body,
                                           metadata.get('title') or metadata.get('name') or (heading.group(1) if heading else path.stem)))
            elif path.suffix in ('.yaml', '.yml'):
                data = json_safe(yaml.safe_load(path.read_text(encoding='utf-8')) or [])
                entries = data if isinstance(data, list) else data.get(folder, data.get('records', [data])) if isinstance(data, dict) else []
                for index, entry in enumerate(entries):
                    if not isinstance(entry, dict):
                        continue
                    result.append(self._record(folder, relative, entry, entry.get('markdown', ''),
                                               entry.get('title') or entry.get('name') or f'{path.stem}-{index + 1}'))
        return result

    @staticmethod
    def _record(folder, relative, metadata, markdown, title):
        kind = 'capability' if folder == 'capabilities' else 'goal'
        concepts = metadata.get('concepts', metadata.get('concept', []))
        source_ids = metadata.get('source_ids', metadata.get('sources', metadata.get('source', [])))
        if isinstance(concepts, str):
            concepts = [concepts]
        if isinstance(source_ids, str):
            source_ids = [source_ids]
        result = dict(json_safe(metadata))
        result.update(id=metadata.get('id', relative), title=title, kind=kind,
                      path=relative, markdown=markdown, concepts=concepts or [],
                      source_ids=source_ids or [], contribution=metadata.get('contribution', ''),
                      industry=metadata.get('industry', []))
        return result

    def capabilities(self):
        return self._records('capabilities')

    def goals(self):
        return self._records('goals')

    def extractors(self):
        return {'text': True, 'pdf': bool(shutil.which('pdftotext')), 'pptx': True,
                'image_ocr': bool(shutil.which('tesseract')), 'ppt': False}
