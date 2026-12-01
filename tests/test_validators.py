"""Validator tests.

The showcase passport (examples/showcase/course_passport.yaml) is the golden
fixture: it was hand-verified for cross-file consistency and must always pass
both validators cleanly. Mutation tests then break it in targeted ways and
assert that the specific check fires — so a regression in a check shows up as
a named failure, not a silent pass.
"""

import copy
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import check_passport  # noqa: E402
import check_alignment_gate  # noqa: E402

GOLDEN = ROOT / "examples" / "showcase" / "course_passport.yaml"


@pytest.fixture()
def passport():
    return yaml.safe_load(GOLDEN.read_text(encoding="utf-8"))


def passport_checks(p):
    findings = check_passport.schema_findings(p, check_passport.DEFAULT_SCHEMA)
    findings += check_passport.crossref_findings(p)
    return {f["check_id"] for f in findings}, findings


def gate_checks(p):
    findings, nev = check_alignment_gate.gate_findings(p)
    findings, _ = check_alignment_gate.suppress_dismissed(findings, p)
    return {f["check_id"] for f in findings}, findings, nev


# --- golden fixture ---------------------------------------------------------

def test_golden_passport_is_valid(passport):
    ids, findings = passport_checks(passport)
    assert not findings, f"golden fixture should be clean, got: {findings}"


def test_golden_passport_passes_gate(passport):
    ids, findings, _ = gate_checks(passport)
    blocks = [f for f in findings if f["severity"] == "BLOCK"]
    assert not blocks, f"golden fixture must have no BLOCK findings: {blocks}"


def test_cli_end_to_end():
    assert check_passport.main([str(GOLDEN)]) == 0
    assert check_alignment_gate.main([str(GOLDEN)]) == 0


# --- schema mutations -------------------------------------------------------

def test_schema_catches_bad_bloom_level(passport):
    p = copy.deepcopy(passport)
    p["learning_outcomes"][0]["bloom_level"] = "memorize"
    ids, _ = passport_checks(p)
    assert "SCHEMA" in ids


def test_schema_catches_bad_gate_status(passport):
    p = copy.deepcopy(passport)
    p["gates"]["alignment_gate"]["status"] = "skipped"
    ids, _ = passport_checks(p)
    assert "SCHEMA" in ids


def test_schema_catches_bad_id_pattern(passport):
    p = copy.deepcopy(passport)
    p["learning_outcomes"][0]["id"] = "OUTCOME-1"
    ids, _ = passport_checks(p)
    assert "SCHEMA" in ids


# --- cross-reference mutations ----------------------------------------------

def test_p4_mirror_break_fires(passport):
    p = copy.deepcopy(passport)
    # remove one side of the LO<->assessment mirror
    lo = p["learning_outcomes"][0]
    removed = lo["assessed_by"].pop()
    ids, findings = passport_checks(p)
    assert "P4" in ids
    assert any(removed in f["affected_ids"] for f in findings if f["check_id"] == "P4")


def test_p2_missing_assessment_ref_fires(passport):
    p = copy.deepcopy(passport)
    p["learning_outcomes"][0]["assessed_by"].append("A99")
    ids, _ = passport_checks(p)
    assert "P2" in ids


def test_p7_schedule_mirror_break_fires(passport):
    p = copy.deepcopy(passport)
    for w in p["schedule"]:
        if w.get("outcomes"):
            w["outcomes"].pop()
            break
    ids, _ = passport_checks(p)
    assert "P7" in ids


def test_p9_weight_sum_fires(passport):
    p = copy.deepcopy(passport)
    p["assessment_plan"][0]["weight"] += 5
    ids, _ = passport_checks(p)
    assert "P9" in ids


def test_p1_duplicate_id_fires(passport):
    p = copy.deepcopy(passport)
    p["assessment_plan"][1]["id"] = p["assessment_plan"][0]["id"]
    ids, _ = passport_checks(p)
    assert "P1" in ids


def test_p11_email_in_learner_profile_blocks(passport):
    p = copy.deepcopy(passport)
    p["learner_profile"]["prior_knowledge"] += " Contact li.wei@university.edu for details."
    ids, findings = passport_checks(p)
    assert "P11" in ids
    assert any(f["severity"] == "BLOCK" for f in findings if f["check_id"] == "P11")


def test_p11_student_id_in_cohort_evidence_blocks(passport):
    p = copy.deepcopy(passport)
    p["learner_profile"]["cohort_evidence"] = {"note": "student 20260417 scored lowest"}
    ids, _ = passport_checks(p)
    assert "P11" in ids


def test_golden_passport_has_term_calendar(passport):
    # the showcase fixture now exercises the new schema fields
    assert "term_calendar" in passport and passport["term_calendar"].get("start_date")


# --- alignment gate mutations -------------------------------------------------

def test_a1_unassessed_outcome_blocks(passport):
    p = copy.deepcopy(passport)
    p["learning_outcomes"][0]["assessed_by"] = []
    ids, findings, _ = gate_checks(p)
    assert "A1" in ids
    assert any(f["severity"] == "BLOCK" for f in findings if f["check_id"] == "A1")


def test_a2_untaught_outcome_blocks(passport):
    p = copy.deepcopy(passport)
    p["learning_outcomes"][2]["taught_in"] = []
    ids, _, _ = gate_checks(p)
    assert "A2" in ids


def test_a4_uncovered_week_warns(passport):
    p = copy.deepcopy(passport)
    for w in p["schedule"]:
        if w.get("outcomes"):
            w["outcomes"] = []
            w.pop("tag", None)
            break
    ids, _, _ = gate_checks(p)
    assert "A4" in ids


def test_a4_logistics_week_does_not_warn(passport):
    ids, _, _ = gate_checks(passport)
    assert "A4" not in ids  # golden has logistics-tagged empty weeks


def test_b1_banned_verb_warns(passport):
    p = copy.deepcopy(passport)
    p["learning_outcomes"][0]["statement"] = "Understand the basics of machine learning"
    ids, _, _ = gate_checks(p)
    assert "B1" in ids


def test_c1_weight_sum_blocks(passport):
    p = copy.deepcopy(passport)
    p["assessment_plan"][0]["weight"] = 90
    ids, findings, _ = gate_checks(p)
    assert "C1" in ids
    assert "C2" in ids  # 90 also exceeds the single-assessment cap


def test_c4_create_outcome_on_exam_only_warns(passport):
    p = copy.deepcopy(passport)
    create_lo = next(o for o in p["learning_outcomes"] if o["bloom_level"] == "create")
    exam_ids = [a["id"] for a in p["assessment_plan"] if a["type"] in ("exam", "quiz")]
    create_lo["assessed_by"] = exam_ids[:1]
    for a in p["assessment_plan"]:
        if a["id"] in exam_ids[:1]:
            if create_lo["id"] not in a["outcomes_assessed"]:
                a["outcomes_assessed"].append(create_lo["id"])
        elif create_lo["id"] in a["outcomes_assessed"]:
            a["outcomes_assessed"].remove(create_lo["id"])
    ids, _, _ = gate_checks(p)
    assert "C4" in ids


def test_d1_missing_workload_blocks(passport):
    p = copy.deepcopy(passport)
    p["workload_audit"]["estimated_hours_per_week"] = None
    ids, _, _ = gate_checks(p)
    assert "D1" in ids


def test_d2_overload_warns(passport):
    p = copy.deepcopy(passport)
    p["workload_audit"]["estimated_hours_per_week"] = 12.0
    ids, _, _ = gate_checks(p)
    assert "D2" in ids


def test_d3_deliverable_collision_warns(passport):
    p = copy.deepcopy(passport)
    # move the final exam due-week onto the project's final milestone week
    for w in p["schedule"]:
        if "A6" in (w.get("assessments_due") or []):
            w["assessments_due"].remove("A6")
    for w in p["schedule"]:
        if "A4" in (w.get("assessments_due") or []):
            w["assessments_due"].append("A6")
            break
    ids, _, _ = gate_checks(p)
    assert "D3" in ids


def test_dismissed_findings_are_suppressed(passport):
    p = copy.deepcopy(passport)
    # create a C2 violation, then dismiss exactly that finding
    p["assessment_plan"][3]["weight"] = 45
    p["assessment_plan"][0]["weight"] -= 15  # keep C1 quiet
    findings, _ = check_alignment_gate.gate_findings(p)
    c2 = next(f for f in findings if f["check_id"] == "C2")
    p["gates"]["alignment_gate"]["findings"].append({**c2, "dismissed": "professor accepted"})
    kept, _, _ = gate_checks(p)
    assert "C2" not in kept


def test_verdict_states():
    result = check_alignment_gate.run(str(GOLDEN))
    assert result["verdict"] in ("PASS", "PASS-WITH-WARNINGS")


# --- v1.3.0 additions: regional presets, alternative grading, PII, snapshots ---

SEMINAR = ROOT / "examples" / "showcase-seminar" / "course_passport.yaml"


def test_seminar_showcase_valid_and_passes_gate():
    assert check_passport.main([str(SEMINAR)]) == 0
    assert check_alignment_gate.main([str(SEMINAR)]) == 0


def test_empty_course_blocks_alignment_gate(passport):
    p = copy.deepcopy(passport)
    p["learning_outcomes"] = []
    p["assessment_plan"] = []
    p["schedule"] = []
    ids, findings, _ = gate_checks(p)
    assert "A1" in ids and "A2" in ids and "A3" in ids
    assert any(f["severity"] == "BLOCK" for f in findings)


def test_p11_int_student_id_and_cn_pii_and_artifact_blocked_date_exempt(passport):
    p1 = copy.deepcopy(passport)
    p1["learner_profile"]["cohort_evidence"] = [{"date": "20260417", "student_id": 20230101}]
    assert "P11" in passport_checks(p1)[0]

    p2 = copy.deepcopy(passport)
    p2["iteration_evidence"] = [{"date": "2026-05-01", "source": "evals", "summary": "姓名: 张三 学号 20230012"}]
    assert "P11" in passport_checks(p2)[0]

    p3 = copy.deepcopy(passport)
    p3["artifacts"].append({
        "path": "audit/student_01_report.md",
        "type": "other",
        "produced_by": "submission-auditor",
        "confirmed_by_professor": True,
    })
    assert "P11" in passport_checks(p3)[0]

    p4 = copy.deepcopy(passport)
    p4["learner_profile"]["cohort_evidence"] = [{"date": "20260417", "n_respondents": 52}]
    assert "P11" not in passport_checks(p4)[0]


def test_regional_preset_c2_caps(passport):
    def fires(preset, weight):
        p = copy.deepcopy(passport)
        p["course"]["region_preset"] = preset
        p["assessment_plan"][-1]["weight"] = weight
        p["assessment_plan"][0]["weight"] = max(0, 100 - weight - sum(a["weight"] for a in p["assessment_plan"][1:-1]))
        raw, _ = check_alignment_gate.gate_findings(p)
        return any(f["check_id"] == "C2" for f in raw)

    assert fires("US", 45)
    assert not fires("CN", 60)
    assert fires("CN", 75)
    assert not fires("EU-UK", 75)
    assert fires("EU-UK", 85)


def test_alternative_grading_specs_and_non_cognitive_domain(passport):
    p = copy.deepcopy(passport)
    p["policies"]["grading_model"] = "specs"
    for a in p["assessment_plan"]:
        a["weight"] = None
    p["learning_outcomes"][0]["domain"] = "affective"
    p["learning_outcomes"][0]["domain_level"] = "valuing"
    p["learning_outcomes"][0].pop("bloom_level", None)
    p["gates"]["alignment_gate"]["findings"] = []
    ids, findings = passport_checks(p)
    assert "SCHEMA" not in ids and "P9" not in ids, f"unexpected: {findings}"
    g_ids, _, _ = gate_checks(p)
    assert "C1" not in g_ids and "B2" not in g_ids


def test_b1_bilingual_leadin_and_cn_nested_verb(passport):
    p = copy.deepcopy(passport)
    p["learning_outcomes"][0]["statement"] = "Students will understand backpropagation"
    p["learning_outcomes"][1]["statement"] = "了解深度学习的基本概念"
    p["learning_outcomes"][2]["statement"] = "掌握反向传播原理，能够通过编写代码实现训练循环"
    raw, _ = check_alignment_gate.gate_findings(p)
    b1_ids = {aid for f in raw if f["check_id"] == "B1" for aid in f["affected_ids"]}
    assert "LO1" in b1_ids and "LO2" in b1_ids and "LO3" not in b1_ids


def test_per_item_weight_c3_and_milestones_d3(passport):
    p = copy.deepcopy(passport)
    # Give A1 (20% total) count=10, per_item_weight=2 so it counts as low-stakes for C3
    p["assessment_plan"][0]["weight"] = 20
    p["assessment_plan"][0]["count"] = 10
    p["assessment_plan"][0]["per_item_weight"] = 2
    # Give A4 milestones so W08 carries only 5% (below MAJOR_WEIGHT), not full 30%
    for a in p["assessment_plan"]:
        if a["id"] == "A4":
            a["milestones"] = [{"week": "W08", "weight": 5}, {"week": "W15", "weight": 25}]
    for w in p["schedule"]:
        if w["id"] == "W08":
            w["assessments_due"] = ["A3", "A4"]  # A3 is 20%, A4 milestone is 5% -> no D3 collision!
    raw, _ = check_alignment_gate.gate_findings(p)
    d3_w08 = [f for f in raw if f["check_id"] == "D3" and "W08" in f["affected_ids"]]
    assert not d3_w08


def test_resolved_suppression_and_d2_snapshot_drift(passport):
    p = copy.deepcopy(passport)
    p["workload_audit"]["estimated_hours_per_week"] = 11.2
    p["workload_audit"]["credit_hour_target"] = 9.0
    p["gates"]["alignment_gate"]["findings"] = [{
        "check_id": "D2", "severity": "WARN", "detail": "ok", "affected_ids": [],
        "resolved": True, "snapshot": {"ratio": 1.22},
    }]
    ids_small_drift, _, _ = gate_checks(p)
    assert "D2" not in ids_small_drift
    p["workload_audit"]["estimated_hours_per_week"] = 14.5  # ratio 1.61 -> drift > 0.15 -> re-raise!
    ids_big_drift, _, _ = gate_checks(p)
    assert "D2" in ids_big_drift


def test_a5_and_c3_not_evaluable_when_unscheduled(passport):
    p = copy.deepcopy(passport)
    for w in p["schedule"]:
        w["assessments_due"] = []
    _, _, nev = gate_checks(p)
    nev_ids = {f["check_id"] for f in nev}
    assert "C3" in nev_ids
    assert "A5" in nev_ids


def test_schema_accepts_iteration_evidence_and_dict_changes(passport):
    p = copy.deepcopy(passport)
    p["iteration_evidence"] = [{
        "date": "2026-05-15",
        "source_skill": "teaching-reflector",
        "summary": "62% of students asked for more worked examples on regularization",
        "evidence_ref": "eval_report.md",
    }]
    p["iteration_history"].append({
        "term": "2026-Fall",
        "changes": [{"change": "Add worked example to W06", "source_skill": "teaching-reflector", "evidence_ref": "eval_report.md"}],
    })
    ids, findings = passport_checks(p)
    assert "SCHEMA" not in ids, f"schema errors: {findings}"


def test_c3_series_10x2pct_does_not_false_positive_and_c3_snapshot_reraises(passport):
    p = copy.deepcopy(passport)
    # 10 weekly homeworks totaling 20% (2% each) + 80% final at W16 -> W2 is low-stakes, W16 is high-stakes!
    p["assessment_plan"] = [
        {"id": "A1", "type": "homework", "title": "10 Weekly HWs", "weight": 20, "count": 10, "per_item_weight": 2,
         "outcomes_assessed": ["LO1", "LO2"], "ai_resilience": "reviewed"},
        {"id": "A2", "type": "exam", "title": "Final Exam", "weight": 80,
         "outcomes_assessed": ["LO1", "LO2", "LO3", "LO4", "LO5", "LO6"], "ai_resilience": "reviewed"},
    ]
    for o in p["learning_outcomes"]:
        o["assessed_by"] = ["A1", "A2"] if o["id"] in ("LO1", "LO2") else ["A2"]
    for w in p["schedule"]:
        w["assessments_due"] = ["A1"] if w["id"] in ("W2", "W3") else (["A2"] if w["id"] == "W16" else [])
    raw, _ = check_alignment_gate.gate_findings(p)
    assert not any(f["check_id"] == "C3" for f in raw), f"unexpected C3 on low-stakes series: {raw}"

    # C3 snapshot drift: dismissed at W10, then high-stakes moved earlier to W4 -> must re-raise!
    p2 = copy.deepcopy(p)
    p2["assessment_plan"][0]["count"] = 1
    p2["assessment_plan"][0]["per_item_weight"] = 20  # now 20% single high-stakes at W4!
    for w in p2["schedule"]:
        w["assessments_due"] = ["A1"] if w["id"] == "W4" else (["A2"] if w["id"] == "W16" else [])
    p2["gates"]["alignment_gate"]["findings"] = [{
        "check_id": "C3", "severity": "WARN", "detail": "first high-stakes W10", "affected_ids": [],
        "dismissed": "ok for W10", "snapshot": {"first_high_week": 10, "first_low_week": None},
    }]
    ids2, _, _ = gate_checks(p2)
    assert "C3" in ids2


def test_block_finding_cannot_be_casually_dismissed_only_resolved(passport):
    p = copy.deepcopy(passport)
    p["learning_outcomes"][0]["assessed_by"] = []
    p["gates"]["alignment_gate"]["findings"] = [{
        "check_id": "A1", "severity": "BLOCK", "detail": "unassessed", "affected_ids": ["LO1"],
        "dismissed": "trying to bypass BLOCK",
    }]
    ids_dis, _, _ = gate_checks(p)
    assert "A1" in ids_dis
    p["gates"]["alignment_gate"]["findings"][0]["resolved"] = "3-round professor decision"
    ids_res, _, _ = gate_checks(p)
    assert "A1" not in ids_res


def test_p11_allows_dated_aggregate_artifact_and_catches_multi_number_and_student_feedback(passport):
    p_ok = copy.deepcopy(passport)
    p_ok["artifacts"].append({
        "path": "cohort/cohort_profile_20260901.md", "type": "other",
        "produced_by": "cohort-analyst", "confirmed_by_professor": True,
    })
    assert "P11" not in passport_checks(p_ok)[0]

    p_multi = copy.deepcopy(passport)
    p_multi["iteration_evidence"] = [{
        "date": "2026-05-01", "source_skill": "teaching-reflector",
        "summary": "date: 20260501 case ref 98765432",
    }]
    assert "P11" in passport_checks(p_multi)[0]

    p_fb = copy.deepcopy(passport)
    p_fb["artifacts"].append({
        "path": "student_feedback/alice.md", "type": "other",
        "produced_by": "student-mentor", "confirmed_by_professor": True,
    })
    assert "P11" in passport_checks(p_fb)[0]
