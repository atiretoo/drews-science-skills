# /// script
# requires-python = ">=3.9"
# dependencies = ["pyyaml"]
# ///
"""Thin PEP-723 shim delegating to drews_science_skills.extract_model_narrative."""

from __future__ import annotations

import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parents[3] / "src"
if _SRC.is_dir() and str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from drews_science_skills.extract_model_narrative import *  # noqa: E402, F403
from drews_science_skills.extract_model_narrative import main  # noqa: E402

if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8")
    raise SystemExit(main())
