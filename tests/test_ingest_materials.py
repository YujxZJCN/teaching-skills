"""Tests for scripts/ingest_materials.py — syllabus extraction, deck audit, submission checks."""

import json
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "ingest_materials.py"


def _run_cli(args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True, text=True, check=False,
    )


def test_detect_reports_available_libraries():
    proc = _run_cli(["--detect", "--json"])
    assert proc.returncode == 0
    info = json.loads(proc.stdout)
    assert set(info.keys()) >= {"docx", "pptx", "pypdf", "openpyxl"}


def test_syllabus_ingestion_bilingual_produces_valid_starter_passport(tmp_path):
    syl = tmp_path / "syllabus_zh.md"
    syl.write_text(
        "# CS 301 数据结构与算法（48学时，3学分）\n\n"
        "## 课程目标\n"
        "- 能够分析常见算法的时间复杂度\n"
        "- 能够设计并实现平衡树与图算法\n"
        "- 能够评估不同数据结构在工程场景下的权衡\n\n"
        "## 成绩评定\n"
        "- 平时作业：20%\n"
        "- 实验项目：30%\n"
        "- 期末考试：50%\n\n"
        "## 教学进度\n"
        "第1周：复杂度分析\n"
        "第2周：线性表与栈队列\n",
        encoding="utf-8",
    )
    out = tmp_path / "starter_passport.yaml"
    proc = _run_cli(["--mode", "syllabus", str(syl), "--preset", "CN", "-o", str(out), "--json"])
    assert proc.returncode == 0, proc.stderr
    assert out.exists()
    data = yaml.safe_load(out.read_text(encoding="utf-8"))
    assert data["course"]["region_preset"] == "CN"
    assert len(data["learning_outcomes"]) >= 3
    assert len(data["assessment_plan"]) >= 3


def test_deck_audit_catches_r4_density_and_r10_missing_alt_text(tmp_path):
    deck = tmp_path / "slides.md"
    dense = " ".join(f"word{i}" for i in range(110))
    deck.write_text(
        "---\nmarp: true\n---\n\n"
        "# Introduction\n\n"
        f"{dense}\n\n"
        "![](chart.png)\n\n"
        "---\n\n"
        "# Gradient descent converges under convexity\n\n"
        "- Step size bounds oscillation\n"
        "- ![Loss curve decreasing across epochs](loss.png)\n",
        encoding="utf-8",
    )
    proc = _run_cli(["--mode", "deck-audit", str(deck), "--json"])
    assert proc.returncode == 0, proc.stderr
    report = json.loads(proc.stdout)
    assert report["slide_count"] == 2
    rules = {f["rule"] for f in report["findings"]}
    assert "R4" in rules
    assert "R10" in rules


def test_deck_audit_pptx_real_r1_font_and_r7_contrast_when_pptx_installed(tmp_path):
    import importlib.util
    if importlib.util.find_spec("pptx") is None:
        return
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.util import Pt

    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = "Low contrast & small text test"
    tf = slide.placeholders[1].text_frame
    p = tf.paragraphs[0]
    run = p.add_run()
    run.text = "Too small and faint gray text on white canvas"
    run.font.size = Pt(12)
    run.font.color.rgb = RGBColor(210, 210, 210)
    pptx_p = tmp_path / "bad_deck.pptx"
    prs.save(str(pptx_p))

    proc = _run_cli(["--mode", "deck-audit", str(pptx_p), "--json"])
    assert proc.returncode == 0, proc.stderr
    rules = {f["rule"] for f in json.loads(proc.stdout)["findings"]}
    assert "R1" in rules and "R7" in rules


def test_submission_check_merges_autograder_json_and_checks_sections(tmp_path):
    sub = tmp_path / "report.md"
    sub.write_text(
        "# Lab 2 Report\n\n"
        "## Methods\nWe ran SGD for 50 epochs.\n\n"
        "## Results\nValidation accuracy reached 91.2%.\n",
        encoding="utf-8",
    )
    spec = tmp_path / "spec.json"
    spec.write_text(json.dumps({
        "required_sections": ["Methods", "Results", "Discussion"],
        "min_words": 5,
        "max_words": 500,
    }), encoding="utf-8")
    ag = tmp_path / "ag.json"
    ag.write_text(json.dumps({
        "passed": 8,
        "failed": 2,
        "score": 80,
        "max_score": 100,
        "tests": [{"name": "test_empty", "status": "FAIL", "message": "IndexError"}],
    }), encoding="utf-8")
    proc = _run_cli([
        "--mode", "submission-check", str(sub),
        "--spec", str(spec), "--autograder-json", str(ag), "--strict", "--json",
    ])
    # Discussion section missing + autograder test_empty FAIL -> strict exits 1
    assert proc.returncode == 1
    data = json.loads(proc.stdout)
    assert any(c["status"] == "FAIL" and "Discussion" in c["detail"] for c in data["checks"])
    assert any(c["check_id"] == "LAB-AUTO-1" and c["status"] == "FAIL" and "test_empty" in c["detail"] for c in data["checks"])


def test_syllabus_docx_extracts_los_and_excludes_late_penalty_prose(tmp_path):
    import importlib.util
    if importlib.util.find_spec("docx") is None:
        return
    import docx

    doc = docx.Document()
    doc.add_heading("CS301: Data Structures", level=1)
    doc.add_paragraph("Credits: 3 credits · 16 weeks")
    doc.add_heading("Learning Outcomes", level=2)
    doc.add_paragraph("1. Analyze algorithm time complexity using asymptotic notation.")
    doc.add_paragraph("2. Implement balanced search trees in Python.")
    doc.add_heading("Grading", level=2)
    doc.add_paragraph("Homework: 30%")
    doc.add_paragraph("Final Exam: 70%")
    doc.add_paragraph("Late submissions lose 10% per day.")
    doc.add_paragraph("Week 1: Arrays and Linked Lists")
    p = tmp_path / "syl.docx"
    doc.save(str(p))

    proc = _run_cli(["--mode", "syllabus", str(p), "--json"])
    assert proc.returncode == 0, proc.stderr
    res = json.loads(proc.stdout)
    assert res["extracted_counts"]["learning_outcomes"] == 2
    assert res["extracted_counts"]["assessments"] == 2
    assert res["extracted_counts"]["weight_sum"] == 100


def test_deck_audit_pptx_catches_para_font_and_table_and_respects_alt_text(tmp_path):
    import base64
    import importlib.util
    if importlib.util.find_spec("pptx") is None:
        return
    from pptx import Presentation
    from pptx.util import Inches, Pt

    prs = Presentation()
    s = prs.slides.add_slide(prs.slide_layouts[5])
    s.shapes.title.text = "Slide"
    tb = s.shapes.add_textbox(Inches(1), Inches(1.5), Inches(6), Inches(1))
    p = tb.text_frame.paragraphs[0]
    p.font.size = Pt(12)  # paragraph-level tiny font
    p.text = "Tiny paragraph font"
    tbl = s.shapes.add_table(1, 1, Inches(1), Inches(3), Inches(4), Inches(1)).table
    cell_p = tbl.cell(0, 0).text_frame.paragraphs[0]
    cell_p.font.size = Pt(11)
    cell_p.text = "Tiny table cell"

    png_b64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
    img_p = tmp_path / "dot.png"
    img_p.write_bytes(base64.b64decode(png_b64))
    pic_ok = s.shapes.add_picture(str(img_p), Inches(1), Inches(4.5), Inches(1), Inches(1))
    pic_ok._element.nvPicPr.cNvPr.set("descr", "Accessible description")
    # Picture intentionally without alt text (must be flagged by R10)
    s.shapes.add_picture(str(img_p), Inches(3), Inches(4.5), Inches(1), Inches(1))
    pptx_p = tmp_path / "complex.pptx"
    prs.save(str(pptx_p))

    proc = _run_cli(["--mode", "deck-audit", str(pptx_p), "--json"])
    assert proc.returncode == 0, proc.stderr
    findings = json.loads(proc.stdout)["findings"]
    r1_details = [f["detail"] for f in findings if f["rule"] == "R1"]
    r10_details = [f["detail"] for f in findings if f["rule"] == "R10"]
    assert any("Tiny paragraph font" in d for d in r1_details)
    assert any("Tiny table cell" in d for d in r1_details)
    assert len(r10_details) == 1  # only pic_bad flagged, pic_ok passes!


def test_syllabus_pdf_real_extraction_and_scanned_pdf_warning(tmp_path):
    import importlib.util
    if importlib.util.find_spec("pypdf") is None:
        return
    from pypdf import PdfWriter

    # 1. Scanned / image-only PDF emits explicit warning
    blank_pdf = tmp_path / "scanned.pdf"
    w = PdfWriter()
    w.add_blank_page(width=595, height=842)
    with open(blank_pdf, "wb") as f:
        w.write(f)
    proc = _run_cli(["--mode", "syllabus", str(blank_pdf), "--json"])
    assert proc.returncode == 0, proc.stderr
    res = json.loads(proc.stdout)
    assert res["warnings"] and "scanned" in res["warnings"][0].lower()

    # 2. Real PDF generated via render_document.py (if pandoc + pdf engine available)
    sys.path.insert(0, str(ROOT / "scripts"))
    import render_document
    tools = render_document.detect()
    if tools["pandoc"] and tools["pdf_engines"]:
        md = tmp_path / "syl_zh.md"
        md.write_text(
            "# CS302 算法设计\n\n"
            "## 课程目标\n\n"
            "1. 分析动态规划算法的时间复杂度。\n"
            "2. 设计贪心与图搜索算法。\n\n"
            "## 成绩评定\n\n"
            "平时作业：30%\n\n"
            "期末考试：70%\n",
            encoding="utf-8",
        )
        pdf_out = tmp_path / "out" / "syl_zh.pdf"
        rc = render_document.render(md, "pdf", pdf_out, require_tools=True)
        assert rc == 0 and pdf_out.exists()
        proc2 = _run_cli(["--mode", "syllabus", str(pdf_out), "--json"])
        assert proc2.returncode == 0, proc2.stderr
        res2 = json.loads(proc2.stdout)
        assert res2["detected_preset"] == "CN"
        assert res2["extracted_counts"]["learning_outcomes"] >= 2
        assert res2["extracted_counts"]["assessments"] == 2
        assert res2["extracted_counts"]["weight_sum"] == 100
        assert not res2["warnings"]
