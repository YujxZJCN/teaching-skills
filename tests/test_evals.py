"""Executes the bilingual EN/ZH behavioral & contract regression suite (evals/)."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "evals"))

import run_evals  # noqa: E402


def test_bilingual_eval_suite_passes_all_cases():
    rc = run_evals.main([])
    assert rc == 0, "One or more bilingual behavioral/contract evals failed"
