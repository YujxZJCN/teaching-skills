"""Content-marker finalization check tests."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import check_content_markers as ccm  # noqa: E402

GOLDEN = ROOT / "examples" / "showcase" / "course_passport.yaml"


def test_finds_markers_in_showcase_artifacts():
    files = ccm.artifact_paths(GOLDEN)
    assert files, "should resolve artifact paths from the passport"
    findings = ccm.scan(files)
    # the showcase deliberately carries [VERIFY] and [NEEDS PROFESSOR INPUT] markers
    assert any(f["marker"].startswith("[VERIFY") for f in findings)
    assert any(f["marker"].startswith("[NEEDS") for f in findings)


def test_strict_flags_markers(tmp_path):
    f = tmp_path / "draft.md"
    f.write_text("# Syllabus\nLate policy: [NEEDS PROFESSOR INPUT: faculty handbook]\n", encoding="utf-8")
    assert ccm.main(["--files", str(f), "--strict"]) == 1


def test_clean_file_passes_strict(tmp_path):
    f = tmp_path / "clean.md"
    f.write_text("# Syllabus\nLate policy: 10% per day, capped at 3 days.\n", encoding="utf-8")
    assert ccm.main(["--files", str(f), "--strict"]) == 0


def test_heading_placeholder_inline_comment_and_bias_check_flagged_while_meta_headings_exempt(tmp_path):
    meta = tmp_path / "meta.md"
    meta.write_text(
        "## [VERIFY] items in this sheet\n"
        "**[VERIFY] items in this sheet:** none.\n"
        "- [x] All [NEEDS PROFESSOR INPUT] items resolved\n"
        "Use `[VERIFY]` when unsure.\n",
        encoding="utf-8",
    )
    assert ccm.scan([meta]) == []

    real = tmp_path / "real.md"
    real.write_text(
        "## Week 5: [NEEDS PROFESSOR INPUT: confirm topic]\n"
        "<!-- inline comment --> Value is 42 [VERIFY: recompute]\n"
        "She is a hardworking student [BIAS-CHECK: grindstone adjective].\n",
        encoding="utf-8",
    )
    hits = ccm.scan([real])
    assert len(hits) == 3
    assert any("NEEDS PROFESSOR INPUT" in h["marker"] for h in hits)
    assert any("VERIFY" in h["marker"] for h in hits)
    assert any("BIAS-CHECK" in h["marker"] for h in hits)


def test_directory_with_passport_auto_resolves_course_passport(capsys):
    showcase_dir = GOLDEN.parent
    assert ccm.artifact_paths(showcase_dir) == ccm.artifact_paths(GOLDEN)
    # Advisory mode exits 0; strict mode exits 1 (not 2 / IsADirectoryError)
    assert ccm.main([str(showcase_dir)]) == 0
    assert ccm.main([str(showcase_dir), "--strict"]) == 1
    captured = capsys.readouterr()
    assert "IsADirectoryError" not in captured.err


def test_directory_without_passport_scans_markdown_files(tmp_path):
    # Empty directory exits cleanly with 0
    empty_dir = tmp_path / "empty"
    empty_dir.mkdir()
    assert ccm.artifact_paths(empty_dir) == []
    assert ccm.main([str(empty_dir), "--strict"]) == 0

    # Directory with clean markdown passes --strict (hidden dir ignored)
    course_dir = tmp_path / "no_passport"
    course_dir.mkdir()
    (course_dir / "syllabus.md").write_text("# Syllabus\nAll policies finalized.\n", encoding="utf-8")
    hidden = course_dir / ".git"
    hidden.mkdir()
    (hidden / "draft.md").write_text("[VERIFY: ignored inside hidden dir]\n", encoding="utf-8")
    assert ccm.artifact_paths(course_dir) == [course_dir / "syllabus.md"]
    assert ccm.main([str(course_dir), "--strict"]) == 0

    # Adding an unresolved marker in a nested markdown file triggers --strict exit 1
    sub = course_dir / "lessons"
    sub.mkdir()
    nested = sub / "week01.md"
    nested.write_text("## Week 1\nRoom: [NEEDS PROFESSOR INPUT: registrar room]\n", encoding="utf-8")
    assert ccm.artifact_paths(course_dir) == sorted([course_dir / "syllabus.md", nested])
    assert ccm.main([str(course_dir), "--strict"]) == 1
    assert ccm.main([str(course_dir)]) == 0

    # Non-existent path still exits with error code 2
    assert ccm.main([str(tmp_path / "does_not_exist")]) == 2
