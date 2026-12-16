"""Build or verify a local newspaper. There is no deploy operation."""
import argparse
import json
import sys
from pathlib import Path

from .config import load_config
from .curate import load_candidates, select
from .render import render
from .site import compare_directory, fingerprint, validate_files, write_site
from .sources import load_source


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python3 -m curiosity", description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    for action, description in (
        ("prepare", "normalize one enabled source to editable JSON on stdout"),
        ("plan", "explain the selection by date without writing files"),
        ("build", "create a static site under a new or empty local directory"),
        ("check", "rebuild in memory and verify the existing output byte for byte"),
    ):
        command = commands.add_parser(action, help=description, allow_abbrev=False)
        command.add_argument("--config", type=Path, required=True)
        if action in {"build", "check"}:
            command.add_argument("--output", type=Path, required=True)
        if action == "prepare":
            command.add_argument("--source", required=True, help="source ID")
    args = parser.parse_args(argv)
    try:
        cfg = load_config(args.config)
        root = args.config.resolve().parent
        if args.command == "prepare":
            source = next((s for s in cfg["sources"] if s["id"] == args.source and s["enabled"]), None)
            if source is None:
                raise ValueError("unknown or disabled source")
            print(json.dumps(load_source(root, source), ensure_ascii=False, indent=2))
            return 0
        rows = load_candidates(root, cfg)
        issues, report = select(cfg, rows)
        if args.command == "plan":
            print(json.dumps({"candidates": len(rows), "byDate": report}, indent=2, sort_keys=True))
            return 0
        files = render(cfg, issues)
        validate_files(files, cfg)
        if args.command == "build":
            write_site(args.output, files)
        else:
            compare_directory(args.output, files)
        print(json.dumps(dict(action=args.command, issues=len(issues), articles=sum(map(len, issues.values())),
                              html=sum(name.endswith(".html") for name in files), files=len(files),
                              sha256=fingerprint(files)), sort_keys=True))
        return 0
    except (OSError, ValueError, RecursionError) as error:
        print(f"{args.command} failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
