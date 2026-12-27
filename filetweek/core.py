"""One-way file comparison and guarded replacement engine."""
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
import hashlib
import json
import os
import shutil
import tempfile

@dataclass
class Options:
    policy: str = "newer"
    recursive: bool = True
    match_by: str = "relative_path"
    extension: str = ""
    min_size: int = 0
    newer_by_seconds: float = 0
    compare_hash: bool = False
    backup: bool = True
    require_newer: bool = False
    require_larger: bool = False
    require_different: bool = False

@dataclass
class PlanItem:
    source: str
    target: str
    relative: str
    action: str
    reason: str
    source_size: int
    target_size: int | None
    source_mtime: float
    target_mtime: float | None
    fingerprint: str

def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1048576), b""):
            digest.update(block)
    return digest.hexdigest()

def contained(path, root):
    return path == root or root in path.parents

def check_folders(source, target):
    source, target = Path(source).resolve(), Path(target).resolve()
    if not source.is_dir() or not target.is_dir():
        raise ValueError("Select two existing folders.")
    if contained(source, target) or contained(target, source):
        raise ValueError("Source and destination must be separate non-nested folders.")
    return source, target

def fingerprint(source, target):
    a = source.stat()
    b = target.stat() if target.is_file() else None
    return ":".join(map(str, (a.st_size, a.st_mtime_ns, b.st_size if b else "-", b.st_mtime_ns if b else "-")))

def scan(source, target, options=None):
    options = options or Options()
    if options.policy not in ("newer", "larger", "different", "missing", "always", "custom"):
        raise ValueError("Unsupported replacement policy.")
    if options.match_by not in ("relative_path", "filename"):
        raise ValueError("Unsupported match mode.")
    source, target = check_folders(source, target)
    allowed = {x.strip().lower().lstrip(".") for x in options.extension.split(",") if x.strip()}
    walk = lambda root: sorted((p for p in (root.rglob("*") if options.recursive else root.iterdir()) if p.is_file() and not p.is_symlink()), key=lambda p: str(p).lower())
    by_name = {}
    if options.match_by == "filename":
        for path in walk(target):
            by_name.setdefault(path.name.casefold(), []).append(path)
    plan = []
    for src in walk(source):
        rel = src.relative_to(source)
        a = src.stat()
        if (allowed and src.suffix.lower().lstrip(".") not in allowed) or a.st_size < options.min_size:
            continue
        candidates = by_name.get(src.name.casefold(), []) if options.match_by == "filename" else [target / rel]
        if len(candidates) > 1:
            plan.append(PlanItem(str(src), "", str(rel), "conflict", "Ambiguous filename match", a.st_size, None, a.st_mtime, None, ""))
            continue
        dst = candidates[0] if candidates else target / rel
        if dst.is_symlink() or (dst.exists() and not dst.is_file()):
            plan.append(PlanItem(str(src), str(dst), str(rel), "conflict", "Unsafe destination path", a.st_size, None, a.st_mtime, None, ""))
            continue
        if not dst.exists():
            plan.append(PlanItem(str(src), str(dst), str(rel), "copy", "Missing from destination", a.st_size, None, a.st_mtime, None, fingerprint(src, dst)))
            continue
        b = dst.stat()
        newer = a.st_mtime > b.st_mtime + options.newer_by_seconds
        larger = a.st_size > b.st_size
        different = sha256(src) != sha256(dst) if options.compare_hash or options.require_different else (a.st_size != b.st_size or a.st_mtime_ns != b.st_mtime_ns)
        decision = {
            "newer": newer, "larger": larger, "different": different, "missing": False, "always": True,
            "custom": any((options.require_newer, options.require_larger, options.require_different)) and
                      (not options.require_newer or newer) and (not options.require_larger or larger) and
                      (not options.require_different or different),
        }[options.policy]
        plan.append(PlanItem(str(src), str(dst), str(rel), "replace" if decision else "skip", f"newer={newer}; larger={larger}; different={different}", a.st_size, b.st_size, a.st_mtime, b.st_mtime, fingerprint(src, dst)))
    return plan

def execute(plan, source, target, *, confirmation=False, backup=True):
    if not confirmation:
        raise ValueError("Explicit confirmation required.")
    source, target = check_folders(source, target)
    backup_root = target.parent / (target.name + "_filetweek_backups") / datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    results = []
    for item in plan:
        if item.action not in ("replace", "copy"):
            continue
        src, dst = Path(item.source), Path(item.target)
        try:
            if not contained(src.resolve(), source) or not contained(dst.resolve(strict=False), target):
                raise ValueError("Path escaped selected folder.")
            if src.is_symlink() or dst.is_symlink():
                raise ValueError("Symbolic links blocked.")
            if fingerprint(src, dst) != item.fingerprint:
                raise ValueError("File changed since preview. Scan again.")
            if item.action == "replace" and not dst.is_file():
                raise ValueError("Destination missing since preview.")
            if item.action == "copy" and dst.exists():
                raise ValueError("Destination appeared since preview.")
            dst.parent.mkdir(parents=True, exist_ok=True)
            if item.action == "replace" and backup:
                backup_file = backup_root / dst.relative_to(target)
                backup_file.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(dst, backup_file)
            fd, temp_path = tempfile.mkstemp(prefix=".filetweek_", dir=dst.parent)
            os.close(fd)
            try:
                shutil.copy2(src, temp_path)
                os.replace(temp_path, dst)
            finally:
                if os.path.exists(temp_path):
                    os.unlink(temp_path)
            results.append({"file": item.relative, "action": item.action, "status": "ok"})
        except Exception as exc:
            results.append({"file": item.relative, "action": item.action, "status": "error", "message": str(exc)})
    return results

def export_json(plan, path):
    Path(path).write_text(json.dumps([asdict(x) for x in plan], indent=2), encoding="utf-8")
