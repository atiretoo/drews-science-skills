"""Unified CLI entrypoint for drews-science-skills (`dss`)."""

from __future__ import annotations

import sys
from typing import Callable, Dict, Optional, Sequence

from drews_science_skills import (
    __version__,
    domain_skills,
    extract_comments,
    extract_model_narrative,
    symbols,
    verify_freeze,
)

SubcommandHandler = Callable[[Optional[Sequence[str]], Optional[str]], int]

SUBCOMMANDS: Dict[str, SubcommandHandler] = {
    "verify-freeze": verify_freeze.main,
    "extract-narrative": extract_model_narrative.main,
    "check-symbols": symbols.main_check,
    "export-symbols": symbols.main_export,
    "check-domain-skills": domain_skills.main,
    "extract-comments": extract_comments.main,
}


def _help_text() -> str:
    return (
        "usage: dss [-h] [--version] <command> ...\n\n"
        "Tools for reproducible mechanistic modeling under drews-science-skills.\n\n"
        "commands:\n"
        "  verify-freeze        Write and audit Mode 2 freeze manifests\n"
        "  extract-narrative    Extract boundary-function narratives (Standard 05)\n"
        "  check-symbols        Validate model_doc.yaml and check src/ state coverage\n"
        "  export-symbols       Generate or verify model_symbols.csv from model_doc.yaml\n"
        "  check-domain-skills  Verify or promote user-level domain skills\n"
        "  extract-comments     Extract comments/annotations from DOCX, PPTX, and PDF\n\n"
        "options:\n"
        "  -h, --help           Show this help message and exit\n"
        "  --version            Show program version and exit\n"
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        sys.stderr.write(_help_text())
        return 2
    head = args[0]
    if head in ("-h", "--help"):
        sys.stdout.write(_help_text())
        return 0
    if head in ("-V", "--version"):
        sys.stdout.write(f"dss {__version__}\n")
        return 0
    handler = SUBCOMMANDS.get(head)
    if handler is None:
        sys.stderr.write(f"error: unknown command {head!r}\n\n{_help_text()}")
        return 2
    return handler(args[1:], f"dss {head}")


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8")
    raise SystemExit(main())
