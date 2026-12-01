# Changelog

All notable changes to Teaching Skills. The suite is improved against verified findings,
not vibes — major releases trace to a specific audit or use. Versions follow the plugin
manifest; the Codex sibling distribution (`teaching-skills-codex`) tracks its own.

## v1.3.0 — Consolidation, regional presets, real Python data tooling & Codex parity (2026-12-01)

A comprehensive suite-wide optimization release implementing a full two-round deep audit
across architecture, validators, tooling, pedagogy, localization, and Codex packaging:

**Architecture & micro-agent consolidation (76 → 44 agents, 0 orphan modes)**
- Consolidated over-fragmented micro-agents from 76 to 44 well-scoped agents across all 15
  skills while keeping every read-only auditor and independent verifier strictly isolated
  (`alignment_auditor`, `answer_key`, `integrity_auditor`, `integrity_case`, `gate_runner`,
  `solution_verifier`, `terminology_auditor`, `accommodation_designer`, `recommendation_writer`).
- Eliminated all 11 previously orphaned modes (`redesign`, `flipped`, `dashboard`,
  `office-hours`, `self-check`, `restyle`, `audio`, `weekly-email`, `faq`, `meeting`, `gap`)
  and added `lesson-builder/study-guide` (**90 modes total**).
- Every `SKILL.md` now explicitly mounts every file in its `agents/` directory and
  `shared/output_self_check.md` (CI-enforced via `check_registry_consistency.py` R10–R11).
- Upgraded to **Two-Tier Checkpoints** (`shared/checkpoint_protocol.md`) to curb fatigue
  on routine batches without ever relaxing gates or person-affecting review.
- Fixed the `integrity-case` anti-bypass gap: `student-mentor` `student-email` now hard-blocks
  suspected misconduct drafts and redirects to `integrity_case_agent.md` (which adds a
  mandatory Part 0 institutional-policy check); `plagiarism/cheating/抄袭/作弊` triggers
  moved from `assessment-architect` to `student-mentor`.

**Course Passport Schema v1.1 & Regional Presets (`US` / `CN` / `EU-UK` / `custom`)**
- Added `shared/regional_presets.md` and `course.region_preset` + `course.credit_system`
  honored across validators, templates, and skills (US 40% / CN 70% / EU-UK 80%–100% C2
  caps, CN 学时 & 2024 工程教育认证 11 条毕业要求 / 审核评估 / 一流课程 / 教学创新大赛,
  EU-UK ECTS / ESG / EUR-ACE / QAA, EN/ZH speech, caption, slide, and LMS/微信群 presets).
- Unified alternative grading: `policies.grading_model` (`weighted | specs | mastery |
  contract | pass-fail`) + nullable `assessment_plan[].weight` exempting P9/C1 weight-sum
  for non-weighted models; optional `learning_outcomes[].domain` (`cognitive | affective |
  psychomotor`) for signature pedagogies.
- Enforced single-writer `iteration_history[]`: added top-level `iteration_evidence[]`
  staging array for standalone sub-skills so `teaching-pipeline/agents/iteration_coach_agent.md`
  remains the sole writer of `iteration_history[]`.

**Validator & Gate hardening**
- `check_passport.py`: recursive P11 PII guard covering int/str `student_id`, Chinese PII
  terms (`学号`/`姓名`), `iteration_evidence[]`, `iteration_history[]`, and per-student
  `artifacts[]` paths (while exempting compact dates in date-keyed fields).
- `check_alignment_gate.py`: empty-course BLOCK guards, regional C2 caps, `grading_model`
  exemptions, `per_item_weight`/`milestones[]` C3/D3 support, bilingual EN+ZH B1 weak-verb
  check with CN nested-verb exemption, `resolved` 3-round suppression + D2 snapshot drift
  guard, honest `NOT_EVALUABLE` on unscheduled A5/C3.
- `check_quality_gate.py` & `check_content_markers.py`: bilingual Q1/T1, negation-aware
  EN+ZH Q4 scanning policy/syllabus/artifacts, extended marker scan ignoring headings,
  HTML comments, inline backticks, and resolved meta lines, T4 marker-count snapshot guard.
- Fixed both `examples/showcase` and `examples/showcase-seminar` fixtures and CI-validated
  both on every push.

**Real Python data, ingestion, LMS & exam tooling**
- **New `scripts/analyze_scores.py`**: stdlib (+ optional `openpyxl`) deterministic local
  analyzer with automatic EN/ZH PII column stripping & pseudonymization (`S001..`) across
  5 modes: `item`, `grades`, `cohort` (plus `--group heterogeneous|homogeneous` fixing the
  two-tier grouping dataflow), `ta`, and `evals` (with straight-lining rate for CN 评教后查成绩).
- **New `scripts/ingest_materials.py`**: stdlib (+ optional `python-docx`/`python-pptx`/
  `pypdf`/`openpyxl`) local parser (`--detect`, `syllabus` → starter passport, `deck-audit`
  real R1/R4/R7/R10 checks on `.pptx`/`.md`, `submission-check` + `--autograder-json`).
- **Upgraded `scripts/export_lms.py`**: strict input validation, exact Moodle GIFT legal
  fractions, QTI 2.1 `MAXSCORE` + NCName sanitization, full-course IMS Common Cartridge 1.3
  (`--passport course_passport.yaml --to imscc`) using CC 1.3-compliant QTI 1.2 quizzes
  wired into `<organizations>` while strictly excluding `instructor_only/` & keys, plus
  `--variants N` A/B exam form generation.
- **Upgraded `scripts/render_document.py`** (auto CJK font detection, `--resource-path`,
  `--require-tools` exit 3) and **`scripts/build_dashboard.py`** (fixes dict `changes`
  crash, live Gate 3.5 + markers, `term_calendar`, `iteration_evidence[]`).

**AI-era integrity, exam production, commands, Codex v0.3.0 & bilingual `evals/`**
- Upgraded `shared/ai_era_integrity.md` with 5-level `L1`–`L5` taxonomy, student AI
  declaration template (`assessment-architect/templates/ai_declaration_template.md`),
  5-minute sampled oral viva, and coding-agent git/diff verification; added
  `assessment-architect/references/exam_production_guide.md` and
  `lesson-builder/templates/study_guide_template.md`.
- Upgraded all 30 existing `/ts-*` commands (`argument-hint` + `$ARGUMENTS` + plugin-root
  script paths) and added 8 new commands (`ts-midentry`, `ts-grades`, `ts-case`,
  `ts-restyle`, `ts-async`, `ts-group`, `ts-studyguide`, `ts-weekly`) — 38 commands total.
- Rebuilt `scripts/build_codex.py` (v0.3.0): strict `<=1024`-char balanced EN+ZH router,
  comprehensive path rewriting, `Write, Edit` allowed-tools, `.codexignore`, safe install
  instructions, vendoring `analyze_scores.py` & `ingest_materials.py`.
- Added bilingual EN/ZH behavioral & contract regression suite (`evals/bilingual_eval_cases.json`
  + `evals/run_evals.py`) and hardened `.github/workflows/ci.yml` (`permissions: read`,
  both showcases, `evals/`, R10–R13 anti-drift checks).

Suite: 15 skills · 90 modes · 44 agents · 38 slash commands.

## v1.2.0 — Correctness, guardrails, coverage & adoption (2026-06-15)

A large release implementing a verified 8-dimension improvement audit (42 findings, each
premise-checked). Closes the gap between the suite's promises and its mechanisms.

**Correctness (bugs)**
- Fixed a real pipeline deadlock: `workload_audit` had no writer, so Gate 1.5 check D1
  (BLOCK) would deadlock on every real run. `schedule_planner` now persists it; the gate
  stays read-only.
- Added schema fields that were used-but-undefined: `term_calendar`, `learner_profile.cohort_evidence`.
- `iteration_history` single-writer discipline; removed an orphaned directory.

**Honesty guardrails (prose → structure)**
- The recommendation letter (the suite's self-described "worst single failure") now has a
  template with a `[C#]` claim-to-intake trace appendix — a fabrication shows as a blank
  source cell. Feedback comments likewise template-backed.
- `check_passport.py` P11: structural PII guard (no student email/ID/roster in the passport).
- `check_content_markers.py`: `[NEEDS PROFESSOR INPUT]`/`[VERIFY]` enforced by Gate T4.
- The four-block checkpoint presentation is now a required emission format; a per-artifact
  output self-check (`shared/output_self_check.md`).

**Machine-checkable layer**
- Gate 3.5 is now executable (`check_quality_gate.py`) for its decidable core.
- Registry lint extended (R6–R9) to plugin/marketplace versions, description counts, and
  the ARCHITECTURE version — drift is now CI-enforced.
- Main-repo internal link checker (`check_links.py`).

**Coverage (+5 modes)** — gradebook/grade-distribution analytics, graded group projects +
peer assessment, accommodation operationalization, async-course design, and a carefully
bounded suspected-misconduct (`integrity-case`) companion.

**Adoption** — `render_document.py` (Markdown → DOCX/PDF) and `export_lms.py`
(GIFT / QTI 2.1 / Common Cartridge), so artifacts reach the LMS and the printer.

**Pedagogy & credibility** — honest caveats on the Bloom/active-learning/cognitive-load
claims; new sections on alternative grading and signature (studio/clinical/performance)
pedagogies; a second worked showcase (HIST 247 humanities seminar) with inspectable
person-affecting outputs (recommendation letter + intake trace + feedback report).

Suite: 15 skills · 89 modes · 76 agents. 63 tests; CI enforces gates, links, manifests.

## v1.1.2 — Enriched course dashboard (2026-06-11)
Visual dashboard: at-a-glance cards (grade donut, Bloom bars, semester strip), alignment
matrix, policies, cross-linked navigation. Still one self-contained HTML file.

## v1.1.1 — Learner analysis + course dashboard (2026-06-11)
New `cohort-analyst` skill (学情分析, aggregates-only) and the `dashboard` mode +
`build_dashboard.py`.

## v1.1.0 — Machine-checkable contracts (2026-06-11)
JSON Schema for the Course Passport; `check_passport.py`, `check_alignment_gate.py`,
`check_registry_consistency.py`; test suite + CI. Following advice from the ARS author.

## v1.0.0 — Initial release (2026-06-10)
14 skills, the Course Passport, alignment + quality gates, AI-era integrity model.
Plus a Codex sibling distribution (`teaching-skills-codex`).
