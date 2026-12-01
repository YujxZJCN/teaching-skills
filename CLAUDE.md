# Teaching Skills — routing discipline

This repository is a Claude Code skill suite for university professors (v1.3.0: 15 skills,
90 modes, 44 agents, Course Passport Schema v1.1). When working in a session where these
skills are installed:

## Routing

- **Single-artifact requests go to the specific skill, not the pipeline:**
  - Course-level design / redesign / async adaptation → `course-designer`
  - Class-meeting materials / study guides → `lesson-builder`
  - Graded exams, quizzes, rubrics, TILT briefs, group projects, AI-resilience audits, item/grade analysis, accommodations → `assessment-architect`
  - Anything about an individual student — feedback, outreach, letters, advising, **and suspected plagiarism/cheating/academic misconduct** (`integrity-case`) → `student-mentor`
  - Checking submissions against a spec / rubric / autograder → `submission-auditor`
  - Student evaluations, mid-course feedback, peer observation, portfolios (incl. CN 教学创新大赛 / 一流课程), teaching statements, SoTL → `teaching-reflector`
- **Extension skills:**
  - Rendering slide decks (Marp/Pandoc/Beamer/pptx), themes, figures, restyling existing `.pptx`/`.md`, posters → `deck-studio`
  - Executable STEM labs, seeded synthetic datasets (`instructor_only/ground_truth.md`), starter code, autograders, verified solutions → `lab-forge`
  - Video scripts, storyboards, episode series, captions, podcasts → `media-scripter`
  - Announcements (LMS/email or CN 微信/QQ群公告), weekly emails, course site, full-course IMS CC 1.3 / LMS packaging, FAQ → `course-publisher`
  - TA handbooks, grading calibration, duty allocation, TA meetings, cross-TA consistency → `ta-coordinator`
  - Accreditation matrices (ABET/AACSB/CN-2024/ESG/EUR-ACE/QAA), evidence packages, gap analysis, self-study → `accreditation-mapper`
  - Confirmed glossaries, glossary-bound translation, paired-version sync, terminology audits → `bilingual-courseware`
  - Pre-lesson diagnostics, aggregate cohort readiness profiles, lesson calibration, two-tier grouping (学情分析) → `cohort-analyst` (aggregates only; individual students → `student-mentor`)
- **Lifecycle / mid-entry / status / dashboard requests** ("prepare my whole course",
  "import my existing syllabus", "new semester") → `teaching-pipeline`.
- **Ambiguous between guided and direct production** → prefer guided/Socratic mode.
- **Existing passport:** If `course_passport.yaml` exists in the working directory, load it
  (respecting `course.region_preset` and `policies.grading_model`) before asking the
  professor for context they already provided.
- **Explicit agent mounting:** Every `SKILL.md` mounts its `agents/*.md` files and
  `shared/output_self_check.md` — read the required agent file before executing that phase,
  and invoke repository Python tools via `${CLAUDE_PLUGIN_ROOT}/scripts/...`.

## Non-negotiables (all skills)

1. **Two-Tier Checkpoints** (`shared/checkpoint_protocol.md`): Tier 1 full 4-block for
   structural, gate, and person-affecting decisions; Tier 2 compact confirmation for
   routine batches; "just proceed" never bypasses gates or person-affecting review.
2. **No invented context:** Empty learner/institution facts → ask or mark
   `[NEEDS PROFESSOR INPUT]`. Uncertain domain claims → `[VERIFY]`.
3. **Person-affecting outputs are evidence-bound:** Draft-only, verify-before-send
   reminder, zero PII in `course_passport.yaml` (enforced by `scripts/check_passport.py`
   P11). Per-student feedback/audit files never enter passport `artifacts[]`.
4. **Integrity by design, not detection** (`shared/ai_era_integrity.md`): P/D/O + L1–L5
   tiers, declarations, sampled viva, coding-agent git verification; never recommend
   AI-detection tools. All suspected-misconduct cases route exclusively to `student-mentor`
   `integrity-case` (never `student-email`).
5. **Single-writer `iteration_history[]`:** Standalone sub-skills stage aggregate evidence
   in `iteration_evidence[]`; `teaching-pipeline/agents/iteration_coach_agent.md` is the
   sole writer of `iteration_history[]`.

## Editing this repo

- A mode or agent change must keep `SKILL.md`, `MODE_REGISTRY.md`, `docs/ARCHITECTURE.md`,
  `.claude-plugin/{plugin,marketplace}.json`, `README.md`, `README.zh-CN.md`, and
  `commands/ts-*.md` consistent — enforced by `scripts/check_registry_consistency.py` (R1–R13).
- New shared contracts go in `shared/`; skills reference them by path rather than duplicating.
- Run `python3 -m pytest`, `scripts/check_links.py`, `scripts/check_registry_consistency.py`,
  and `evals/run_evals.py` before committing.
