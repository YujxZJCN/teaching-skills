"""Adoption tooling tests: LMS export validity + document renderer degradation."""

import sys
import xml.dom.minidom as minidom
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import export_lms  # noqa: E402
import render_document  # noqa: E402

SAMPLE = {
    "title": "Test Quiz",
    "questions": [
        {"type": "multiple_choice", "prompt": "1+1?", "choices": ["1", "2", "3"], "answer": 1},
        {"type": "multiple_answer", "prompt": "evens?", "choices": ["1", "2", "4"], "answer": [1, 2]},
        {"type": "true_false", "prompt": "Sky is blue.", "answer": True},
        {"type": "short_answer", "prompt": "Capital of France?", "answers": ["Paris"]},
        {"type": "essay", "prompt": "Discuss.", "points": 10},
    ],
}


@pytest.fixture()
def data():
    return export_lms.load_from_obj(SAMPLE) if hasattr(export_lms, "load_from_obj") else _prep(SAMPLE)


def _prep(obj):
    import copy
    d = copy.deepcopy(obj)
    for i, q in enumerate(d["questions"]):
        q.setdefault("id", f"q{i+1}")
        q.setdefault("points", 1)
    return d


def test_gift_export_covers_all_types(data):
    gift = export_lms.to_gift(data)
    assert "::q1::" in gift and "=2" in gift          # MC correct marked
    assert "TRUE" in gift                              # true_false
    assert "=Paris" in gift                            # short_answer
    assert gift.count("{") == 5                         # one block per question


def test_qti_zip_is_valid_and_wellformed(tmp_path):
    out = tmp_path / "q.zip"
    export_lms.to_qti_zip(_prep(SAMPLE), out)
    z = zipfile.ZipFile(out)
    assert z.testzip() is None
    assert "imsmanifest.xml" in z.namelist()
    for n in z.namelist():
        if n.endswith(".xml"):
            minidom.parseString(z.read(n))  # raises on malformed


def test_imscc_is_valid_package(tmp_path):
    out = tmp_path / "c.imscc"
    export_lms.to_imscc(_prep(SAMPLE), out, None)
    z = zipfile.ZipFile(out)
    assert z.testzip() is None
    assert "imsmanifest.xml" in z.namelist()
    assert any(n.endswith("syllabus.html") for n in z.namelist())
    minidom.parseString(z.read("imsmanifest.xml"))


def test_unsupported_type_rejected(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text('{"questions":[{"type":"matching","prompt":"x"}]}', encoding="utf-8")
    with pytest.raises(ValueError):
        export_lms.load(bad)


def test_renderer_degrades_honestly_without_pandoc(monkeypatch, tmp_path):
    # simulate no pandoc: render returns 0 (honest fallback), produces no file
    monkeypatch.setattr(render_document, "detect", lambda: {"pandoc": False, "pdf_engines": []})
    src = tmp_path / "syllabus.md"
    src.write_text("# Syllabus\n", encoding="utf-8")
    rc = render_document.render(src, "docx", tmp_path / "out.docx")
    assert rc == 0
    assert not (tmp_path / "out.docx").exists()


def test_renderer_require_tools_returns_3_and_detects_cjk(monkeypatch, tmp_path):
    monkeypatch.setattr(render_document, "detect", lambda: {"pandoc": False, "pdf_engines": []})
    src = tmp_path / "syl_zh.md"
    src.write_text("# 课程大纲\n这是中文内容。\n", encoding="utf-8")
    assert render_document.has_cjk(src)
    rc = render_document.render(src, "pdf", tmp_path / "out.pdf", require_tools=True)
    assert rc == 3


def test_gift_three_correct_uses_moodle_legal_fraction_and_no_div_by_zero():
    q3 = {
        "title": "MA3",
        "questions": [
            {"id": "q1", "type": "multiple_answer", "prompt": "Pick 3", "choices": ["A", "B", "C", "D"], "answer": [0, 1, 2], "points": 3},
            {"id": "q2", "type": "multiple_answer", "prompt": "Pick all", "choices": ["X", "Y"], "answer": [0, 1], "points": 2},
        ],
    }
    gift = export_lms.to_gift(q3)
    assert "%33.33333%" in gift
    assert "%-100%" in gift
    assert "%50%" in gift


def test_export_lms_rejects_empty_and_out_of_range_answers(tmp_path):
    for bad_q in (
        {"type": "multiple_answer", "prompt": "x", "choices": ["a", "b"], "answer": []},
        {"type": "multiple_choice", "prompt": "x", "choices": ["a", "b"], "answer": 5},
    ):
        p = tmp_path / "bad.json"
        import json
        p.write_text(json.dumps({"questions": [bad_q]}), encoding="utf-8")
        with pytest.raises(ValueError):
            export_lms.load(p)


def test_qti21_preserves_points_and_sanitizes_cjk_ncname(tmp_path):
    data = {
        "title": "测验一",
        "questions": [
            {"id": "第1题 矩阵", "type": "multiple_choice", "prompt": "求秩", "choices": ["1", "2"], "answer": 0, "points": 5}
        ],
    }
    out = tmp_path / "qti.zip"
    export_lms.to_qti_zip(data, out)
    with zipfile.ZipFile(out) as zf:
        item_xml = [zf.read(n).decode("utf-8") for n in zf.namelist() if n.endswith(".xml") and n != "imsmanifest.xml"][0]
        assert "MAXSCORE" in item_xml and ">5<" in item_xml
        minidom.parseString(item_xml)


def test_imscc_full_course_from_passport_with_qti12_and_secret_exclusion(tmp_path):
    import shutil, json, yaml
    course_dir = tmp_path / "course"
    shutil.copytree(ROOT / "examples" / "showcase", course_dir)
    (course_dir / "instructor_only").mkdir()
    (course_dir / "instructor_only" / "ground_truth.md").write_text("SECRET", encoding="utf-8")
    pp = yaml.safe_load((course_dir / "course_passport.yaml").read_text(encoding="utf-8"))
    pp["artifacts"].append({"path": "instructor_only/ground_truth.md", "type": "other", "produced_by": "lab-forge", "confirmed_by_professor": True})
    (course_dir / "course_passport.yaml").write_text(yaml.safe_dump(pp), encoding="utf-8")
    q_path = course_dir / "quiz.json"
    q_path.write_text(json.dumps(SAMPLE), encoding="utf-8")
    out = tmp_path / "full.imscc"
    export_lms.to_imscc(None, out, None, passport_path=course_dir / "course_passport.yaml", extra_quizzes=[q_path])
    with zipfile.ZipFile(out) as zf:
        names = zf.namelist()
        manifest = zf.read("imsmanifest.xml").decode("utf-8")
        minidom.parseString(manifest)
        assert "imsqti_xmlv1p2/imscc_xmlv1p3/assessment" in manifest
        assert "<organizations>" in manifest
        assert not any("ground_truth" in n or "instructor_only" in n or "answer_key" in n for n in names)


def test_exam_variants_shuffle_with_synchronized_keys():
    forms = export_lms.generate_variants(_prep(SAMPLE), n_variants=2, seed=42)
    assert len(forms) == 2
    assert forms[0]["form"] == "A" and forms[1]["form"] == "B"
    assert len(forms[0]["key"]) == len(SAMPLE["questions"])


def test_export_lms_security_qti21_multi_answer_and_cc13_scoring(tmp_path):
    import json, shutil, yaml
    # 1. Own generated instructor_only_answer_keys.md must be excluded
    assert export_lms._is_excluded_student_file("exam_variants/instructor_only_answer_keys.md")
    assert export_lms._is_excluded_student_file("labs/L1/solutions/sol.py")
    assert export_lms._is_excluded_student_file("lessons/W01_teaching_notes.md")

    # 2. QTI 2.1 short_answer with multiple answers uses <mapping> + single <correctResponse> value
    sa = {
        "title": "SA",
        "questions": [
            {"id": "q:1", "type": "short_answer", "prompt": "Capital of France?",
             "answers": ["Paris", "City of Light"], "points": 3}
        ],
    }
    qti_out = tmp_path / "sa_qti.zip"
    export_lms.to_qti_zip(sa, qti_out)
    with zipfile.ZipFile(qti_out) as zf:
        item_xml = [zf.read(n).decode("utf-8") for n in zf.namelist() if n.endswith(".xml") and n != "imsmanifest.xml"][0]
        doc = minidom.parseString(item_xml)
        cr_vals = doc.getElementsByTagName("correctResponse")[0].getElementsByTagName("value")
        assert len(cr_vals) == 1, "QTI 2.1 cardinality=single must have exactly 1 correctResponse value"
        assert len(doc.getElementsByTagName("mapEntry")) == 2
        assert "mapResponse" in item_xml
    # GIFT escapes colon in question ID
    gift = export_lms.to_gift(sa)
    assert r"::q\:1::" in gift

    # 3. IMSCC: CC 1.3 QTI 1.2 cc_weighting + SCORE=100, quiz dedup, and path traversal block
    course_dir = tmp_path / "course"
    shutil.copytree(ROOT / "examples" / "showcase", course_dir)
    secret_outside = tmp_path / "outside_secret.md"
    secret_outside.write_text("SHOULD NEVER ENTER ZIP", encoding="utf-8")
    q_path = course_dir / "q1.json"
    q_path.write_text(json.dumps(sa), encoding="utf-8")
    pp = yaml.safe_load((course_dir / "course_passport.yaml").read_text(encoding="utf-8"))
    pp["schedule"][0]["artifact_refs"].extend(["../outside_secret.md", "q1.json"])
    pp["assessment_plan"][0]["artifact_ref"] = "q1.json"
    (course_dir / "course_passport.yaml").write_text(yaml.safe_dump(pp), encoding="utf-8")

    imscc_out = tmp_path / "c.imscc"
    export_lms.to_imscc(None, imscc_out, None, passport_path=course_dir / "course_passport.yaml", extra_quizzes=[q_path])
    with zipfile.ZipFile(imscc_out) as zf:
        names = zf.namelist()
        qti_files = [n for n in names if n.startswith("assessments/") and n.endswith(".xml")]
        assert len(qti_files) == 1, f"quiz should be deduplicated, got {qti_files}"
        qxml = zf.read(qti_files[0]).decode("utf-8")
        minidom.parseString(qxml)
        assert "cc_weighting" in qxml and "<fieldentry>3</fieldentry>" in qxml
        assert 'maxvalue="100"' in qxml and ">100</setvar>" in qxml
        for n in names:
            assert b"SHOULD NEVER ENTER ZIP" not in zf.read(n)
