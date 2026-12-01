# Teaching Skills for Claude Code

English | [简体中文](README.zh-CN.md)

A comprehensive suite of Claude Code skills for university professors, covering the full
teaching lifecycle: **design → build → assess → deliver → reflect → improve**.

15 skills · 90 modes · 44-agent ensemble · 2 executable gates · 1 Course Passport (US / CN / EU-UK presets)

> **AI is your teaching assistant, not your replacement.** This suite won't teach for
> you. It handles the structure and the grunt work — drafting outcomes, building
> blueprints before exams, auditing alignment, formatting syllabi, running local Python
> analytics on grades and evaluations, packaging LMS cartridges — so you can focus on what
> actually requires you: knowing your discipline, knowing your students, and deciding what
> matters. Every consequential decision passes through a checkpoint where you decide.

Architecturally inspired by [Academic Research Skills](https://github.com/Imbad0202/academic-research-skills)
(Cheng-I Wu) — the research-side sibling of this suite. If you also write papers, the
two compose: `teaching-reflector`'s SoTL mode hands off to ARS's deep-research and
academic-paper skills.

## Install

**Plugin (recommended):**

```text
/plugin marketplace add YujxZJCN/teaching-skills
/plugin install teaching-skills
```

**Manual:** clone this repo and symlink the skill directories into
`~/.claude/skills/` (or the project's `.claude/skills/`).

**Verify:** run `/ts-status` in a directory with a `course_passport.yaml`, or just say
*"Design a new course on X for 60 second-year students (region_preset: US / CN / EU-UK)."*

## Task-oriented shortcuts

| What you need right now | Command / prompt |
|-------------------------|------------------|
| Start a new course end-to-end | `/ts-full` or *"Design and prepare my new course on X"* |
| Already have a syllabus (`.docx`/`.pdf`/`.md`) | `/ts-midentry path/to/syllabus.pdf` |
| Build next week's class or exam study guide | `/ts-lesson` · `/ts-activities` · `/ts-studyguide` |
| Build a blueprint-first exam (+ A/B forms / LMS export) | `/ts-exam` · `/ts-rubric` · `/ts-integrity` |
| Analyze scores, grades, TA agreement, cohort, or evals locally (zero PII leak) | `/ts-grades` · `/ts-cohort` · `/ts-calibrate` · `/ts-evals` |
| Audit student submissions or existing PPT decks | `/ts-spec` · `/ts-audit` · `/ts-restyle slides.pptx` |
| Handle person-affecting work safely (drafts only) | `/ts-feedback` · `/ts-letter` · `/ts-case` (suspected misconduct) |
| Publish weekly comms or full-course `.imscc` package | `/ts-announce` · `/ts-weekly` · `/ts-dashboard` |

## The skills

| Skill | Stage | What it does |
|-------|-------|--------------|
| **course-designer** | 1 DESIGN | Backward design (US/CN/EU-UK presets, weighted or specs/mastery/contract grading): Bloom/domain-tagged outcomes → assessment plan → semester arc → syllabus, redesign, alignment audit, async/hybrid design. |
| **lesson-builder** | 2 BUILD | Lesson plans, lecture notes, slide outlines, active-learning activities, cases, discussion guides, flipped formats, and student exam study guides. |
| **assessment-architect** | 3 ASSESS | Blueprint-first exams (incl. A/B forms & Python/SymPy verification), quizzes, rubrics, TILT briefs, group projects + CATME peer assessment, AI-resilience audits (L1–L5), item/grade analysis (`analyze_scores.py`), accommodations. |
| **student-mentor** | 4 DELIVER | Evidence-bound feedback, struggling-student interventions, intake-first recommendation letters (`[C#]` trace), difficult emails, office-hours prep, mentoring plans, and suspected-misconduct institutional routing (`integrity-case`). |
| **submission-auditor** | 4 DELIVER | Spec-driven submission checking (`ingest_materials.py` + `lab-forge` autograder JSON): compile templates/rubrics into a spec, audit single or batch submissions, per-student drafts + anonymous class patterns. |
| **teaching-reflector** | 5 REFLECT | Bias-honest evaluation analysis (`analyze_scores.py`, incl. CN straight-lining check), mid-course feedback (30%–45% window), peer observation, portfolios (US/EU/CN 教学创新大赛 & 一流课程), teaching statements, IRB-first SoTL. |
| **teaching-pipeline** | orchestrator | Runs Stage 0 → 6 over the Course Passport, mid-entry syllabus ingestion, two executable gates, weekly delivery loop, HTML dashboard, and single-writer Stage 6 `iteration_history[]`. |

**Extension skills** — production, operations, and compliance layers; each works
standalone and the pipeline dispatches them on demand:

| Skill | Stage | What it does |
|-------|-------|--------------|
| **deck-studio** | 2 | Renders actual slide decks (Marp/Pandoc/Beamer/python-pptx), WCAG themes, code-generated figures, handouts, `.pptx`/`.md` restyle audits (`ingest_materials.py`), posters. Never fakes a render. |
| **lab-forge** | 2 | Executable STEM labs: TILT handouts, seeded per-student synthetic datasets (`instructor_only/ground_truth.md`), starter code, autograders feeding `submission-auditor`, isolated verified solutions. |
| **media-scripter** | 2 | Recorded-media scripting (EN/ZH speech & caption presets): 6–9 min mini-lecture scripts, storyboards, episode series, captions/transcripts, podcast adaptations. |
| **course-publisher** | 4 | Student-facing comms & packaging from the passport: announcements (email / 微信群公告), weekly emails, static course site, full-course IMS Common Cartridge 1.3 (`export_lms.py --passport --to imscc`), living FAQ. |
| **ta-coordinator** | 4 | Teaching-team ops: TA handbooks, grading calibration (`analyze_scores.py --mode ta`), hours-balanced allocation, weekly meeting logs, cross-TA consistency checks (never a league table). |
| **accreditation-mapper** | 1 | ABET / AACSB / CN 2024 (11-req) / 审核评估 / EU-UK ESG / EUR-ACE / QAA matrices with `CLAIMED`/`EVIDENCED`/`HOLLOW` status, evidence indexes, gap analyses, honesty-capped self-study drafts. |
| **bilingual-courseware** | support | Terminology-disciplined bilingual materials (EN⇄zh-CN default, pair-agnostic): confirmed glossary, glossary-bound translation, paired-version sync & three-way drift reports, read-only audits. |
| **cohort-analyst** | support | Learner analysis (学情分析): ungraded diagnostics, aggregate readiness profiles (`analyze_scores.py --mode cohort`), lesson calibration, two-tier goal-matched grouping. Aggregates only — individuals route to `student-mentor`. |

## The pipeline

```
Stage 0 CONTEXT  → Course Passport v1.1 initialized (or mid-entry)  🧑 Tier 1
Stage 1 DESIGN   → course-designer (US / CN / EU-UK preset)         🧑 Tier 1
Gate 1.5 ALIGNMENT — check_alignment_gate.py                        ✓ script + ack
Stage 2 BUILD    → lesson-builder (just-in-time by default)         🧑 Tier 1/2
Stage 3 ASSESS   → assessment-architect + L1–L5 integrity audit     🧑 Tier 1
Gate 3.5 QUALITY — check_quality_gate.py + check_content_markers.py ✓ script + ack
Stage 4 DELIVER  → weekly loop: materials · mentoring · audits · midcourse (30%–45%)
Stage 5 REFLECT  → teaching-reflector (stages iteration_evidence[]) 🧑 Tier 1
Stage 6 IMPROVE  → iteration_coach writes iteration_history[] → next term Stage 1
```

🧑 = professor checkpoint (`shared/checkpoint_protocol.md`) · ✓ = deterministic script gate, then your acknowledgment

## Showcase: what the output looks like

Two complete, synthetic-but-rule-obeying artifact sets — both CI-validated on every push:

- **[STEM lecture course →](examples/showcase/)** — CS 304 Introduction to Machine
  Learning, 90 students: filled Course Passport, syllabus, alignment gate report with
  dismissed-warning trail, lesson plan + activity sheet, exam blueprint with sample items
  and worked key, AI-integrity audit, and rendered HTML course dashboard.
- **[Humanities seminar →](examples/showcase-seminar/)** — HIST 247 The Atlantic World,
  18 students: discussion/writing seminar with specs-flavored grading, **plus inspectable
  person-affecting outputs** — a recommendation letter with its `[C#]` claim-to-intake
  trace appendix, intake ledger, feedback report, and HTML course dashboard.

See [QUICKSTART.md](QUICKSTART.md) for a worked first session and
[MODE_REGISTRY.md](MODE_REGISTRY.md) for all 90 modes.

## Design principles

1. **The professor is the pilot.** Two-Tier Checkpoints (`shared/checkpoint_protocol.md`):
   full 4-block briefings on high-leverage, gate, and person-affecting decisions; compact
   confirmations on routine batches; "just proceed" never overrides gates or student-affecting review.
2. **Evidence-based defaults, regional fit.** Recommendations cite `shared/pedagogy_foundations.md`
   and adapt via `course.region_preset` (`shared/regional_presets.md`: `US`, `CN`, `EU-UK`, `custom`)
   and `policies.grading_model` (`weighted`, `specs`, `mastery`, `contract`, `pass-fail`).
3. **No invented context.** Missing learner/institutional facts carry `[NEEDS PROFESSOR INPUT]`;
   uncertain domain claims carry `[VERIFY]`; `check_content_markers.py` enforces cleanup.
4. **Person-affecting outputs are evidence-bound.** Feedback, letters, interventions, and
   suspected-misconduct records are draft-only, strictly grounded in professor-supplied evidence,
   and blocked from entering `course_passport.yaml` by `check_passport.py` P11.
5. **Integrity by design, not detection.** `shared/ai_era_integrity.md` pairs P/D/O +
   L1–L5 tiers, student AI declarations, 5-minute sampled oral vivas, and coding-agent
   git/diff checks. Zero AI-detector reliance anywhere in the suite.
6. **Machine-checked contracts & local Python tooling.** Validators (`check_passport.py`,
   `check_alignment_gate.py`, `check_quality_gate.py`, `check_content_markers.py`,
   `check_registry_consistency.py`, `check_links.py`), local PII-stripping analytics
   (`analyze_scores.py`), material ingestion (`ingest_materials.py`), LMS/exam exporter
   (`export_lms.py`), renderer (`render_document.py`), HTML dashboard (`build_dashboard.py`),
   and bilingual `evals/` + `pytest` suites run in CI.
7. **Honest evidence reading.** Student evaluations and cohort diagnostics carry mandatory,
   non-removable bias, response-rate, and small-N caveats.

## Repository layout

```
course-designer/        SKILL.md + agents/ + references/ + templates/
lesson-builder/         〃
assessment-architect/   〃
student-mentor/         〃
submission-auditor/     〃
teaching-reflector/     〃
teaching-pipeline/      SKILL.md + agents/ + references/
deck-studio/            extension skills, same layout (8 total)
lab-forge/              〃
media-scripter/         〃
course-publisher/       〃
ta-coordinator/         〃
accreditation-mapper/   〃
bilingual-courseware/   〃
cohort-analyst/         〃
shared/                 Course Passport Schema v1.1 · regional_presets · pedagogy_foundations
                        · gate protocols · ai_era_integrity · checkpoint_protocol · output_self_check
scripts/                validators · analyze_scores.py · ingest_materials.py · export_lms.py
                        · render_document.py · build_dashboard.py · build_codex.py
evals/                  bilingual EN/ZH behavioral & contract regression suite
tests/                  pytest suite (validators, analytics, ingestion, LMS export, Codex build)
commands/               38 /ts-* slash commands (with argument-hint & $ARGUMENTS)
docs/                   ARCHITECTURE.md
.claude-plugin/         plugin + marketplace manifests
skills/                 symlinks for plugin auto-discovery
```

## Portability

- **Claude Code:** native plugin (`/plugin`), 15 skills, 38 `/ts-*` slash commands.
- **Python tooling (`scripts/`):** standalone Python 3, tool-agnostic, no AI required.
- **OpenAI Codex CLI:** generated from this repo by `scripts/build_codex.py` at
  [`YujxZJCN/teaching-skills-codex`](https://github.com/YujxZJCN/teaching-skills-codex)
  — single `<=1024`-char balanced EN/ZH router skill with all `ts-*` aliases.

## License

MIT. The architecture (skills/agents/gates/passport pattern) is inspired by
[Academic Research Skills](https://github.com/Imbad0202/academic-research-skills)
(CC BY-NC 4.0); no content from that project is reproduced here.
