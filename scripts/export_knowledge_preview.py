#!/usr/bin/env python3
"""Export a read-only snapshot of the knowledge base."""
import argparse
import datetime
import json
import re
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import unquote, urlsplit

import yaml

from lib_frontmatter import load_papers
from scan_open_source import classify, stale_list


def json_safe(value):
    if isinstance(value, (datetime.date, datetime.datetime)):
        return value.isoformat()
    if isinstance(value, dict):
        return {str(key): json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(item) for item in value]
    return value


def read_markdown(path):
    text = path.read_text(encoding="utf-8")
    match = re.match(r"\A---[ \t]*\n(.*?)\n---[ \t]*(?:\n|\Z)", text, re.DOTALL)
    if not match:
        return {}, text
    metadata = yaml.safe_load(match.group(1)) or {}
    return metadata if isinstance(metadata, dict) else {}, text[match.end():]


def thumbnail(root, path, markdown):
    for match in re.finditer(r"!\[[^\]]*\]\(\s*(?:<([^>]+)>|([^\s)]+))", markdown):
        url = urlsplit(match.group(1) or match.group(2))
        if url.scheme or url.netloc or not url.path:
            continue
        candidate = (path.parent / unquote(url.path)).resolve()
        if candidate.is_relative_to(root) and candidate.is_file():
            return candidate.relative_to(root).as_posix()
    return ""


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], check=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout.decode("utf-8")


def build_data(root, today=None):
    root = Path(root).resolve()
    today = today or datetime.date.today()
    raw_papers = load_papers(str(root / "papers"))
    papers = []
    for record in raw_papers:
        path = Path(record["_path"])
        _, body = read_markdown(path)
        paper = dict(record)
        paper.update(id=record["_slug"], path=path.relative_to(root).as_posix(),
                     primary_direction=path.relative_to(root / "papers").parts[0],
                     oss_tier=classify(record), markdown=body,
                     thumbnail=thumbnail(root, path, body))
        paper["_path"] = paper["path"]
        papers.append(paper)

    ids = {paper["id"] for paper in papers}
    lineage = []
    for paper in papers:
        for kind in ("builds_on", "supersedes"):
            references = paper.get(kind) or []
            if isinstance(references, str):
                references = [references]
            for reference in references:
                lineage.append(dict(source=reference, target=paper["id"], kind=kind,
                                    resolved=reference in ids))

    documents = []
    for folder in ("comparisons", "learning", "reports"):
        for path in sorted((root / folder).rglob("*.md")):
            if path.name.startswith("_"):
                continue
            metadata, body = read_markdown(path)
            relative = path.relative_to(root).as_posix()
            heading = re.search(r"^#\s+(.+?)\s*$", body, re.MULTILINE)
            kind = folder[:-1] if folder != "learning" else "learning"
            if folder == "comparisons":
                kind = "insight" if path.stem == "insights" else (
                    "survey" if "survey" in str(metadata.get("type", "")) or "survey" in path.stem else "comparison")
            parts = path.relative_to(root / folder).parts
            documents.append(dict(id=relative, path=relative, title=metadata.get("title") or
                                  (heading.group(1) if heading else path.stem), kind=kind,
                                  direction=parts[0] if len(parts) > 1 else "", markdown=body))

    experiments = []
    for path in sorted((root / "reproductions").rglob("*.md")):
        if path.name.startswith("_"):
            continue
        metadata, body = read_markdown(path)
        relative = path.relative_to(root).as_posix()
        experiments.append({**metadata, "id": relative, "path": relative, "markdown": body})

    commits = []
    log = git(root, "-c", "core.quotePath=false", "log", "-12", "--format=%x1e%H%x00%h%x00%cI%x00%s", "--name-only")
    for entry in log.split("\x1e"):
        if not entry.strip():
            continue
        header, _, files = entry.strip("\n").partition("\n")
        commit_hash, short_hash, date, subject = header.split("\x00", 3)
        commits.append(dict(hash=commit_hash, short_hash=short_hash, date=date,
                            subject=subject, files=[line for line in files.splitlines() if line]))

    memory = root / "KB-MEMORY.md"
    tasks = []
    if memory.exists():
        for line in memory.read_text(encoding="utf-8").splitlines():
            match = re.match(r"\s*[-*+]\s+\[ \]\s+(.+)", line)
            if match:
                tasks.append(dict(title=match.group(1), source="KB-MEMORY.md", path="KB-MEMORY.md"))
    stale = stale_list(raw_papers, today=today)
    stats = dict(papers=len(papers), landmarks=sum(p.get("landmark") is True for p in papers),
                 comparisons=sum(d["kind"] == "comparison" for d in documents),
                 insights=sum(d["kind"] == "insight" for d in documents),
                 learning=sum(d["kind"] == "learning" for d in documents), experiments=len(experiments),
                 stale_oss=len(stale),
                 unresolved_lineage=sum(not edge["resolved"] for edge in lineage))
    stats.update(planned=sum(p.get("reproduction") == "planned" for p in papers),
                 blocked=sum(str(p.get("reproduction") or "").startswith("blocked") for p in papers),
                 partial=sum(p.get("reproduction") == "partial" for p in papers))
    source_dirty = bool(git(root, "status", "--porcelain", "--", "papers", "assets", "comparisons",
                            "learning", "reports", "reproductions", "indices", "KB-MEMORY.md").strip())
    return json_safe(dict(as_of=today.isoformat(), source_dirty=source_dirty,
                          stale_oss_ids=[paper["_slug"] for paper in stale], generated_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                          source_commit=git(root, "rev-parse", "HEAD").strip(), papers=papers,
                          lineage=lineage, documents=documents, experiments=experiments,
                          commits=commits, stats=stats, tasks=tasks))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path(".planning/sketches/001-knowledge-workspace/data.js"))
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    data = build_data(root)
    output = args.output if args.output.is_absolute() else root / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    encoded = json.dumps(data, ensure_ascii=False, allow_nan=False).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=output.parent, delete=False) as file:
        temporary = Path(file.name)
        try:
            file.write("window.FRONTIER_DATA = " + encoded + ";\n")
            file.close()
            temporary.replace(output)
        finally:
            temporary.unlink(missing_ok=True)
    print("papers={papers} documents={documents} experiments={experiments} commits={commits}".format(
        papers=len(data["papers"]), documents=len(data["documents"]),
        experiments=len(data["experiments"]), commits=len(data["commits"])))


if __name__ == "__main__":
    main()
