"""Command line interface: jsonld-lint FILE... (HTML or .json/.jsonld)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .core import Result, lint_blocks, lint_html


def _lint_path(path: str) -> Result:
    text = (
        sys.stdin.read()
        if path == "-"
        else Path(path).read_text(encoding="utf-8", errors="replace")
    )
    if path.endswith((".json", ".jsonld")):
        return lint_blocks([text])
    return lint_html(text)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="jsonld-lint", description="Lint JSON-LD structured data.")
    p.add_argument("--version", action="version", version=f"jsonld-lint {__version__}")
    p.add_argument("files", nargs="+", help="HTML/.json/.jsonld files, directories, or - for stdin")
    p.add_argument("--json", action="store_true", help="JSON output")
    p.add_argument("--strict", action="store_true", help="fail on warnings too")
    p.add_argument("--require-block", action="store_true", help="fail when a page has no JSON-LD")
    args = p.parse_args(argv)
    results: dict[str, Result] = {}
    files: list[str] = []
    for f in args.files:
        p_ = Path(f)
        if f != "-" and p_.is_dir():
            files += [
                str(x)
                for x in sorted(p_.rglob("*"))
                if x.suffix in (".html", ".htm", ".json", ".jsonld")
            ]
        else:
            files.append(f)
    for f in files:
        try:
            results[f] = _lint_path(f)
        except OSError as exc:
            print(f"jsonld-lint: {exc}", file=sys.stderr)
            return 2
    fail = False
    for r in results.values():
        if r.errors or (args.strict and r.warnings) or (args.require_block and r.blocks == 0):
            fail = True
    if args.json:
        print(json.dumps({f: r.as_dict() for f, r in results.items()}, indent=2))
    else:
        for f, r in results.items():
            print(f"{f}: {r.blocks} block(s), types: {', '.join(sorted(set(r.types))) or '-'}")
            for x in r.findings:
                print(f"  {x}")
            print(f"  {r.errors} error(s), {r.warnings} warning(s)")
    return 1 if fail else 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
