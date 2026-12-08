#!/usr/bin/env python3
"""Restore a verified backup into an independent empty directory."""
import argparse
import json
from pathlib import Path

from workspace_backup import restore_backup
from workspace_common import WorkspaceError


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("target", type=Path)
    args = parser.parse_args()
    try:
        result = restore_backup(args.archive, args.target)
    except WorkspaceError as error:
        parser.exit(1, str(error) + "\n")
    print(json.dumps({"target": str(args.target.resolve()), "files": len(result["manifest"]["files"]),
                      "tasks": "历史已还原，不自动重跑；启动时重建索引"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
