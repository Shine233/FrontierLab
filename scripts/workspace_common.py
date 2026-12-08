"""Small shared contracts for the local workspace."""
import datetime
import hashlib
import os
import sqlite3
import tempfile
from pathlib import Path

FORMAL_DIRS = ("papers", "learning", "comparisons", "reports", "reproductions", "materials", "knowledge")


class WorkspaceError(ValueError):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def digest(value):
    return hashlib.sha256(value.encode("utf-8") if isinstance(value, str) else value).hexdigest()


def connect(path):
    db = sqlite3.connect(str(path), timeout=30)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA busy_timeout=30000")
    return db


def safe_path(root, relative):
    root = Path(root).resolve()
    relative = str(relative)
    if not relative or "\\" in relative or "\x00" in relative or Path(relative).is_absolute():
        raise WorkspaceError("需要有效的相对路径")
    path = root / relative
    if ".." in Path(relative).parts or not path.resolve().is_relative_to(root):
        raise WorkspaceError("路径超出允许范围")
    current = root
    for part in Path(relative).parts:
        current = current / part
        if current.is_symlink():
            raise WorkspaceError("不允许跟随软链接")
    return path


def atomic_write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = value.encode("utf-8") if isinstance(value, str) else value
    fd, name = tempfile.mkstemp(prefix=".frontierlab-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as file:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
        os.replace(name, path)
        directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        Path(name).unlink(missing_ok=True)
