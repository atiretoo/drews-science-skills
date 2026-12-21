"""Tests for skills/model-documentation-and-diagram-atlas/scripts/extract_model_narrative.py."""

from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "skills" / "model-documentation-and-diagram-atlas" / "scripts" / "extract_model_narrative.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("extract_model_narrative", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


extractor = _load_module()
ExtractionError = extractor.ExtractionError

PY_SOURCE = '''
"""Example model boundary functions."""


def rhs_compartments(t, x, u):
    """Two-compartment right-hand side.

    model_role: ode_rhs

    Model Narrative:
        dx_1/dt = u_1 - k_1 * x_1   [mg/d]
        dx_2/dt = k_1 * x_1 - k_2 * x_2   [mg/d]

    Args:
        t: time [d].
    """
    return None


def meal_schedule(t):
    """Piecewise-constant meal input u_1 [mg/d], zero between meal windows.

    model_role: driver
    """
    return 0.0


class Kernel:
    """Holder for the step kernel."""

    def step(self, state, rng):
        """One-step transition of the discrete-time model.

        model_role: step_kernel
        Narrative:
            Draws the environmental noise first, then the demographic noise.
        """
        return state


def helper_clamp(x):
    """Clamp x to a non-negative value (utility)."""
    return max(x, 0.0)


def empty_doc(t):
    """   """
    return t


def only_tag(t):
    """
    model_role: driver
    """
    return t


def no_doc(t):
    return t
'''

R_SOURCE = """\
#' Two-compartment right-hand side
#'
#' Computes the two derivatives.
#' @section Model Narrative:
#' dx_1/dt = u_1 - k_1 x_1 [mg/d]
#' dx_2/dt = k_1 x_1 - k_2 x_2 [mg/d]
#' @modelRole ode_rhs
#' @param t time [d]
#' @export
rhs_compartments <- function(t, state, params) {
  NULL
}

#' Meal schedule driver
#'
#' Produces the piecewise-constant meal input in mg/d.
#' @param t time [d]
#' @return numeric vector
#' @modelRole driver
meal_schedule = function(t) {
  0
}

#' @modelRole driver
empty_driver <- function(t) 0

plain_helper <- function(x) x
"""


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(text).lstrip("\n"), encoding="utf-8")
    return path


@pytest.fixture
def project(tmp_path: Path) -> Path:
    write(tmp_path, "src/rhs.py", PY_SOURCE)
    write(tmp_path, "R/model.R", R_SOURCE)
    return tmp_path


def run_cli(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=str(cwd) if cwd is not None else None,
        check=False,
    )


def write_model_doc(root: Path, submodels: list) -> Path:
    return write(root, "model_doc.yaml", yaml.safe_dump({"model_id": "example", "submodels": submodels}))


# ---------------------------------------------------------------- code refs and roles


@pytest.mark.parametrize(
    "code_ref, expected",
    [
        ("src/a.py::fn", ("src/a.py", "fn")),
        ("src/a.py#fn", ("src/a.py", "fn")),
        ("R/model.R::meal_schedule", ("R/model.R", "meal_schedule")),
        ("R/model.R#meal_schedule", ("R/model.R", "meal_schedule")),
        ("src/a.py::Kernel.step", ("src/a.py", "Kernel.step")),
    ],
)
def test_split_code_ref_accepts_both_separators(code_ref, expected):
    assert extractor.split_code_ref(code_ref) == expected


@pytest.mark.parametrize("code_ref", ["src/a.py", "src/a.py::", "::fn", ""])
def test_split_code_ref_rejects_malformed(code_ref):
    with pytest.raises(ExtractionError, match="must be"):
        extractor.split_code_ref(code_ref)


@pytest.mark.parametrize("role", ["helper", "utility"])
def test_helper_and_utility_roles_are_rejected(role):
    with pytest.raises(ExtractionError, match="rejected"):
        extractor.validate_role(role)


@pytest.mark.parametrize("role", ["wrapper", "Driver", "numerical_guard"])
def test_unknown_roles_are_rejected(role):
    with pytest.raises(ExtractionError, match="unknown boundary role"):
        extractor.validate_role(role)


@pytest.mark.parametrize("role", [None, "", "   ", 3])
def test_missing_role_is_rejected(role):
    with pytest.raises(ExtractionError, match="missing"):
        extractor.validate_role(role)


@pytest.mark.parametrize("role", ["driver", "ode_rhs", "step_kernel"])
def test_allowed_roles_are_accepted(role):
    assert extractor.validate_role(role) == role


def test_absolute_code_ref_is_rejected(project: Path):
    absolute = str(project / "src" / "rhs.py") + "::meal_schedule"
    with pytest.raises(ExtractionError, match="repo-relative"):
        extractor.resolve_ref(project, None, absolute, "driver")


def test_helper_role_declared_in_resolve_is_rejected(project: Path):
    with pytest.raises(ExtractionError, match="rejected"):
        extractor.resolve_ref(project, None, "src/rhs.py::meal_schedule", "helper")


def test_role_tag_mismatch_is_rejected(project: Path):
    with pytest.raises(ExtractionError, match="does not match"):
        extractor.resolve_ref(project, None, "src/rhs.py::meal_schedule", "ode_rhs")


def test_python_role_tag_helper_is_rejected(tmp_path: Path):
    write(
        tmp_path,
        "src/x.py",
        '''
        def fn(t):
            """Summary.

            model_role: helper
            """
            return t
        ''',
    )
    with pytest.raises(ExtractionError, match="rejected"):
        extractor.resolve_ref(tmp_path, None, "src/x.py::fn", "driver")


def test_missing_role_everywhere_is_rejected(tmp_path: Path):
    write(tmp_path, "src/x.py", '"""doc"""\n\ndef fn(t):\n    """Narrative without any role tag."""\n    return t\n')
    with pytest.raises(ExtractionError, match="no boundary role"):
        extractor.resolve_ref(tmp_path, None, "src/x.py::fn", None)


# ---------------------------------------------------------------- Python ast extraction


def test_python_marked_section_is_extracted(project: Path):
    narrative = extractor.resolve_ref(project, "sm-rhs", "src/rhs.py::rhs_compartments", "ode_rhs")
    assert narrative.id == "sm-rhs"
    assert narrative.boundary_role == "ode_rhs"
    assert narrative.narrative_source == "docstring-section:Model Narrative"
    assert "dx_1/dt = u_1 - k_1 * x_1" in narrative.narrative
    assert "dx_2/dt" in narrative.narrative
    assert "Args" not in narrative.narrative
    assert "model_role" not in narrative.narrative
    assert "Two-compartment" not in narrative.narrative
    assert narrative.signature == "def rhs_compartments(t, x, u)"


def test_python_location_records_line_range(project: Path):
    narrative = extractor.resolve_ref(project, None, "src/rhs.py::rhs_compartments", "ode_rhs")
    assert re.fullmatch(r"src/rhs\.py:\d+-\d+", narrative.location)
    start, end = (int(part) for part in narrative.location.split(":")[1].split("-"))
    assert 0 < start < end


def test_python_full_docstring_used_when_no_section(project: Path):
    narrative = extractor.resolve_ref(project, "sm-forcing", "src/rhs.py::meal_schedule", "driver")
    assert narrative.narrative_source == "docstring"
    assert narrative.narrative == "Piecewise-constant meal input u_1 [mg/d], zero between meal windows."
    assert "model_role" not in narrative.narrative


def test_python_method_with_narrative_header(project: Path):
    narrative = extractor.resolve_ref(project, None, "src/rhs.py::Kernel.step", "step_kernel")
    assert narrative.narrative_source == "docstring-section:Narrative"
    assert narrative.narrative == "Draws the environmental noise first, then the demographic noise."
    assert narrative.signature == "def step(self, state, rng)"


def test_python_extraction_does_not_execute_module(tmp_path: Path):
    write(
        tmp_path,
        "src/side_effects.py",
        '''
        import package_that_does_not_exist_anywhere  # would fail on import
        raise SystemExit(99)  # would stop execution if the module ran

        def drive(t):
            """Piecewise input u_1 [mg/d].

            model_role: driver
            """
            return t
        ''',
    )
    narrative = extractor.resolve_ref(tmp_path, None, "src/side_effects.py::drive", "driver")
    assert narrative.narrative == "Piecewise input u_1 [mg/d]."


def test_python_missing_function_fails(project: Path):
    with pytest.raises(ExtractionError, match="not found"):
        extractor.resolve_ref(project, None, "src/rhs.py::does_not_exist", "ode_rhs")


def test_python_missing_file_fails(project: Path):
    with pytest.raises(ExtractionError, match="source file not found"):
        extractor.resolve_ref(project, None, "src/absent.py::fn", "driver")


@pytest.mark.parametrize("symbol", ["empty_doc", "no_doc"])
def test_python_empty_or_missing_docstring_fails(project: Path, symbol):
    with pytest.raises(ExtractionError, match="empty or missing docstring"):
        extractor.resolve_ref(project, None, f"src/rhs.py::{symbol}", "driver")


def test_python_docstring_with_only_role_tag_fails(project: Path):
    with pytest.raises(ExtractionError, match="narrative is empty"):
        extractor.resolve_ref(project, None, "src/rhs.py::only_tag", "driver")


def test_python_duplicate_definitions_are_ambiguous(tmp_path: Path):
    write(
        tmp_path,
        "src/dup.py",
        '''
        def fn(t):
            """First.

            model_role: driver
            """

        def fn(t):
            """Second.

            model_role: driver
            """
        ''',
    )
    with pytest.raises(ExtractionError, match="ambiguous"):
        extractor.resolve_ref(tmp_path, None, "src/dup.py::fn", "driver")


# ---------------------------------------------------------------- R roxygen2 extraction


def test_r_marked_section_is_extracted(project: Path):
    narrative = extractor.resolve_ref(project, "sm-r-rhs", "R/model.R::rhs_compartments", "ode_rhs")
    assert narrative.narrative_source == "roxygen-section"
    assert narrative.narrative == "dx_1/dt = u_1 - k_1 x_1 [mg/d]\ndx_2/dt = k_1 x_1 - k_2 x_2 [mg/d]"
    assert "Computes" not in narrative.narrative
    assert "@" not in narrative.narrative
    assert narrative.signature == "rhs_compartments <- function(t, state, params)"


def test_r_standard_block_is_cleaned_and_assignment_form_works(project: Path):
    narrative = extractor.resolve_ref(project, "sm-r-forcing", "R/model.R#meal_schedule", "driver")
    assert narrative.narrative_source == "roxygen-body"
    assert narrative.narrative == "Meal schedule driver\n\nProduces the piecewise-constant meal input in mg/d."
    assert "@param" not in narrative.narrative
    assert "@return" not in narrative.narrative
    assert narrative.signature == "meal_schedule = function(t)"
    assert re.fullmatch(r"R/model\.R:\d+", narrative.location)


def test_r_model_narrative_tag_form(tmp_path: Path):
    write(
        tmp_path,
        "R/tag.R",
        """\
        #' Summary line.
        #' @model-narrative
        #' Step kernel draws the noise, then updates the state.
        #' @modelRole step_kernel
        kernel <- function(state) state
        """,
    )
    narrative = extractor.resolve_ref(tmp_path, None, "R/tag.R::kernel", "step_kernel")
    assert narrative.narrative_source == "roxygen-tag"
    assert narrative.narrative == "Step kernel draws the noise, then updates the state."


def test_r_missing_roxygen_block_fails(project: Path):
    with pytest.raises(ExtractionError, match="no roxygen2 block"):
        extractor.resolve_ref(project, None, "R/model.R::plain_helper", "driver")


def test_r_empty_roxygen_fails(project: Path):
    with pytest.raises(ExtractionError, match="narrative is empty"):
        extractor.resolve_ref(project, None, "R/model.R::empty_driver", "driver")


def test_r_missing_function_fails(project: Path):
    with pytest.raises(ExtractionError, match="not found"):
        extractor.resolve_ref(project, None, "R/model.R::absent", "driver")


def test_r_role_mismatch_fails(project: Path):
    with pytest.raises(ExtractionError, match="does not match"):
        extractor.resolve_ref(project, None, "R/model.R::meal_schedule", "ode_rhs")


def test_r_helper_tag_is_rejected(tmp_path: Path):
    write(tmp_path, "R/h.R", "#' Numerical guard.\n#' @modelRole helper\nguard <- function(x) x\n")
    with pytest.raises(ExtractionError, match="rejected"):
        extractor.resolve_ref(tmp_path, None, "R/h.R::guard", None)


def test_unsupported_source_type_fails(tmp_path: Path):
    write(tmp_path, "src/model.jl", "function f(t) end\n")
    with pytest.raises(ExtractionError, match="unsupported source file"):
        extractor.resolve_ref(tmp_path, None, "src/model.jl::f", "driver")


# ---------------------------------------------------------------- model_doc.yaml batch extraction


def test_model_doc_batch_supports_both_separators_and_mapping(project: Path):
    model_doc = write_model_doc(
        project,
        [
            {"id": "sm-rhs", "boundary_role": "ode_rhs", "code_ref": "src/rhs.py::rhs_compartments",
             "extract_narrative": True},
            {"id": "sm-forcing", "boundary_role": "driver", "code_ref": "src/rhs.py#meal_schedule",
             "extract_narrative": True},
            {"id": "sm-r-forcing", "boundary_role": "driver",
             "code_ref": {"path": "R/model.R", "symbol": "meal_schedule"}, "extract_narrative": True},
            {"id": "sm-r-rhs", "boundary_role": "ode_rhs", "code_ref": "R/model.R::rhs_compartments",
             "extract_narrative": False},
        ],
    )
    proc = run_cli("--model-doc", str(model_doc))
    assert proc.returncode == 0, proc.stderr
    blocks = json.loads(proc.stdout)
    assert [block["id"] for block in blocks] == ["sm-rhs", "sm-forcing", "sm-r-forcing"]
    assert blocks[0]["code_ref"] == "src/rhs.py::rhs_compartments"
    assert blocks[1]["code_ref"] == "src/rhs.py#meal_schedule"
    assert blocks[2]["code_ref"] == "R/model.R::meal_schedule"
    assert [block["boundary_role"] for block in blocks] == ["ode_rhs", "driver", "driver"]
    for block in blocks:
        assert block["narrative"].strip()


def test_model_doc_output_has_no_absolute_paths(project: Path):
    model_doc = write_model_doc(
        project,
        [{"id": "sm-forcing", "boundary_role": "driver", "code_ref": "src/rhs.py#meal_schedule",
          "extract_narrative": True}],
    )
    proc = run_cli("--model-doc", str(model_doc))
    assert proc.returncode == 0, proc.stderr
    assert str(project) not in proc.stdout


def test_model_doc_helper_role_fails_with_exit_1(project: Path):
    model_doc = write_model_doc(
        project,
        [{"id": "sm-util", "boundary_role": "helper", "code_ref": "src/rhs.py::helper_clamp",
          "extract_narrative": True}],
    )
    proc = run_cli("--model-doc", str(model_doc))
    assert proc.returncode == 1
    assert proc.stdout == ""
    assert "rejected" in proc.stderr


def test_model_doc_unknown_role_fails(project: Path):
    model_doc = write_model_doc(
        project,
        [{"id": "sm-x", "boundary_role": "wrapper", "code_ref": "src/rhs.py::meal_schedule",
          "extract_narrative": True}],
    )
    proc = run_cli("--model-doc", str(model_doc))
    assert proc.returncode == 1
    assert "unknown boundary role" in proc.stderr


def test_model_doc_missing_function_fails(project: Path):
    model_doc = write_model_doc(
        project,
        [{"id": "sm-gone", "boundary_role": "driver", "code_ref": "src/rhs.py::not_there",
          "extract_narrative": True}],
    )
    proc = run_cli("--model-doc", str(model_doc))
    assert proc.returncode == 1
    assert "not found" in proc.stderr


def test_model_doc_without_submodels_list_fails(tmp_path: Path):
    model_doc = write(tmp_path, "model_doc.yaml", "model_id: example\n")
    proc = run_cli("--model-doc", str(model_doc))
    assert proc.returncode == 1
    assert "'submodels' must be a list" in proc.stderr


def test_model_doc_with_no_extractable_entries_fails(project: Path):
    model_doc = write_model_doc(
        project,
        [{"id": "sm-off", "boundary_role": "driver", "code_ref": "src/rhs.py::meal_schedule",
          "extract_narrative": False}],
    )
    proc = run_cli("--model-doc", str(model_doc))
    assert proc.returncode == 1
    assert "extract_narrative: true" in proc.stderr


def test_collect_outcomes_reports_each_failure_without_stopping(project: Path):
    submodels = [
        {"id": "ok", "boundary_role": "driver", "code_ref": "src/rhs.py::meal_schedule", "extract_narrative": True},
        {"id": "bad", "boundary_role": "utility", "code_ref": "src/rhs.py::helper_clamp", "extract_narrative": True},
        {"id": "empty", "boundary_role": "driver", "code_ref": "src/rhs.py::empty_doc", "extract_narrative": True},
    ]
    outcomes = extractor.collect_outcomes(submodels, project, extract_only=True)
    assert [outcome.id for outcome in outcomes] == ["ok", "bad", "empty"]
    assert [outcome.ok for outcome in outcomes] == [True, False, False]
    assert "rejected" in outcomes[1].error
    assert "empty or missing docstring" in outcomes[2].error


# ---------------------------------------------------------------- --check and CLI behaviour


def test_check_mode_passes_when_all_resolve(project: Path):
    model_doc = write_model_doc(
        project,
        [
            {"id": "sm-rhs", "boundary_role": "ode_rhs", "code_ref": "src/rhs.py::rhs_compartments",
             "extract_narrative": True},
            {"id": "sm-r", "boundary_role": "driver", "code_ref": "R/model.R#meal_schedule",
             "extract_narrative": False},
        ],
    )
    proc = run_cli("--model-doc", str(model_doc), "--check", "--format", "md")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "PASS  sm-rhs" in proc.stdout
    assert "PASS  sm-r" in proc.stdout
    assert "2/2 boundary functions resolved" in proc.stdout


def test_check_mode_fails_and_reports_every_failure(project: Path):
    model_doc = write_model_doc(
        project,
        [
            {"id": "good", "boundary_role": "driver", "code_ref": "src/rhs.py::meal_schedule",
             "extract_narrative": True},
            {"id": "gone", "boundary_role": "driver", "code_ref": "src/rhs.py::nope", "extract_narrative": True},
            {"id": "empty", "boundary_role": "driver", "code_ref": "src/rhs.py::empty_doc",
             "extract_narrative": False},
        ],
    )
    proc = run_cli("--model-doc", str(model_doc), "--check", "--format", "json")
    assert proc.returncode == 1
    rows = json.loads(proc.stdout)
    statuses = {row["id"]: row["status"] for row in rows}
    assert statuses == {"good": "pass", "gone": "fail", "empty": "fail"}


def test_check_mode_fails_on_empty_submodel_list(project: Path):
    model_doc = write_model_doc(project, [])
    proc = run_cli("--model-doc", str(model_doc), "--check")
    assert proc.returncode == 1
    assert "declares no submodels" in proc.stderr


def test_ref_cli_json_and_md_outputs(project: Path):
    proc = run_cli("--ref", "src/rhs.py::meal_schedule", "--role", "driver", cwd=project)
    assert proc.returncode == 0, proc.stderr
    rows = json.loads(proc.stdout)
    assert rows[0]["id"] == "meal_schedule"
    assert rows[0]["boundary_role"] == "driver"
    assert rows[0]["code_ref"] == "src/rhs.py::meal_schedule"
    assert str(project) not in proc.stdout

    md = run_cli("--ref", "R/model.R#meal_schedule", "--format", "md", cwd=project)
    assert md.returncode == 0, md.stderr
    assert "### meal_schedule (driver)" in md.stdout


def test_ref_cli_without_role_on_untagged_function_fails(tmp_path: Path):
    write(tmp_path, "src/x.py", '"""doc"""\n\ndef fn(t):\n    """Narrative without any role tag."""\n    return t\n')
    proc = run_cli("--ref", "src/x.py::fn", cwd=tmp_path)
    assert proc.returncode == 1
    assert "no boundary role" in proc.stderr


def test_role_flag_with_model_doc_is_usage_error(project: Path):
    model_doc = write_model_doc(project, [])
    proc = run_cli("--model-doc", str(model_doc), "--role", "driver")
    assert proc.returncode == 2


def test_source_argument_is_required():
    proc = run_cli()
    assert proc.returncode == 2


def test_script_declares_pep723_metadata_and_py39_compatibility():
    text = SCRIPT.read_text(encoding="utf-8")
    header = text.splitlines()[:5]
    assert header[0] == "# /// script"
    assert '# requires-python = ">=3.9"' in header
    assert '# dependencies = ["pyyaml"]' in header
    assert "from __future__ import annotations" in text
    assert "# ///" in header


# ---------------------------------------------------------------- AC-05.6 in-function role tag enforcement


def test_untagged_python_function_rejected_by_default_and_allowed_with_opt_out(tmp_path: Path):
    write(
        tmp_path,
        "src/untagged.py",
        '''
        def drive(t):
            """Untagged third-party driver schedule."""
            return t
        ''',
    )
    with pytest.raises(ExtractionError, match="missing required in-function role tag"):
        extractor.resolve_ref(tmp_path, None, "src/untagged.py::drive", "driver")

    narrative = extractor.resolve_ref(
        tmp_path, None, "src/untagged.py::drive", "driver", allow_untagged=True
    )
    assert narrative.boundary_role == "driver"
    assert narrative.narrative == "Untagged third-party driver schedule."

    proc_fail = run_cli("--ref", "src/untagged.py::drive", "--role", "driver", cwd=tmp_path)
    assert proc_fail.returncode == 1
    assert "missing required in-function role tag" in proc_fail.stderr

    proc_ok = run_cli("--ref", "src/untagged.py::drive", "--role", "driver", "--allow-untagged", cwd=tmp_path)
    assert proc_ok.returncode == 0, proc_ok.stderr
    rows = json.loads(proc_ok.stdout)
    assert rows[0]["boundary_role"] == "driver"


def test_untagged_r_function_rejected_by_default_and_allowed_with_opt_out(tmp_path: Path):
    write(
        tmp_path,
        "R/untagged.R",
        """\
        #' Third-party ODE right-hand side.
        #' @param t time [d]
        rhs <- function(t, state) {
          state
        }
        """,
    )
    model_doc = write_model_doc(
        tmp_path,
        [{"id": "sm-r", "boundary_role": "ode_rhs", "code_ref": "R/untagged.R#rhs", "extract_narrative": True}],
    )

    proc_fail = run_cli("--model-doc", str(model_doc))
    assert proc_fail.returncode == 1
    assert "missing required in-function role tag" in proc_fail.stderr

    proc_ok = run_cli("--model-doc", str(model_doc), "--allow-untagged")
    assert proc_ok.returncode == 0, proc_ok.stderr
    rows = json.loads(proc_ok.stdout)
    assert rows[0]["id"] == "sm-r"
    assert rows[0]["boundary_role"] == "ode_rhs"
    assert "Third-party ODE right-hand side." in rows[0]["narrative"]


def test_allow_untagged_still_rejects_helper_roles_and_mismatched_tags(tmp_path: Path):
    write(
        tmp_path,
        "src/x.py",
        '''
        def drive(t):
            """Driver docstring.

            model_role: driver
            """
            return t

        def guard(x):
            """Utility guard."""
            return x
        ''',
    )
    with pytest.raises(ExtractionError, match="does not match"):
        extractor.resolve_ref(tmp_path, None, "src/x.py::drive", "ode_rhs", allow_untagged=True)
    with pytest.raises(ExtractionError, match="rejected"):
        extractor.resolve_ref(tmp_path, None, "src/x.py::guard", "helper", allow_untagged=True)
