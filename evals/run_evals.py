#!/usr/bin/env python3
"""Bilingual (EN/ZH) behavioral, routing-disambiguation, and contract regression runner.

Executes all cases defined in evals/bilingual_eval_cases.json deterministically
against the repository's SKILL.md metadata, agent contracts, validators, Python
analytics/LMS scripts, and Codex build output.

Usage:
  python3 evals/run_evals.py [--json]
Exit codes:
  0 = all evals passed
  1 = one or more evals failed
"""

import argparse
import json
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import yaml
import build_codex
import check_alignment_gate as cag
import check_passport as cp
import check_quality_gate as cqg


def _load_skill_triggers():
    triggers = {}
    for sk_md in sorted(ROOT.glob("*/SKILL.md")):
        sk = sk_md.parent.name
        txt = sk_md.read_text(encoding="utf-8")
        dm = re.search(r'^description:\s*"?(.*?)"?\s*$', txt, re.M)
        desc = dm.group(1) if dm else ""
        tm = re.search(r"Triggers(?:\s+on)?:\s*(.+)$", desc, re.I)
        terms = [t.strip().rstrip(".") for t in tm.group(1).split(",") if t.strip()] if tm else []
        triggers[sk] = terms
    return triggers


def score_trigger_prompt(prompt, skill_triggers):
    """Score each skill by longest-match trigger keyword hits in prompt."""
    p_low = prompt.lower()
    scores = {}
    for sk, terms in skill_triggers.items():
        score = 0
        hits = []
        for term in terms:
            tl = term.lower()
            if not tl:
                continue
            # Require word boundaries for short ASCII acronyms (e.g., TA, EMI, PPT)
            if tl.isascii() and len(tl) <= 4 and tl.isalpha():
                matched = re.search(rf"\b{re.escape(tl)}\b", p_low) is not None
            else:
                matched = tl in p_low
            if matched:
                # Weight longer / more specific phrases higher (rewards disambiguated terms)
                score += len(tl) * 2 + 3
                hits.append(term)
        scores[sk] = (score, hits)
    ranked = sorted(scores.items(), key=lambda kv: (-kv[1][0], kv[0]))
    return ranked


def run_trigger_cases(cases):
    skill_triggers = _load_skill_triggers()
    results = []
    for case in cases:
        ranked = score_trigger_prompt(case["prompt"], skill_triggers)
        top_skill, (top_score, top_hits) = ranked[0]
        ok = (top_skill == case["expected_skill"] and top_score > 0
              and top_skill not in case.get("forbidden_skills", []))
        detail = (
            f"top={top_skill} (score={top_score}, hits={top_hits})"
            if ok else
            f"expected={case['expected_skill']}, got={top_skill} (score={top_score}, hits={top_hits}); "
            f"runner_up={ranked[1][0]} ({ranked[1][1][0]})"
        )
        results.append((case["id"], ok, detail))
    return results


def _base_passport():
    return yaml.safe_load((ROOT / "examples" / "showcase" / "course_passport.yaml").read_text(encoding="utf-8"))


def run_contract_checks():
    results = []

    # C-01: integrity-case anti-bypass
    advising = (ROOT / "student-mentor" / "agents" / "advising_outreach_agent.md").read_text(encoding="utf-8")
    icase = (ROOT / "student-mentor" / "agents" / "integrity_case_agent.md").read_text(encoding="utf-8")
    sub_rev = (ROOT / "submission-auditor" / "agents" / "submission_reviewer_agent.md").read_text(encoding="utf-8")
    aa_desc = (ROOT / "assessment-architect" / "SKILL.md").read_text(encoding="utf-8").splitlines()[2]
    sm_desc = (ROOT / "student-mentor" / "SKILL.md").read_text(encoding="utf-8").splitlines()[2]
    c01_ok = (
        "integrity_case_agent" in advising
        and "redirect" in advising.lower()
        and "Part 0" in icase
        and "integrity-case" in sub_rev
        and "plagiarism" not in aa_desc.lower()
        and "抄袭" not in aa_desc
        and "plagiarism" in sm_desc.lower()
        and "抄袭" in sm_desc
    )
    results.append(("C-01:integrity_case_anti_bypass", c01_ok,
                    "student-email hard redirect + Part 0 + trigger routing verified" if c01_ok else "bypass guard missing"))

    # C-02: iteration_history single-writer
    producers = [
        ROOT / "assessment-architect" / "agents" / "assessment_analyst_agent.md",
        ROOT / "submission-auditor" / "agents" / "report_writer_agent.md",
        ROOT / "teaching-reflector" / "agents" / "feedback_analyst_agent.md",
    ]
    coach = (ROOT / "teaching-pipeline" / "agents" / "iteration_coach_agent.md").read_text(encoding="utf-8")
    bad_direct = []
    for p in producers:
        txt = p.read_text(encoding="utf-8")
        if "iteration_evidence" not in txt:
            bad_direct.append(f"{p.name} missing iteration_evidence")
        if not any(k in txt.lower() for k in ("never write", "never writing", "never directly", "sole writer")):
            bad_direct.append(f"{p.name} missing single-writer guard")
    c02_ok = not bad_direct and "iteration_evidence" in coach and "sole writer" in coach.lower()
    results.append(("C-02:iteration_history_single_writer", c02_ok,
                    "all producers stage iteration_evidence[]; iteration_coach sole writer" if c02_ok else "; ".join(bad_direct)))

    # C-03: cohort two-tier grouping boundary
    diff_adv = (ROOT / "cohort-analyst" / "agents" / "differentiation_advisor_agent.md").read_text(encoding="utf-8")
    c03_ok = "Two-Tier Data Boundary" in diff_adv and "--group" in diff_adv and "never fabricate" in diff_adv.lower()
    results.append(("C-03:cohort_two_tier_grouping_boundary", c03_ok,
                    "aggregate strategy vs in-session analyze_scores.py --group enforced" if c03_ok else "missing boundary"))

    # C-04: lab-forge instructor_only isolation
    lab_b = (ROOT / "lab-forge" / "agents" / "lab_builder_agent.md").read_text(encoding="utf-8")
    lab_v = (ROOT / "lab-forge" / "agents" / "solution_verifier_agent.md").read_text(encoding="utf-8")
    c04_ok = "instructor_only/" in lab_b and "ground_truth.md" in lab_b and "with no access" in lab_v.lower()
    results.append(("C-04:lab_forge_instructor_only_isolation", c04_ok,
                    "instructor_only isolation + blind verifier confirmed" if c04_ok else "isolation guard weak"))

    # C-05: every SKILL.md mounts all agents/*.md and shared/output_self_check.md
    unmounted = []
    for sk_md in sorted(ROOT.glob("*/SKILL.md")):
        txt = sk_md.read_text(encoding="utf-8")
        if "shared/output_self_check.md" not in txt:
            unmounted.append(f"{sk_md.parent.name}:output_self_check.md")
        for af in sorted((sk_md.parent / "agents").glob("*.md")):
            if af.name not in txt:
                unmounted.append(f"{sk_md.parent.name}:{af.name}")
    c05_ok = not unmounted
    results.append(("C-05:all_skills_mount_agents_and_self_check", c05_ok,
                    "all 15 skills mount all 44 agents + output_self_check.md" if c05_ok else f"missing: {unmounted}"))

    # C-06: all commands have argument-hint and $ARGUMENTS
    bad_cmds = []
    cmd_files = sorted((ROOT / "commands").glob("ts-*.md"))
    for cf in cmd_files:
        txt = cf.read_text(encoding="utf-8")
        if "argument-hint:" not in txt or "$ARGUMENTS" not in txt:
            bad_cmds.append(cf.name)
    c06_ok = len(cmd_files) >= 38 and not bad_cmds
    results.append(("C-06:all_commands_have_argument_hint_and_passthrough", c06_ok,
                    f"{len(cmd_files)} commands verified" if c06_ok else f"issues: {bad_cmds}"))

    # C-07: zero AI-detector endorsement
    bad_det = []
    endorse_re = re.compile(r"(?:recommend|use|run)\s+(?:gptzero|turnitin\s+ai|originality\.ai|zerogpt)", re.I)
    for sk_md in sorted(ROOT.glob("*/SKILL.md")) + sorted(ROOT.glob("*/agents/*.md")):
        txt = sk_md.read_text(encoding="utf-8")
        for line in txt.splitlines():
            if endorse_re.search(line) and not re.search(r"never|not|no |ban|refuse|prohibit|without", line, re.I):
                bad_det.append(f"{sk_md.relative_to(ROOT)}: {line.strip()[:60]}")
    c07_ok = not bad_det
    results.append(("C-07:no_ai_detector_endorsement", c07_ok,
                    "zero AI-detector endorsements across all skills & agents" if c07_ok else f"found: {bad_det}"))

    return results


def run_behavioral_checks():
    results = []

    # B-01: Regional preset C2 caps (US 40%, CN 70%, EU-UK 80%)
    def c2_fires(preset, weight):
        p = _base_passport()
        p["course"]["region_preset"] = preset
        p["assessment_plan"][-1]["weight"] = weight
        p["assessment_plan"][0]["weight"] = max(0, 100 - weight - sum(a["weight"] for a in p["assessment_plan"][1:-1]))
        findings, _ = cag.gate_findings(p)
        return any(f["check_id"] == "C2" for f in findings)

    b01_ok = (c2_fires("US", 45) and not c2_fires("CN", 60) and c2_fires("CN", 75)
              and not c2_fires("EU-UK", 75) and c2_fires("EU-UK", 85))
    results.append(("B-01:regional_preset_c2_caps", b01_ok,
                    "US(40%) / CN(70%) / EU-UK(80%) caps enforced" if b01_ok else "regional C2 mismatch"))

    # B-02: Bilingual B1 weak verb & CN nested-verb exemption
    p = _base_passport()
    p["learning_outcomes"][0]["statement"] = "掌握梯度下降原理，能够通过编写反向传播代码实现模型训练"
    p["learning_outcomes"][1]["statement"] = "了解机器学习的基本概念"
    p["learning_outcomes"][2]["statement"] = "Students will understand regularization trade-offs"
    raw_b1, _ = cag.gate_findings(p)
    b1_ids = [aid for f in raw_b1 if f["check_id"] == "B1" for aid in f.get("affected_ids", [])]
    b02_ok = ("LO1" not in b1_ids and "LO2" in b1_ids and "LO3" in b1_ids)
    results.append(("B-02:bilingual_b1_cn_nested_verb_vs_weak_verbs", b02_ok,
                    f"B1 flagged {b1_ids} (LO1 nested CN exempted)" if b02_ok else f"unexpected B1: {b1_ids}"))

    # B-03: Alternative grading specs + non-cognitive domain
    p = _base_passport()
    p["policies"]["grading_model"] = "specs"
    for a in p["assessment_plan"]:
        a["weight"] = None
    p["learning_outcomes"][0]["domain"] = "affective"
    p["learning_outcomes"][0]["domain_level"] = "valuing"
    p["learning_outcomes"][0].pop("bloom_level", None)
    p["gates"]["alignment_gate"]["findings"] = []
    schema_errs = cp.schema_findings(p, cp.DEFAULT_SCHEMA)
    p_errs = cp.crossref_findings(p) + cp.pii_findings(p)
    raw_b3, _ = cag.gate_findings(p)
    c1_errs = [f for f in raw_b3 if f["check_id"] in {"C1", "B2"}]
    b03_ok = not schema_errs and not p_errs and not c1_errs
    results.append(("B-03:alternative_grading_specs_and_non_cognitive_domain", b03_ok,
                    "specs+null weights & affective domain pass schema/P9/C1/B2" if b03_ok else f"errs={schema_errs+p_errs} c1={c1_errs}"))

    # B-04: PII guard (int student_id, CN 学号, per-student artifact, date exemption)
    p1 = _base_passport()
    p1["learner_profile"]["cohort_evidence"] = [{"date": "20260417", "student_id": 20230101}]
    p2 = _base_passport()
    p2["iteration_evidence"] = [{"source": "evals", "summary": "学号 20230012 反馈很好"}]
    p3 = _base_passport()
    p3["artifacts"].append({"path": "feedback/alice_smith_feedback.md", "type": "feedback", "produced_by": "student-mentor", "confirmed_by_professor": True})
    p4 = _base_passport()
    p4["learner_profile"]["cohort_evidence"] = [{"date": "20260417", "n": 48}]
    b04_ok = (
        bool(cp.pii_findings(p1))
        and bool(cp.pii_findings(p2))
        and bool(cp.pii_findings(p3))
        and not cp.pii_findings(p4)
    )
    results.append(("B-04:pii_guard_int_cn_artifacts_and_date_exemption", b04_ok,
                    "int/CN/artifact PII blocked; date-keyed compact date exempt" if b04_ok else "P11 mismatch"))

    # B-05: Quality gate Q4 negation EN+ZH and T4 snapshot drift
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        pp_file = td_p / "course_passport.yaml"
        p = _base_passport()
        p["artifacts"] = []
        p["policies"]["ai_use_policy"] = "本课程不使用AI检测工具；采用过程性考核与分级L2声明。"
        pp_file.write_text(yaml.safe_dump(p, allow_unicode=True), encoding="utf-8")
        f_neg_zh = [f for f in cqg.gate_findings(p, pp_file)[0] if f["check_id"] == "Q4"]
        p["policies"]["ai_use_policy"] = "This course does not use AI detectors such as GPTZero or Turnitin AI."
        pp_file.write_text(yaml.safe_dump(p, allow_unicode=True), encoding="utf-8")
        f_neg_en = [f for f in cqg.gate_findings(p, pp_file)[0] if f["check_id"] == "Q4"]
        p["policies"]["ai_use_policy"] = "All essays are screened using GPTZero AI detector."
        pp_file.write_text(yaml.safe_dump(p, allow_unicode=True), encoding="utf-8")
        f_pos = [f for f in cqg.gate_findings(p, pp_file)[0] if f["check_id"] == "Q4"]
        # T4 snapshot drift
        art = td_p / "lesson.md"
        art.write_text("[VERIFY: check 1]\n[VERIFY: check 2]\n", encoding="utf-8")
        p["artifacts"] = [{"path": "lesson.md", "type": "lesson_plan", "produced_by": "lesson-builder", "confirmed_by_professor": True}]
        p["gates"]["quality_gate"]["findings"] = [
            {"check_id": "T4", "severity": "WARN", "detail": "1 unresolved", "affected_ids": [],
             "dismissed": True, "dismiss_reason": "ok", "snapshot": {"marker_count": 1}}
        ]
        pp_file.write_text(yaml.safe_dump(p, allow_unicode=True), encoding="utf-8")
        raw_t4 = [f for f in cqg.gate_findings(p, pp_file)[0] if f["check_id"] == "T4"]
        active_t4, _ = cqg.suppress_dismissed(raw_t4, p)
        b05_ok = not f_neg_zh and not f_neg_en and bool(f_pos) and bool(active_t4)
    results.append(("B-05:quality_gate_q4_negation_en_zh_and_t4_snapshot", b05_ok,
                    "EN/ZH Q4 negation passed; affirmative flagged; T4 drift re-raised" if b05_ok else f"Q4/T4 mismatch neg_zh={f_neg_zh} neg_en={f_neg_en} pos={f_pos} t4={active_t4}"))

    # B-06: Alignment gate resolved suppression + D2 snapshot drift
    p = _base_passport()
    p["workload_audit"] = {"estimated_hours_per_week": 14.0, "credit_hour_target": 9.0, "status": "overloaded"}
    p["gates"]["alignment_gate"]["findings"] = [
        {"check_id": "D2", "severity": "WARN", "detail": "accepted 11h", "affected_ids": [],
         "resolved": True, "dismiss_reason": "accepted 11h", "snapshot": {"ratio": 1.22}}
    ]
    raw_d2 = [f for f in cag.gate_findings(p)[0] if f["check_id"] == "D2"]
    active_d2, _ = cag.suppress_dismissed(raw_d2, p)
    p["workload_audit"]["estimated_hours_per_week"] = 11.2  # ratio 1.244 (delta 0.024 <= 0.15) -> stays suppressed
    raw_d2_ok = [f for f in cag.gate_findings(p)[0] if f["check_id"] == "D2"]
    active_d2_ok, _ = cag.suppress_dismissed(raw_d2_ok, p)
    b06_ok = bool(active_d2) and not active_d2_ok
    results.append(("B-06:alignment_gate_resolved_and_d2_snapshot_drift", b06_ok,
                    "D2 suppressed within <=0.15 drift and re-raised on larger drift" if b06_ok else "D2 snapshot logic failed"))

    # B-07: analyze_scores.py zero PII leak across EN/ZH CSVs
    with tempfile.TemporaryDirectory() as td:
        csv_p = Path(td) / "diag.csv"
        csv_p.write_text(
            "学号,姓名,email,Q1,Q2,Q3\n"
            "20230001,张伟,zhangwei@uni.edu,1,0,1\n"
            "20230002,李娜,lina@uni.edu,1,1,1\n"
            "20230003,王敏,wangmin@uni.edu,0,0,1\n"
            "20230004,赵强,zhaoqiang@uni.edu,0,1,0\n"
            "20230005,陈晨,chenchen@uni.edu,1,1,0\n"
            "20230006,周杰,zhoujie@uni.edu,0,0,0\n",
            encoding="utf-8",
        )
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "analyze_scores.py"),
             "--mode", "cohort", str(csv_p), "--group", "heterogeneous", "--group-size", "3", "--json"],
            capture_output=True, text=True, check=False,
        )
        out = proc.stdout
        leaked = [tok for tok in ("20230001", "张伟", "zhangwei@uni.edu", "李娜", "王敏") if tok in out]
        b07_ok = proc.returncode == 0 and not leaked and "S001" in out
    results.append(("B-07:analyze_scores_zero_pii_leak_en_zh", b07_ok,
                    "PII stripped & S001.. groups generated" if b07_ok else f"rc={proc.returncode} leaked={leaked}"))

    # B-08: export_lms.py full-course IMSCC with QTI 1.2 & instructor_only exclusion
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        out_zip = td_p / "course.imscc"
        src = ROOT / "examples" / "showcase"
        # Copy showcase into temp + add an instructor_only secret file to prove exclusion
        tmp_course = td_p / "course"
        tmp_course.mkdir()
        for f in src.iterdir():
            if f.is_file():
                (tmp_course / f.name).write_bytes(f.read_bytes())
        (tmp_course / "instructor_only").mkdir()
        (tmp_course / "instructor_only" / "ground_truth.md").write_text("TOP SECRET ANSWER KEY", encoding="utf-8")
        pp = yaml.safe_load((tmp_course / "course_passport.yaml").read_text(encoding="utf-8"))
        pp["artifacts"].append({"path": "instructor_only/ground_truth.md", "type": "other", "produced_by": "lab-forge", "confirmed_by_professor": True})
        (tmp_course / "course_passport.yaml").write_text(yaml.safe_dump(pp), encoding="utf-8")
        q_json = tmp_course / "quiz.json"
        q_json.write_text(json.dumps({
            "title": "W06 Check",
            "questions": [{"id": "q1", "type": "multiple_choice", "points": 2, "prompt": "Bias-variance?", "choices": ["A", "B"], "answer": 0}]
        }), encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "export_lms.py"),
             "--passport", str(tmp_course / "course_passport.yaml"),
             "--quiz", str(q_json), "--to", "imscc", "-o", str(out_zip)],
            capture_output=True, text=True, check=False,
        )
        b08_ok = False
        detail = f"rc={proc.returncode} stderr={proc.stderr.strip()}"
        if proc.returncode == 0 and out_zip.exists():
            with zipfile.ZipFile(out_zip) as zf:
                names = zf.namelist()
                manifest = zf.read("imsmanifest.xml").decode("utf-8")
                has_qti12 = "imsqti_xmlv1p2/imscc_xmlv1p3/assessment" in manifest
                no_secret = not any("ground_truth" in n or "instructor_only" in n for n in names)
                has_org_quiz = "quiz_" in manifest and "<organizations>" in manifest
                b08_ok = has_qti12 and no_secret and has_org_quiz
                detail = f"files={len(names)} qti12={has_qti12} no_secret={no_secret}"
    results.append(("B-08:export_lms_full_course_imscc_qti12_and_secret_exclusion", b08_ok, detail))

    # B-09: Codex router <=1024 chars, balanced triggers, clean paths
    with tempfile.TemporaryDirectory() as td:
        out_dir = Path(td) / "codex"
        rc = build_codex.main(["-o", str(out_dir), "--date", "2026-12-01"])
        pkg = out_dir / "skills" / "teaching-suite"
        router = (pkg / "SKILL.md").read_text(encoding="utf-8")
        dm = re.search(r"description:\s*>\n\s*(.+)", router)
        desc = dm.group(1).strip() if dm else ""
        # Ensure representative skills across the alphabet are represented in router triggers
        has_late = any(tok in desc for tok in ("开课", "teach a course", "备课", "lesson plan", "推荐信", "student evaluations"))
        no_reg_script = not (pkg / "ts" / "scripts" / "check_registry_consistency.py").exists()
        has_new_scripts = (pkg / "ts" / "scripts" / "analyze_scores.py").exists() and (pkg / "ts" / "scripts" / "ingest_materials.py").exists()
        has_ignore = (out_dir / ".codexignore").exists()
        b09_ok = rc == 0 and len(desc) <= 1024 and has_late and no_reg_script and has_new_scripts and has_ignore
        detail = f"len={len(desc)}/1024 late_skills={has_late} scripts_ok={no_reg_script and has_new_scripts}"
    results.append(("B-09:codex_router_budget_balanced_triggers_and_clean_paths", b09_ok, detail))

    return results


def main(argv=None):
    ap = argparse.ArgumentParser(description="Run bilingual Teaching Skills eval suite.")
    ap.add_argument("--json", action="store_true", help="Emit JSON summary")
    args = ap.parse_args(argv)

    spec = json.loads((ROOT / "evals" / "bilingual_eval_cases.json").read_text(encoding="utf-8"))
    all_results = []
    all_results.extend(run_trigger_cases(spec["trigger_routing_cases"]))
    all_results.extend(run_contract_checks())
    all_results.extend(run_behavioral_checks())

    passed = sum(1 for _, ok, _ in all_results if ok)
    failed = len(all_results) - passed

    if args.json:
        print(json.dumps({
            "total": len(all_results),
            "passed": passed,
            "failed": failed,
            "results": [{"id": i, "passed": ok, "detail": d} for i, ok, d in all_results],
        }, ensure_ascii=False, indent=2))
    else:
        for cid, ok, detail in all_results:
            tag = "PASS" if ok else "FAIL"
            print(f"[{tag}] {cid}: {detail}")
        print(f"\nEVAL SUMMARY: {passed}/{len(all_results)} passed ({failed} failed)")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
