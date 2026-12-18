"""Research clue edits and task links; captured originals stay immutable."""
import fcntl
import json
import re
from contextlib import contextmanager
from pathlib import Path

from workspace_common import FORMAL_DIRS, WorkspaceError, connect, now, safe_path


def _revision(value):
    if type(value) is not int or value < 0:
        raise WorkspaceError("线索版本无效")


def _state(db, task_id, root, tables):
    if not task_id:
        return "saved", []
    task = db.execute("SELECT status,review_status FROM tasks WHERE id=?", (task_id,)).fetchone() if "tasks" in tables else None
    if not task:
        return "missing_task", []
    if task["status"] in ("queued", "starting", "running", "cancelling"):
        return ("queued" if task["status"] == "queued" else "running"), []
    if task["status"] in ("failed", "interrupted", "cancelled"):
        return ("failed" if task["status"] != "cancelled" else "cancelled"), []
    revision = db.execute("SELECT number,data FROM revisions WHERE task_id=? ORDER BY number DESC LIMIT 1", (task_id,)).fetchone() if "revisions" in tables else None
    outputs = []
    if revision and "decisions" in tables:
        accepted = {row[0] for row in db.execute("SELECT item_id FROM decisions WHERE task_id=? AND number=? AND decision='accepted'", (task_id, revision["number"]))}
        for item in json.loads(revision["data"]).get("items", []):
            if item.get("id") not in accepted:
                continue
            try:
                path = safe_path(root, item["path"])
                if path.relative_to(root).parts[0] in FORMAL_DIRS and path.is_file():
                    outputs.append(item["path"])
            except (KeyError, WorkspaceError):
                continue
    if outputs:
        return "analyzed", outputs
    return ("rejected" if task["review_status"] == "rejected" else "pending_review"), []


def decorate_clues(state_dir, imports, root=None):
    state_dir = Path(state_dir)
    clues = [item for item in imports if item.get("kind") == "research_clue"]
    if not clues:
        return imports
    overlays, statuses = {}, {}
    database = state_dir / "runtime.sqlite3"
    if database.is_file():
        with connect(database) as db:
            tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if "research_clues" in tables:
                overlays = {row["clue_id"]: dict(row) for row in db.execute("SELECT * FROM research_clues")}
            for item in clues:
                task_id = overlays.get(item["id"], {}).get("task_id")
                if task_id:
                    statuses[item["id"]] = _state(db, task_id, Path(root or state_dir.parent).resolve(), tables)
    result = []
    for item in imports:
        if item.get("kind") != "research_clue":
            result.append(item)
            continue
        overlay = overlays.get(item["id"], {})
        original_note = re.search(r"(?:^|\n)关注问题：(.*)", item.get("markdown", ""), re.S)
        note = overlay.get("note")
        if note is None:
            note = original_note[1].strip() if original_note else ""
            if note == "待补充":
                note = ""
        title = overlay.get("title") or item["title"]
        state, outputs = statuses.get(item["id"], ("saved", []))
        result.append({**item, "title": title, "research_revision": overlay.get("revision", 0),
                       "research_archived": bool(overlay.get("archived", False)),
                       "research_note": note, "research_task_id": overlay.get("task_id") or "",
                       "research_state": state, "research_outputs": outputs,
                       "markdown": f"# {title}\n\n研究线索，分析进度与审查状态见研究收件箱。\n\n来源：{item.get('metadata', {}).get('source_url', '')}\n\n关注问题：{note or '待补充'}\n"})
    return result


class ResearchInbox:
    def __init__(self, library, agents):
        self.library, self.agents = library, agents
        self.database = library.state_dir / "runtime.sqlite3"
        with connect(self.database) as db:
            db.execute("CREATE TABLE IF NOT EXISTS research_clues (clue_id TEXT PRIMARY KEY,title TEXT,note TEXT,archived INTEGER NOT NULL DEFAULT 0,revision INTEGER NOT NULL DEFAULT 0,task_id TEXT,updated_at TEXT)")

    @contextmanager
    def _lock(self):
        with open(self.library.state_dir / "research.lock", "a+b") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            yield

    def list_clues(self, include_archived=False):
        if type(include_archived) is not bool:
            raise WorkspaceError("归档筛选无效")
        return [item for item in self.library.list_imports() if item.get("kind") == "research_clue" and (include_archived or not item["research_archived"])]

    def _clue(self, clue_id, expected_revision, check=True):
        if not isinstance(clue_id, str) or not re.fullmatch(r"[a-f0-9]{32}", clue_id):
            raise WorkspaceError("线索 ID 无效")
        _revision(expected_revision)
        item = next((item for item in self.list_clues(True) if item["id"] == clue_id), None)
        if not item:
            raise WorkspaceError("研究线索不存在", 404)
        if check and item["research_revision"] != expected_revision:
            raise WorkspaceError("线索已有更新，请重新打开后编辑", 409)
        return item

    def _save(self, item, **changes):
        with connect(self.database) as db:
            db.execute("INSERT INTO research_clues(clue_id,title,note,archived,revision,task_id,updated_at) VALUES (?,?,?,?,?,?,?) ON CONFLICT(clue_id) DO UPDATE SET title=excluded.title,note=excluded.note,archived=excluded.archived,revision=excluded.revision,task_id=excluded.task_id,updated_at=excluded.updated_at",
                       (item["id"], changes.get("title", item["title"]), changes.get("note", item["research_note"]),
                        changes.get("archived", item["research_archived"]), item["research_revision"] + 1,
                        changes.get("task_id", item["research_task_id"]), now()))

    def update(self, clue_id, expected_revision, **changes):
        if not changes or set(changes) - {"title", "note", "archived"}:
            raise WorkspaceError("没有有效的线索修改")
        for key, limit in (("title", 240), ("note", 1500)):
            if key in changes:
                value = changes[key]
                if not isinstance(value, str) or len(value) > limit or "\x00" in value or (key == "title" and not value.strip()):
                    raise WorkspaceError("线索名称或备注无效或过长")
                changes[key] = value.strip()
        if "archived" in changes and type(changes["archived"]) is not bool:
            raise WorkspaceError("归档状态必须为布尔值")
        with self._lock():
            item = self._clue(clue_id, expected_revision)
            self._save(item, **changes)
            return self._clue(clue_id, expected_revision + 1)

    def analyze(self, clue_id, expected_revision, template="paper-analysis", prompt=""):
        aliases = {"paper-read": "paper-analysis", "deep-analysis": "paper-analysis", "analysis": "material-learning"}
        if isinstance(template, str):
            template = aliases.get(template, template)
        if template not in ("paper-analysis", "material-learning") or not isinstance(prompt, str) or len(prompt) > 4000 or "\x00" in prompt:
            raise WorkspaceError("分析方式或要求无效")
        with self._lock():
            item = self._clue(clue_id, expected_revision, check=False)
            if item["research_task_id"]:
                return self.agents.task(item["research_task_id"])
            if item["research_revision"] != expected_revision:
                raise WorkspaceError("线索已有更新，请重新打开后分析", 409)
            if item["research_archived"]:
                raise WorkspaceError("请先恢复归档线索", 409)
            task = self.agents.create_task(template, "分析这条研究线索。先核实来源、方法和证据；当前只保存了链接与关注问题，未抓取原文。证据不足时说明限制，结果进入人工审查。\n\n" + item["markdown"] + "\n补充要求：" + prompt, [item], title=item["title"])
            self._save(item, task_id=task["id"])
            return task

    def link_task(self, clue_id, expected_revision, task_id):
        if not isinstance(task_id, str) or not re.fullmatch(r"[a-f0-9]{32}", task_id):
            raise WorkspaceError("任务 ID 无效")
        with self._lock():
            item = self._clue(clue_id, expected_revision)
            task = self.agents.task(task_id)
            if not any(source.get("id") == clue_id for source in task["inputs"]):
                raise WorkspaceError("任务未使用这条线索，不能关联")
            if item["research_task_id"] and item["research_task_id"] != task_id:
                raise WorkspaceError("线索已有关联任务，请在原任务中继续", 409)
            if not item["research_task_id"]:
                self._save(item, task_id=task_id)
            return self._clue(clue_id, item["research_revision"] + (not item["research_task_id"]))
