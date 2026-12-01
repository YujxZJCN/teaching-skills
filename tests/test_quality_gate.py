"""Executable Quality Gate (3.5) tests."""

import copy
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import check_quality_gate as qg  # noqa: E402

GOLDEN = ROOT / "examples" / "showcase" / "course_passport.yaml"


@pytest.fixture()
def passport():
    return yaml.safe_load(GOLDEN.read_text(encoding="utf-8"))


def checks(p, path=GOLDEN):
    f, _ = qg.gate_findings(p, path)
    f, _ = qg.suppress_dismissed(f, p)
    return {x["check_id"] for x in f}, f


def test_golden_has_no_block_findings(passport):
    ids, f = checks(passport)
    blocks = [x for x in f if x["severity"] == "BLOCK"]
    assert not blocks, f"golden fixture should pass Q1/Q2/T1: {blocks}"


def test_q1_empty_ai_policy_blocks(passport):
    p = copy.deepcopy(passport)
    p["policies"]["ai_use_policy"] = ""
    ids, _ = checks(p)
    assert "Q1" in ids


def test_q2_unreviewed_assessment_blocks(passport):
    p = copy.deepcopy(passport)
    p["assessment_plan"][0]["ai_resilience"] = "not_reviewed"
    ids, f = checks(p)
    assert "Q2" in ids
    assert any(x["severity"] == "BLOCK" for x in f if x["check_id"] == "Q2")


def test_verdict_is_pass_or_warn_on_golden():
    assert qg.run(str(GOLDEN))["verdict"] in ("PASS", "PASS-WITH-WARNINGS")


def test_cli_runs():
    assert qg.main([str(GOLDEN)]) == 0


def test_seminar_showcase_quality_gate_cli():
    seminar = ROOT / "examples" / "showcase-seminar" / "course_passport.yaml"
    assert qg.main([str(seminar)]) == 0


def test_q1_and_t1_bilingual_chinese_pass(passport, tmp_path):
    p = copy.deepcopy(passport)
    p["policies"]["ai_use_policy"] = "本课程实行分层AI政策：允许用于概念复习，必须披露代码辅助，禁止闭卷使用。"
    brief = tmp_path / "project_brief.md"
    brief.write_text("## 目的\n学习建模。\n## 任务\n完成实验。\n## 评分标准\n按量表打分。\n", encoding="utf-8")
    p["assessment_plan"][3]["artifact_ref"] = "project_brief.md"
    p["artifacts"] = []
    pp = tmp_path / "course_passport.yaml"
    pp.write_text(yaml.safe_dump(p, allow_unicode=True), encoding="utf-8")
    ids, _ = checks(p, pp)
    assert "Q1" not in ids and "T1" not in ids


def test_q4_negation_en_zh_not_flagged_but_affirmative_is(passport, tmp_path):
    p = copy.deepcopy(passport)
    p["artifacts"] = []
    pp = tmp_path / "course_passport.yaml"

    for safe_policy in (
        "This course does not use AI detectors such as GPTZero or Turnitin AI.",
        "本课程严禁使用任何AI检测工具（不使用GPTZero或Turnitin AI检测）。",
    ):
        p["policies"]["ai_use_policy"] = safe_policy
        pp.write_text(yaml.safe_dump(p, allow_unicode=True), encoding="utf-8")
        assert "Q4" not in checks(p, pp)[0]

    p["policies"]["ai_use_policy"] = "All submissions are verified with GPTZero AI detector."
    pp.write_text(yaml.safe_dump(p, allow_unicode=True), encoding="utf-8")
    assert "Q4" in checks(p, pp)[0]


def test_t4_snapshot_count_increase_reraises(passport, tmp_path):
    p = copy.deepcopy(passport)
    art = tmp_path / "lesson.md"
    art.write_text("[VERIFY: item 1]\n[VERIFY: item 2]\n", encoding="utf-8")
    p["artifacts"] = [{"path": "lesson.md", "type": "lesson_plan", "produced_by": "lesson-builder", "confirmed_by_professor": True}]
    p["gates"]["quality_gate"]["findings"] = [{
        "check_id": "T4", "severity": "WARN", "detail": "1 unresolved", "affected_ids": [],
        "dismissed": True, "snapshot": {"marker_count": 1},
    }]
    pp = tmp_path / "course_passport.yaml"
    pp.write_text(yaml.safe_dump(p, allow_unicode=True), encoding="utf-8")
    assert "T4" in checks(p, pp)[0]


def test_q4_clause_scoped_negation_does_not_mask_affirmative_detector_clause(passport, tmp_path):
    p = copy.deepcopy(passport)
    p["artifacts"] = []
    p["policies"]["ai_use_policy"] = "Students must not plagiarize; all essays will be scanned by Turnitin."
    pp = tmp_path / "course_passport.yaml"
    pp.write_text(yaml.safe_dump(p, allow_unicode=True), encoding="utf-8")
    assert "Q4" in checks(p, pp)[0]


def test_quality_gate_block_cannot_be_casually_dismissed(passport, tmp_path):
    p = copy.deepcopy(passport)
    p["policies"]["ai_use_policy"] = ""
    p["gates"]["quality_gate"]["findings"] = [{
        "check_id": "Q1", "severity": "BLOCK", "detail": "empty", "affected_ids": [],
        "dismissed": "skip me",
    }]
    pp = tmp_path / "course_passport.yaml"
    pp.write_text(yaml.safe_dump(p, allow_unicode=True), encoding="utf-8")
    assert "Q1" in checks(p, pp)[0]
