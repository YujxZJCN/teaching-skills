"""Tests for scripts/analyze_scores.py — all 5 modes + strict PII stripping."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "analyze_scores.py"


def _run_cli(args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True, text=True, check=False,
    )


def test_item_analysis_computes_p_r_and_strips_pii(tmp_path):
    csv_p = tmp_path / "items.csv"
    csv_p.write_text(
        "student_id,name,email,Q1,Q2,Q3\n"
        "20230001,Alice Wang,alice@uni.edu,A,B,C\n"
        "20230002,Bob Li,bob@uni.edu,A,B,C\n"
        "20230003,Carol Chen,carol@uni.edu,A,B,D\n"
        "20230004,Dan Wu,dan@uni.edu,A,A,D\n"
        "20230005,Eve Liu,eve@uni.edu,B,A,D\n"
        "20230006,Frank Zhou,frank@uni.edu,B,A,A\n",
        encoding="utf-8",
    )
    key_p = tmp_path / "key.json"
    key_p.write_text(json.dumps({"Q1": "A", "Q2": "B", "Q3": "C"}), encoding="utf-8")
    proc = _run_cli(["--mode", "item", str(csv_p), "--key", str(key_p), "--json"])
    assert proc.returncode == 0, proc.stderr
    for pii in ("20230001", "Alice Wang", "alice@uni.edu", "Bob Li", "Frank Zhou"):
        assert pii not in proc.stdout
    data = json.loads(proc.stdout)
    assert data["n"] == 6
    assert len(data["items"]) == 3
    q1 = next(i for i in data["items"] if i["item"] == "Q1")
    assert q1["difficulty_p"] == pytest.approx(4 / 6, abs=0.01)


def test_grades_mode_us_and_cn_presets_strip_pii(tmp_path):
    csv_p = tmp_path / "grades.csv"
    csv_p.write_text(
        "学号,姓名,midterm,final\n"
        "20230101,张三,92,95\n"
        "20230102,李四,85,88\n"
        "20230103,王五,74,79\n"
        "20230104,赵六,61,65\n"
        "20230105,孙七,52,55\n"
        "20230106,周八,88,91\n",
        encoding="utf-8",
    )
    weights = tmp_path / "w.json"
    weights.write_text(json.dumps({"midterm": 40, "final": 60}), encoding="utf-8")
    for preset in ("US", "CN", "EU-UK"):
        proc = _run_cli(["--mode", "grades", str(csv_p), "--weights", str(weights), "--preset", preset, "--json"])
        assert proc.returncode == 0, proc.stderr
        for pii in ("20230101", "张三", "李四", "王五"):
            assert pii not in proc.stdout
        data = json.loads(proc.stdout)
        assert data["n"] == 6
        assert data["summary"]["mean"] > 70
        assert data["what_if_cutoffs"]


def test_cohort_mode_heterogeneous_and_homogeneous_grouping(tmp_path):
    csv_p = tmp_path / "diag.csv"
    csv_p.write_text(
        "student_name,sid,Q1,Q2,Q3,Q4\n"
        "Student One,990001,1,1,1,1\n"
        "Student Two,990002,1,1,1,0\n"
        "Student Three,990003,1,1,0,0\n"
        "Student Four,990004,1,0,0,0\n"
        "Student Five,990005,0,0,0,0\n"
        "Student Six,990006,0,0,0,1\n",
        encoding="utf-8",
    )
    for strat in ("heterogeneous", "homogeneous"):
        proc = _run_cli([
            "--mode", "cohort", str(csv_p), "--enrolled", "10",
            "--group", strat, "--group-size", "3", "--json",
        ])
        assert proc.returncode == 0, proc.stderr
        assert "Student One" not in proc.stdout and "990001" not in proc.stdout
        data = json.loads(proc.stdout)
        assert data["response_rate_pct"] == pytest.approx(60.0, abs=0.1)
        groups = data["grouping"]["groups"]
        assert len(groups) == 2
        members = [m for g in groups.values() for m in g]
        assert sorted(members) == ["S001", "S002", "S003", "S004", "S005", "S006"]


def test_ta_mode_cross_grader_and_double_grade_agreement(tmp_path):
    csv_p = tmp_path / "ta.csv"
    csv_p.write_text(
        "submission_id,grader,score,student_email\n"
        "SUB1,TA_A,82,s1@uni.edu\n"
        "SUB1,TA_B,84,s1@uni.edu\n"
        "SUB2,TA_A,70,s2@uni.edu\n"
        "SUB2,TA_B,72,s2@uni.edu\n"
        "SUB3,TA_A,91,s3@uni.edu\n"
        "SUB3,TA_B,90,s3@uni.edu\n"
        "SUB4,TA_A,65,s4@uni.edu\n"
        "SUB5,TA_B,88,s5@uni.edu\n",
        encoding="utf-8",
    )
    proc = _run_cli([
        "--mode", "ta", str(csv_p),
        "--grader-col", "grader", "--item-id-col", "submission_id", "--json",
    ])
    assert proc.returncode == 0, proc.stderr
    assert "s1@uni.edu" not in proc.stdout
    data = json.loads(proc.stdout)
    assert data["n_graders"] == 2
    assert len(data["criteria"][0]["by_grader_pseudonym"]) == 2
    assert data["double_grade_agreement"]["pairs_compared"] == 3


def test_evals_mode_detects_straight_lining_and_strips_pii(tmp_path):
    csv_p = tmp_path / "evals.csv"
    csv_p.write_text(
        "学号,q1,q2,q3,q4,comment\n"
        "20230001,5,5,5,5,很好\n"
        "20230002,5,5,5,5,\n"
        "20230003,4,5,3,4,作业略多\n"
        "20230004,3,4,2,5,希望增加案例\n",
        encoding="utf-8",
    )
    proc = _run_cli(["--mode", "evals", str(csv_p), "--enrolled", "20", "--json"])
    assert proc.returncode == 0, proc.stderr
    assert "20230001" not in proc.stdout
    data = json.loads(proc.stdout)
    assert data["n"] == 4
    # 2 of 4 respondents gave identical scores across all 4 Likert items
    assert data["straight_lining_pct"] == pytest.approx(50.0, abs=0.1)


def test_gb18030_csv_xlsx_banner_row_and_canvas_pii_stripping(tmp_path):
    # 1. GB18030 Chinese Windows Excel CSV
    gbk_csv = tmp_path / "cn_gbk.csv"
    gbk_csv.write_bytes(
        "学号(ID),姓名(Name),SIS User ID,平时成绩,期末考试,总评\n"
        "20230101,张三,u001,85,90,88\n"
        "20230102,李四,u002,75,80,78\n"
        "20230103,王五,u003,95,92,93\n".encode("gb18030")
    )
    proc = _run_cli(["--mode", "grades", str(gbk_csv), "--preset", "CN", "--json"])
    assert proc.returncode == 0, proc.stderr
    for pii in ("20230101", "张三", "李四", "u001"):
        assert pii not in proc.stdout
    data = json.loads(proc.stdout)
    assert data["n"] == 3 and data["column_used"] == "总评"
    assert len(data["pii_columns_stripped"]) == 3

    # 2. XLSX with single-cell title banner row above real headers
    import importlib.util
    if importlib.util.find_spec("openpyxl") is not None:
        import openpyxl
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(["2026春季 数据结构成绩单"])
        ws.append(["学号", "姓名", "总评"])
        ws.append(["20230101", "张三", 88])
        ws.append(["20230102", "李四", 78])
        xlsx_p = tmp_path / "banner_grades.xlsx"
        wb.save(str(xlsx_p))
        proc2 = _run_cli(["--mode", "grades", str(xlsx_p), "--preset", "CN", "--json"])
        assert proc2.returncode == 0, proc2.stderr
        assert "张三" not in proc2.stdout and "20230101" not in proc2.stdout
        d2 = json.loads(proc2.stdout)
        assert set(d2["pii_columns_stripped"]) == {"学号", "姓名"}
        assert d2["n"] == 2


def test_grades_missing_weight_col_errors_and_ta_multi_criterion_agreement(tmp_path):
    csv_p = tmp_path / "g.csv"
    csv_p.write_text("Final\n90\n80\n", encoding="utf-8")
    proc = _run_cli(["--mode", "grades", str(csv_p), "--weights", '{"HW": 30, "Final": 70}'])
    assert proc.returncode == 2
    assert "HW" in proc.stderr

    # Multi-criterion TA double-grading checks ALL criteria, not just scols[0]
    ta_p = tmp_path / "ta_multi.csv"
    ta_p.write_text(
        "submission_id,grader,Thesis,Evidence\n"
        "S1,TA1,4,2\nS1,TA2,4,5\n"
        "S2,TA1,3,3\nS2,TA2,3,3\n",
        encoding="utf-8",
    )
    proc_ta = _run_cli(["--mode", "ta", str(ta_p), "--grader-col", "grader", "--item-id-col", "submission_id", "--json"])
    assert proc_ta.returncode == 0, proc_ta.stderr
    d_ta = json.loads(proc_ta.stdout)
    assert set(d_ta["double_grade_agreement"]["per_criterion"].keys()) == {"Thesis", "Evidence"}
    assert d_ta["double_grade_agreement"]["per_criterion"]["Thesis"]["exact_agreement_pct"] == 100.0
    assert d_ta["double_grade_agreement"]["per_criterion"]["Evidence"]["exact_agreement_pct"] == 50.0


def test_cohort_grouping_normalizes_mixed_scales(tmp_path):
    # ConceptA is 0-100, ConceptB is 0-5; S1 (80, 1 -> 0.50) vs S2 (60, 5 -> 0.80)
    # Without normalization S1 (40.5) > S2 (32.5); WITH normalization S2 (0.80) > S1 (0.50).
    csv_p = tmp_path / "mixed.csv"
    csv_p.write_text(
        "Student,ConceptA,ConceptB\n"
        "A,80,1\n"
        "B,60,5\n"
        "C,100,5\n"
        "D,20,0\n",
        encoding="utf-8",
    )
    proc = _run_cli(["--mode", "cohort", str(csv_p), "--group", "homogeneous", "--group-size", "2", "--json"])
    assert proc.returncode == 0, proc.stderr
    assert "Student" not in proc.stdout or "pii_columns_stripped" in proc.stdout
    d = json.loads(proc.stdout)
    assert "Student" in d["pii_columns_stripped"]
    # Top homogeneous group must be C (S003: 1.0) and B (S002: 0.8), NOT C and A!
    assert set(d["grouping"]["groups"]["Group A"]) == {"S003", "S002"}
