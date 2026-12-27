"""Command-line interface for FileTweek; previews by default."""
from __future__ import annotations

import argparse
import csv
from dataclasses import asdict, fields
import json
from pathlib import Path
import sys

from .core import Options, PlanItem, execute, scan


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="filetweek", description="Preview or apply one-way folder file updates.")
    parser.add_argument("source", type=Path, help="Folder containing source files")
    parser.add_argument("target", type=Path, help="Folder to update")
    parser.add_argument("--policy", choices=("newer", "larger", "different", "missing", "always", "custom"), default="newer")
    parser.add_argument("--match-by", choices=("relative_path", "filename"), default="relative_path")
    parser.add_argument("--extensions", default="", help="Comma-separated extensions, e.g. .pdf,.txt")
    parser.add_argument("--min-size", type=int, default=0)
    parser.add_argument("--newer-by-seconds", type=float, default=0.0)
    parser.add_argument("--hash", action="store_true", help="Use SHA-256 for difference detection")
    parser.add_argument("--no-recursive", action="store_true")
    parser.add_argument("--require-newer", action="store_true")
    parser.add_argument("--require-larger", action="store_true")
    parser.add_argument("--require-different", action="store_true")
    parser.add_argument("--report", type=Path, help="Save preview to .json or .csv")
    parser.add_argument("--apply", action="store_true", help="Apply eligible actions")
    parser.add_argument("--yes", action="store_true", help="Explicitly authorize --apply")
    parser.add_argument("--no-backup", action="store_true", help="Disable backups of originals")
    return parser


def save_report(plan: list[PlanItem], output: Path) -> None:
    records = [asdict(item) for item in plan]
    if output.suffix.lower() not in (".json", ".csv"):
        raise ValueError("Report must have .json or .csv extension")
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.suffix.lower() == ".json":
        output.write_text(json.dumps(records, indent=2), encoding="utf-8")
    else:
        with output.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=[field.name for field in fields(PlanItem)])
            writer.writeheader()
            writer.writerows(records)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.min_size < 0 or args.newer_by_seconds < 0:
            raise ValueError("Size and timestamp tolerance must not be negative")
        if args.policy == "custom" and not any((args.require_newer, args.require_larger, args.require_different)):
            raise ValueError("Custom policy needs at least one --require-* condition")
        if args.apply and not args.yes:
            raise ValueError("Applying changes requires both --apply and --yes")
        options = Options(
            policy=args.policy, recursive=not args.no_recursive, match_by=args.match_by,
            extension=args.extensions, min_size=args.min_size,
            newer_by_seconds=args.newer_by_seconds, compare_hash=args.hash,
            require_newer=args.require_newer, require_larger=args.require_larger,
            require_different=args.require_different,
        )
        plan = scan(args.source, args.target, options)
        for item in plan:
            print(f"{item.action.upper():8} {item.relative} | {item.reason}")
        counts = {action: sum(x.action == action for x in plan) for action in ("copy", "replace", "skip", "conflict")}
        print("Summary: " + ", ".join(f"{n} {action}" for action, n in counts.items()))
        if args.report:
            save_report(plan, args.report)
            print(f"Report saved: {args.report}")
        if not args.apply:
            print("DRY RUN: no files changed. Use --apply --yes to execute.")
            return 0
        if counts["conflict"]:
            raise ValueError("Conflicts detected; resolve before applying changes")
        results = execute(plan, args.source, args.target, confirmation=True, backup=not args.no_backup)
        failures = [item for item in results if item["status"] != "ok"]
        for failure in failures:
            print(f"ERROR {failure['file']}: {failure.get('message', 'unknown error')}", file=sys.stderr)
        print(f"Applied {len(results) - len(failures)} changes; {len(failures)} failures")
        return 1 if failures else 0
    except (OSError, ValueError) as error:
        print(f"FileTweek error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
