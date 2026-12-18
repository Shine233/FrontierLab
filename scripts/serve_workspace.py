#!/usr/bin/env python3
"""Run the local learning workspace; reviewed knowledge stays in Markdown/Git."""
import argparse
import base64
import binascii
import json
import mimetypes
import secrets
import subprocess
import threading
import traceback
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

import yaml

from workspace_agents import AgentManager, COMPATIBILITY_TEMPLATES, SKILLS
from workspace_backup import create_backup
from workspace_common import WorkspaceError, digest, safe_path
from workspace_codex import model_catalog
from workspace_library import KnowledgeLibrary
from workspace_publish import Publisher
from workspace_reading import ReadingStore
from workspace_research import ResearchInbox
from workspace_taxonomy import TaxonomyStore

ROOT = Path(__file__).resolve().parents[1]
MAX_BODY = 29 * 1024 * 1024
STATIC = {
    "/": ("web/index.html", "text/html; charset=utf-8"),
    "/index.html": ("web/index.html", "text/html; charset=utf-8"),
    "/app.js": ("web/app.js", "text/javascript; charset=utf-8"),
    "/organize.js": ("web/organize.js", "text/javascript; charset=utf-8"),
    "/style.css": ("web/style.css", "text/css; charset=utf-8"),
    "/reader.js": ("web/reader.js", "text/javascript; charset=utf-8"),
    "/reader.css": ("web/reader.css", "text/css; charset=utf-8"),
    "/renderer.js": ("web/renderer.js", "text/javascript; charset=utf-8"),
    "/renderer.css": ("web/renderer.css", "text/css; charset=utf-8"),
    "/pdf-reader.js": ("web/pdf-reader.js", "text/javascript; charset=utf-8"),
    "/pdf-reader.css": ("web/pdf-reader.css", "text/css; charset=utf-8"),
    "/theme.js": (".planning/sketches/001-knowledge-workspace/theme.js", "text/javascript; charset=utf-8"),
    "/theme.css": (".planning/sketches/themes/default.css", "text/css; charset=utf-8"),
    "/designs/comparison/": (".planning/sketches/004-comparison-dashboard/index.html", "text/html; charset=utf-8"),
    "/designs/comparison/index.html": (".planning/sketches/004-comparison-dashboard/index.html", "text/html; charset=utf-8"),
    "/designs/comparison/sketch.css": (".planning/sketches/004-comparison-dashboard/sketch.css", "text/css; charset=utf-8"),
    "/designs/comparison/sketch.js": (".planning/sketches/004-comparison-dashboard/sketch.js", "text/javascript; charset=utf-8"),
    "/designs/001-knowledge-workspace/theme.js": (".planning/sketches/001-knowledge-workspace/theme.js", "text/javascript; charset=utf-8"),
    "/designs/themes/default.css": (".planning/sketches/themes/default.css", "text/css; charset=utf-8"),
}


def required(data, key):
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise WorkspaceError(f"缺少 {key}")
    return value


class WorkspaceServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address, root=ROOT, state_dir=None, start_agents=True):
        if address[0] not in ("127.0.0.1", "localhost"):
            raise WorkspaceError("本地工作台仅支持 loopback 监听")
        self.root = Path(root).resolve()
        self.state_dir = Path(state_dir or self.root / ".frontierlab").resolve()
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.state_dir.chmod(0o700)
        self.csrf_token = secrets.token_urlsafe(32)
        self.library = KnowledgeLibrary(self.root, self.state_dir)
        self.publisher = Publisher(self.root, self.state_dir)
        self.recovery_warning = ""
        try:
            self.publisher.recover()
        except WorkspaceError as error:
            if error.status != 409:
                raise
            self.recovery_warning = str(error)
        self.library.reindex()
        self.reading = ReadingStore(self.root, self.state_dir, self.library)
        self.agents = AgentManager(self.root, self.state_dir)
        self.research = ResearchInbox(self.library, self.agents)
        self.taxonomy = TaxonomyStore(self.library, self.agents)
        self.import_lock = threading.RLock()
        self.backups = {}
        super().__init__(address, WorkspaceHandler)
        if start_agents:
            self.agents.start()

    def server_close(self):
        self.agents.stop()
        super().server_close()

    def git_status(self):
        def run(*args):
            result = subprocess.run(["git", "-C", str(self.root), *args], capture_output=True,
                                    text=True, timeout=10)
            return result.stdout.strip() if result.returncode == 0 else ""
        return {"head": run("rev-parse", "--short", "HEAD"),
                "branch": run("branch", "--show-current"),
                "status": run("status", "--short"), "commit_enabled": False,
                "commit_reason": "实现改动等待整体效果确认；本次只保存，不提交。"}

    def skills(self):
        result = []
        legacy_for = {target: legacy for legacy, target in COMPATIBILITY_TEMPLATES.items()}
        for skill_id in SKILLS:
            path = self.root / "skills" / skill_id / "SKILL.md"
            if not path.is_file():
                legacy = legacy_for.get(skill_id)
                path = self.root / "skills" / legacy / "SKILL.md" if legacy else path
            if not path.is_file() or path.is_symlink():
                continue
            text = path.read_text(encoding="utf-8")
            metadata = {}
            if text.startswith("---\n"):
                metadata = yaml.safe_load(text.split("---", 2)[1]) or {}
            result.append({"id": skill_id, "name": metadata.get("name", skill_id),
                           "description": metadata.get("description", ""), "hash": digest(text)})
        return result

    def bootstrap(self):
        snapshot = self.library.snapshot()
        tasks = self.agents.list_tasks()
        imports = self.library.list_imports()
        stats = dict(snapshot.get("stats", {}))
        stats.update(imports=len(imports),
                     running=sum(t.get("status") in ("starting", "running", "cancelling") for t in tasks),
                     pending_review=sum(t.get("review_status") in ("pending", "partial") for t in tasks))
        return {"csrf_token": self.csrf_token, "snapshot": snapshot, "stats": stats,
                "imports": imports, "concepts": self.library.concepts(),
                "assets": self.library.search(scope="formal")["results"],
                "capabilities": self.library.capabilities(), "goals": self.library.goals(),
                "settings": self.agents.settings(), "model_catalog": model_catalog(),
                "research_backlog": self.library.research_backlog(snapshot),
                "taxonomy": self.taxonomy.snapshot(),
                "skills": self.skills(), "tasks": tasks,
                "notifications": self.agents.notifications(), "git": self.git_status(),
                "recovery_warning": self.recovery_warning, "publication_conflicts": self.publisher.conflicts(),
                "extractors": self.library.extractors()}


class WorkspaceHandler(BaseHTTPRequestHandler):
    server_version = "FrontierLab/1"

    def setup(self):
        super().setup()
        self.connection.settimeout(20)

    def log_message(self, format, *args):
        pass

    def security(self, write=False):
        allowed = {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"}
        if self.headers.get("Host", "") not in allowed:
            raise WorkspaceError("无效的本地主机", 403)
        # Sandboxed diagram frames have an opaque origin; only public vendor code may cross it.
        public_diagram_script = not write and self.command in ('GET', 'HEAD') and urlsplit(self.path).path in (
            '/vendor/mermaid/frame.js', '/vendor/mermaid/mermaid.min.js')
        if public_diagram_script:
            return
        origin = self.headers.get("Origin")
        if origin and origin not in {f"http://{host}" for host in allowed}:
            raise WorkspaceError("拒绝跨站请求", 403)
        if self.headers.get("Sec-Fetch-Site") == "cross-site":
            raise WorkspaceError("拒绝跨站请求", 403)
        if write:
            token = self.headers.get("X-FrontierLab-Token", "")
            if not secrets.compare_digest(token, self.server.csrf_token):
                raise WorkspaceError("缺少本地会话 token，请刷新页面", 403)

    def send_bytes(self, value, content_type="application/json; charset=utf-8", status=200, filename=None, csp=None, resource_policy="same-origin"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(value)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Resource-Policy", resource_policy)
        self.send_header("Content-Security-Policy", csp or "default-src 'self'; script-src 'self'; worker-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self'; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(value)

    def json(self, data, status=200):
        self.send_bytes(json.dumps(data, ensure_ascii=False, allow_nan=False).encode(), status=status)

    def body(self):
        if self.headers.get("Transfer-Encoding"):
            raise WorkspaceError("不支持流式请求体", 400)
        if self.headers.get_content_type() != "application/json":
            raise WorkspaceError("需要 application/json", 415)
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            raise WorkspaceError("无效请求大小")
        if size < 1 or size > MAX_BODY:
            raise WorkspaceError("请求体过大或为空", 413)
        try:
            value = json.loads(self.rfile.read(size))
        except (ValueError, UnicodeError):
            raise WorkspaceError("JSON 格式错误")
        if not isinstance(value, dict):
            raise WorkspaceError("JSON 必须是对象")
        return value

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        self.dispatch(False)

    def do_POST(self):
        self.dispatch(True)

    def dispatch(self, write):
        try:
            self.security(write)
            path = unquote(urlsplit(self.path).path)
            query = {key: values[-1] for key, values in parse_qs(urlsplit(self.path).query).items()}
            if write:
                result = self.post(path, self.body())
            else:
                result = self.get(path, query)
                if result is None:
                    return
            self.json(result)
        except WorkspaceError as error:
            self.json({"error": str(error)}, error.status)
        except (KeyError, TypeError, ValueError, binascii.Error) as error:
            self.json({"error": "请求无效：" + str(error)[:240]}, 400)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:
            traceback.print_exc()
            self.json({"error": "本地服务处理失败；数据保留，请查看服务日志。"}, 500)

    def get(self, path, query):
        app = self.server
        if path.startswith('/read/'):
            self.send_bytes((ROOT / 'web/index.html').read_bytes(), 'text/html; charset=utf-8')
            return
        if path == '/vendor/mermaid/frame.html':
            self.send_bytes((ROOT / 'web/vendor/mermaid/frame.html').read_bytes(), 'text/html; charset=utf-8',
                            csp="default-src 'none'; script-src 'self'; style-src 'unsafe-inline'; img-src data:; font-src data:; connect-src 'none'; object-src 'none'; frame-ancestors 'self'; base-uri 'none'; form-action 'none'")
            return
        if path.startswith('/vendor/'):
            target = safe_path(ROOT / 'web/vendor', path.removeprefix('/vendor/'))
            if not target.is_file() or target.suffix.lower() not in ('.js', '.mjs', '.css', '.woff', '.woff2', '.ttf', '.bcmap', '.pfb', '.wasm', '.svg', '.gif'):
                raise WorkspaceError('资源不存在', 404)
            content_type = {'.mjs': 'text/javascript', '.js': 'text/javascript', '.wasm': 'application/wasm'}.get(target.suffix.lower()) or mimetypes.guess_type(target.name)[0] or 'application/octet-stream'
            policy = 'cross-origin' if path in ('/vendor/mermaid/frame.js', '/vendor/mermaid/mermaid.min.js') else 'same-origin'
            self.send_bytes(target.read_bytes(), content_type, resource_policy=policy)
            return
        if path in STATIC:
            relative, content_type = STATIC[path]
            self.send_bytes((ROOT / relative).read_bytes(), content_type)
            return
        if path == "/favicon.ico":
            self.send_bytes(b"", "image/x-icon", 204)
            return
        if path == "/api/bootstrap":
            return app.bootstrap()
        if path == "/api/search":
            return app.library.search(**{key: query.get(key, "") for key in
                                        ("q", "kind", "direction", "topic", "industry", "concept", "learning_state")},
                                      scope=query.get("scope", "formal"))
        if path == "/api/research/clues":
            return app.research.list_clues(include_archived=query.get("include_archived") == "1")
        if path == "/api/taxonomy":
            return app.taxonomy.snapshot()
        if path == "/api/taxonomy/suggestions":
            return app.taxonomy.suggestions(query.get("id") or None)
        if path == "/api/asset":
            return app.library.asset(required(query, "id"))
        if path == '/api/reading/document':
            return app.reading.document(required(query, 'id'))
        if path == '/api/reading/desk':
            return app.reading.desk(query.get('q', ''), query.get('state', ''))
        if path == '/api/reading/download':
            return app.reading.download_status(required(query, 'id'))
        if path == '/api/reading/file':
            target = app.reading.file(required(query, 'id'))
            self.send_bytes(Path(target).read_bytes(), 'application/pdf', filename='paper.pdf' if query.get('download') == '1' else None)
            return
        if path == '/api/reading/export':
            kind = query.get('format', 'json')
            result = app.reading.export(required(query, 'id'), kind)
            if not isinstance(result, (str, bytes)):
                result = json.dumps(result, ensure_ascii=False, indent=2)
            self.send_bytes(result.encode() if isinstance(result, str) else result,
                            'text/markdown; charset=utf-8' if kind == 'markdown' else 'application/json; charset=utf-8',
                            filename='annotations.md' if kind == 'markdown' else 'annotations.json')
            return
        if path == "/api/file":
            asset = app.library.asset(required(query, "id"))
            if asset.get("scope") == "inbox" or asset.get("metadata", {}).get("import_id"):
                target = app.library.original_path(asset.get("metadata", {}).get("import_id") or asset["id"])
            else:
                target = safe_path(app.root, asset["path"])
            if not target.is_file():
                raise WorkspaceError("原件不存在", 404)
            suffix = Path(asset.get("metadata", {}).get("name", target.name)).suffix.lower()
            content_type = mimetypes.guess_type("original" + suffix)[0] or "application/octet-stream"
            if suffix in (".md", ".txt", ".yaml", ".yml"):
                content_type = "text/plain; charset=utf-8"
            self.send_bytes(target.read_bytes(), content_type,
                            filename="original" + suffix if suffix not in (".png", ".jpg", ".jpeg", ".webp", ".pdf", ".md", ".txt") else None)
            return
        if path == "/api/media":
            relative = required(query, "path")
            if not relative.startswith("assets/") or Path(relative).suffix.lower() not in (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg"):
                raise WorkspaceError("图片路径不可访问", 404)
            target = safe_path(app.root, relative)
            if not target.is_file():
                raise WorkspaceError("图片不存在", 404)
            # SVG is used only as an img; its own response cannot run scripts.
            self.send_bytes(target.read_bytes(), mimetypes.guess_type(target.name)[0] or "image/png")
            return
        if path == "/api/tasks":
            return app.agents.list_tasks()
        if path == "/api/task":
            return app.agents.task(required(query, "id"))
        if path == "/api/events":
            return app.agents.events(required(query, "task_id"), max(0, int(query.get("after", 0))))
        if path == "/api/notifications":
            return app.agents.notifications()
        if path == "/api/backup":
            record = app.backups.get(query.get("id"))
            if not record:
                raise WorkspaceError("备份不存在，请重新创建", 404)
            self.send_bytes(Path(record["path"]).read_bytes(), "application/zip", filename="frontierlab-backup.zip")
            return
        raise WorkspaceError("未找到页面或接口", 404)

    def after_import(self, result):
        app = self.server
        if app.agents.settings().get("auto_analyze") and not result.get("duplicate") and result.get("markdown"):
            result["task"] = app.agents.create_task("material-learning", "分析所选资料，提出分类、关联知识点和后续行动；不要执行建议中的实验。", [result], result["title"])
        return result

    def post(self, path, data):
        app = self.server
        if path.startswith('/api/reading/'):
            if path == '/api/reading/upload':
                raw = base64.b64decode(required(data, 'data'), validate=True)
                return app.reading.upload(required(data, 'asset_id'), required(data, 'name'), raw, data.get('source_url', ''), data.get('version', ''))
            if path == '/api/reading/download':
                return app.reading.start_download(required(data, 'asset_id'), data.get('url', ''), data.get('version', ''))
            methods = {'/api/reading/position': app.reading.save_position,
                       '/api/reading/annotation': app.reading.save_annotation,
                       '/api/reading/annotation/update': app.reading.update_annotation,
                       '/api/reading/reply': app.reading.reply, '/api/reading/bookmark': app.reading.bookmark}
            if path in methods:
                return methods[path](data)
            if path == '/api/reading/ai':
                asset = app.library.asset(required(data, 'asset_id'))
                prompt = required(data, 'prompt')
                quote = data.get('quote', '')
                context = data.get('context', '')
                if not isinstance(quote, str) or not isinstance(context, str) or len(quote) > 8000 or len(context) > 8000 or len(prompt) > 8000:
                    raise WorkspaceError('选区或上下文过长')
                if not quote.strip() and not context.strip():
                    raise WorkspaceError('请明确选择发送的引文或评论')
                selected = {key: asset[key] for key in ('id', 'title', 'path', 'scope', 'kind') if key in asset}
                selected['markdown'] = '用户明确选择的引文：\n' + quote + '\n\n用户明确选择的上下文/评论：\n' + context
                anchor = data.get('anchor') or {}
                if not isinstance(anchor, dict):
                    raise WorkspaceError('定位信息无效')
                # Context used for local quote relocation is not selected model input.
                locator = {key: anchor[key] for key in ('type', 'source_hash', 'attachment_id', 'heading', 'page_index') if key in anchor}
                selected['metadata'] = {'selection_only': True, 'anchor': locator, 'source_title': asset.get('title', '')}
                return app.agents.create_task('material-learning', prompt + '\n仅根据选定内容回答；证据不足时说明缺口。建议进入候选，不修改原文。', [selected], '阅读：' + str(asset.get('title', ''))[:160])
        if path == "/api/research/capture":
            url = required(data, "url").strip()
            title, note = data.get("title", ""), data.get("note", "")
            if len(url) > 4096 or not isinstance(title, str) or not isinstance(note, str) or len(title) > 240 or len(note) > 1500:
                raise WorkspaceError("线索标题、链接或备注无效或过长")
            try:
                parsed = urlsplit(url)
                valid_url = parsed.scheme in ("http", "https") and parsed.hostname and not parsed.username and not parsed.password
            except ValueError:
                valid_url = False
            if not valid_url or any(char.isspace() for char in url):
                raise WorkspaceError("请填写完整的 http 或 https 链接")
            title = title.strip() or (parsed.hostname + parsed.path)[:240]
            text = f"# {title}\n\n研究线索，尚未分析；只保存链接与备注，未抓取原文。\n\n来源：{url}\n\n关注问题：{note.strip() or '待补充'}\n"
            # Capture deliberately bypasses automatic import analysis.
            with app.import_lock:
                return app.library.import_text(title, text, "research_clue", url, "webpage")
        if path == "/api/research/update":
            changes = {key: data[key] for key in ("title", "note", "archived") if key in data}
            with app.import_lock:
                result = app.research.update(required(data, "id"), data.get("expected_revision"), **changes)
                app.library.reindex()
                return result
        if path == "/api/research/analyze":
            with app.import_lock:
                result = app.research.analyze(required(data, "id"), data.get("expected_revision"),
                                              data.get("template", "paper-analysis"), data.get("prompt", ""))
                app.library.reindex()
                return result
        if path == "/api/research/link":
            with app.import_lock:
                return app.research.link_task(required(data, "id"), data.get("expected_revision"), required(data, "task_id"))
        if path == "/api/taxonomy/draft":
            return app.taxonomy.save_draft(data.get("catalog"), data.get("expected_revision"))
        if path == "/api/taxonomy/review":
            return app.taxonomy.create_review(data.get("assignments", []), data.get("expected_revision"),
                                              include_catalog=data.get("include_catalog", True))
        if path == "/api/import/text":
            with app.import_lock:
                return self.after_import(app.library.import_text(required(data, "title"), required(data, "text"),
                                                                data.get("kind", "note"), data.get("source_url", ""),
                                                                data.get("source_type", "text")))
        if path == "/api/import/file":
            name = required(data, "name")
            if Path(name).name != name or "\\" in name:
                raise WorkspaceError("文件名只能包含原始名称")
            raw = base64.b64decode(required(data, "data"), validate=True)
            if len(raw) > 20 * 1024 * 1024:
                raise WorkspaceError("单文件上限 20MB", 413)
            with app.import_lock:
                return self.after_import(app.library.import_file(name, raw, data.get("kind", "note"),
                                                                 data.get("source_url", ""), data.get("source_type", "")))
        if path == "/api/import/project/preview":
            return app.library.preview_project(required(data, "path"), data.get("files", []))
        if path == "/api/import/project":
            with app.import_lock:
                return self.after_import(app.library.import_project(required(data, "path"), data.get("files", []),
                                                                   data.get("origin", "personal"), data.get("contribution", "")))
        if path == "/api/import/review":
            asset = app.library.asset(required(data, "id"))
            if asset.get("scope") != "inbox":
                raise WorkspaceError("请选择收件箱中的资料")
            if not asset.get("markdown"):
                raise WorkspaceError("资料尚无可入库正文，请完成提取或补充文本")
            kind = asset.get("kind", "note")
            title = str(asset["title"]).replace("\n", " ")
            metadata = dict(asset.get("metadata", {}))
            metadata.update(id="material-" + asset["id"], title=title, type=kind, import_id=asset["id"], review_status="reviewed")
            content = "---\n" + yaml.safe_dump(metadata, allow_unicode=True, sort_keys=False) + "---\n\n" + asset["markdown"]
            item = {"id": "material", "title": title, "kind": kind,
                    "path": f"materials/imported/{asset['id']}.md", "content": content,
                    "dependencies": [], "sources": [asset["id"]]}
            return app.agents.create_manual_revision(title, [asset], [item], "人工原文入库：请检查来源、分类与正文后保存。")
        if path == "/api/records/review":
            record_type = required(data, "record_type")
            if record_type not in ("capability", "goal", "experiment"):
                raise WorkspaceError("记录类型无效")
            title, body = required(data, "title"), required(data, "body")
            if len(title) > 512 or len(body.encode()) > 1024 * 1024:
                raise WorkspaceError("记录过大")
            source_ids, concept_ids = data.get("source_ids", []), data.get("concept_ids", [])
            if not isinstance(source_ids, list) or not isinstance(concept_ids, list) or len(source_ids) > 20 or len(concept_ids) > 30:
                raise WorkspaceError("来源或知识点列表无效")
            concepts = {record.get("id") for record in app.library.concepts()}
            if any(identifier not in concepts for identifier in concept_ids):
                raise WorkspaceError("知识点不存在，请选择已有条目")
            inputs = [app.library.asset(identifier) for identifier in source_ids]
            contribution = data.get("contribution", "")
            if record_type == "capability" and (not inputs or not isinstance(contribution, str) or not contribution.strip()):
                raise WorkspaceError("能力证据需要实际来源和个人贡献")
            source_kind = data.get("source_kind", "plan")
            if record_type == "experiment" and source_kind not in ("plan", "author_report", "third_party", "local_measured"):
                raise WorkspaceError("实验结果来源无效")
            if record_type == "experiment" and source_kind == "local_measured" and not inputs:
                raise WorkspaceError("本地实测需关联运行记录或原始结果")
            identifier = record_type + "-" + uuid.uuid4().hex
            metadata = dict(id=identifier, title=title, type=record_type, concept_ids=concept_ids,
                            source_ids=source_ids, contribution=contribution, industry=data.get("industry", ""),
                            required_capabilities=data.get("required_capabilities", []), review_status="reviewed")
            if record_type == "experiment":
                metadata["source_kind"] = source_kind
            folder = {"capability": "knowledge/capabilities", "goal": "knowledge/goals", "experiment": "reproductions/manual"}[record_type]
            content = "---\n" + yaml.safe_dump(metadata, allow_unicode=True, sort_keys=False) + "---\n\n" + body
            item = dict(id="record", title=title, kind=record_type, path=f"{folder}/{identifier}.md", content=content,
                        sources=source_ids, dependencies=[])
            return app.agents.create_manual_revision(title, inputs, [item], "人工记录候选：请审查来源、个人贡献及结果边界。")
        if path == "/api/tasks":
            ids = data.get("input_ids", [])
            if not isinstance(ids, list) or len(ids) > 20:
                raise WorkspaceError("最多明确选择 20 份资料")
            inputs = [app.library.asset(identifier) for identifier in ids]
            return app.agents.create_task(required(data, "template"), data.get("prompt", ""), inputs, data.get("title", ""), data.get("context_task_ids", []))
        if path == "/api/tasks/chat":
            return app.agents.chat(required(data, "task_id"), required(data, "message"))
        if path == "/api/tasks/cancel":
            return app.agents.cancel(required(data, "task_id"))
        if path == "/api/tasks/retry":
            return app.agents.retry(required(data, "task_id"))
        if path == "/api/actions":
            return app.agents.select_actions(required(data, "task_id"), int(data["revision"]), data.get("action_ids", []))
        if path == "/api/review/commit":
            raise WorkspaceError("当前实现等待整体效果确认，Git 提交暂时禁用。", 409)
        if path in ("/api/review/preview", "/api/review/apply"):
            with app.agents.review_guard(required(data, "task_id"), int(data["revision"])) as revision:
                selected = data.get("selected", [])
                if not isinstance(selected, list) or not selected:
                    raise WorkspaceError("请至少选择一个候选条目")
                if path.endswith("preview"):
                    return app.publisher.preview(revision, selected, data.get("edits"))
                operation_id = required(data, "operation_id")
                result = app.publisher.apply(revision, selected, data.get("edits"), operation_id)
                app.agents.decide(data["task_id"], revision["number"], "accepted", selected)
                app.library.reindex()
                return result
        if path == "/api/review/decision":
            decision = required(data, "decision")
            if decision not in ("rejected", "deferred", "changes_requested"):
                raise WorkspaceError("未知审查决定")
            return app.agents.decide(required(data, "task_id"), int(data["revision"]), decision, data.get("item_ids", []))
        if path == "/api/notifications/read":
            return app.agents.read_notifications(data.get("ids"))
        if path == "/api/settings":
            return app.agents.update_settings(data)
        if path == "/api/probe":
            return app.agents.probe()
        if path == "/api/reindex":
            return app.library.reindex()
        if path == "/api/backup":
            with app.import_lock, app.agents.backup_guard():
                result = create_backup(app.root, app.state_dir)
                app.backups[result["id"]] = result
                return {"id": result["id"], "manifest": result["manifest"]}
        raise WorkspaceError("未找到接口", 404)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1", choices=("127.0.0.1", "localhost"))
    parser.add_argument("--port", default=8766, type=int)
    parser.add_argument("--library", type=Path, default=ROOT)
    args = parser.parse_args()
    with WorkspaceServer((args.host, args.port), args.library) as server:
        print(f"FrontierLab: http://{args.host}:{server.server_port} · 实现待验收，Git 提交禁用", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
