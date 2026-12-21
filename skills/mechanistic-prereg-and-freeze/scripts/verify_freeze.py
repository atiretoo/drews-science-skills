# /// script
# requires-python = ">=3.9"
# dependencies = ["pyyaml"]
# ///
"""Thin PEP-723 shim delegating to drews_science_skills.verify_freeze."""

from __future__ import annotations

import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parents[3] / "src"
if _SRC.is_dir() and str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from drews_science_skills.verify_freeze import *  # noqa: E402, F403
from drews_science_skills.verify_freeze import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
