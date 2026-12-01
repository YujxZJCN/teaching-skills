# Teaching Skills Architecture (v1.3.0)

Full pipeline view: flow, stage matrix, passport data flow, skill dependency graph, and
gate inventory. Per-mode reference: `MODE_REGISTRY.md`. Per-skill detail: each skill's
`SKILL.md`.

## 1. Two structural ideas

1. **The Course Passport (Schema v1.1)** is the spine. Every stage reads it and appends
   to it (`shared/course_passport_schema.md`, `shared/course_passport.schema.json`). It
   is also the resume mechanism: pipeline state lives in the passport plus the calendar,
   never in conversation memory. Regional presets (`course.region_preset`: `US` / `CN` /
   `EU-UK` / `custom`, `shared/regional_presets.md`) and grading models
   (`policies.grading_model`: `weighted` / `specs` / `mastery` / `contract` / `pass-fail`)
   adapt credit math, single-assessment caps, communication channels, and accreditation
   terminology on demand.
2. **Teaching is a cycle, not a pipeline run.** Unlike a paper, a course loops: the
   semester's delivery stage (4) is a weekly loop, and Stage 6 feeds Stage 1 of the next
   term. The architecture is a cylinder, drawn flat below.

## 2. Pipeline flow

```
                ┌──────────────────────────────────────────────────────┐
                │  next term: new-term mode re-enters with evidence    │
                ▼                                                      │
 Stage 0 CONTEXT ──🧑── Stage 1 DESIGN ──🧑── [Gate 1.5 ALIGNMENT] ✓   │
   intake → passport     course-designer        BLOCK → back to 1     │
   (or mid-entry)                                (max 3 rounds)        │
                                                      │ pass           │
                                                      ▼                │
                Stage 2 BUILD ──🧑── Stage 3 ASSESS ──🧑── [Gate 3.5 QUALITY] ✓
                 lesson-builder      assessment-architect   BLOCK → back to 2/3
                 (just-in-time ok)   + L1–L5 integrity audit    │ pass
                                                                 ▼
                Stage 4 DELIVER  ←──────── weekly loop ─────────┐
                 ├─ next week's materials (lesson-builder)      │
                 ├─ student-mentor on demand (never auto)       │
                 ├─ submission-auditor on demand                │
                 └─ midcourse feedback 30%–45% (reflector)      │
                                │ term ends
                                ▼
                Stage 5 REFLECT ──🧑── Stage 6 IMPROVE ──→ iteration_history ─┘
                 teaching-reflector     iteration_coach consumes
                 (stages evidence)      iteration_evidence[] + redesign brief
```

🧑 = professor checkpoint (`shared/checkpoint_protocol.md`: Tier 1 full 4-block for
high-leverage, gate, and person-affecting decisions; Tier 2 compact 1-line for routine
in-stage batches) · ✓ = gate: deterministic script checklist, then professor acknowledgment.
Gates are non-skippable in pipeline mode.

## 3. Stage × dimension matrix

| Stage | Skill (modes used) | Key artifacts | Gate / checkpoint |
|---|---|---|---|
| 0 CONTEXT | teaching-pipeline (`full` / `mid-entry` via `ingest_materials.py`) | `course_passport.yaml` initialized (`region_preset`, `grading_model`) | 🧑 Tier 1 context confirmed |
| 1 DESIGN | course-designer (`full` / `socratic` / `redesign` / `async-design`) | outcomes (cognitive/affective/psychomotor), assessment plan, schedule, syllabus, design rationale | 🧑 Tier 1 per phase (outcomes checkpoint is highest-leverage) |
| 1.5 ALIGNMENT | teaching-pipeline → `gate_runner_agent` | `gates.alignment_gate` findings (with `round` & `resolved` / `snapshot`) | ✓ `check_alignment_gate.py` A/B/C/D checks (`shared/alignment_gate_protocol.md`); BLOCK → Stage 1, max 3 rounds |
| 2 BUILD | lesson-builder (`week-batch` / `full` / `study-guide`) | lesson plans, lecture notes, slide outlines, activity sheets, cases, study guides | 🧑 Tier 1/2 per batch |
| 3 ASSESS | assessment-architect (`exam` / `quiz` / `rubric` / `project-brief` / `group-assessment` / `integrity-check`) | blueprints, instruments (+ A/B variants & LMS export), independently verified keys, rubrics, briefs; `ai_resilience` set | 🧑 Tier 1 blueprint before items; 🧑 per instrument |
| 3.5 QUALITY | teaching-pipeline → `gate_runner_agent` | `gates.quality_gate` findings | ✓ `check_quality_gate.py` + `check_content_markers.py` Q/T/U/I/W checks (`shared/quality_gate_protocol.md`); BLOCK → Stage 2/3 |
| 4 DELIVER | student-mentor (all modes, on demand) + submission-auditor (`spec`/`audit`/`batch-audit`) + lesson-builder (just-in-time) + teaching-reflector (`midcourse` at 30%–45% of term) | feedback drafts, outreach drafts, letters (`[C#]` trace), `integrity-case` factual records, submission audit reports, midcourse report | 🧑 Tier 1 on every person-affecting artifact; never auto-sent |
| 5 REFLECT | teaching-reflector (`eval-analysis` via `analyze_scores.py`) + triangulation | evaluation analysis report + staged `iteration_evidence[]` entry | 🧑 Tier 1 findings + priorities confirmed |
| 6 IMPROVE | teaching-pipeline → `iteration_coach_agent` | `iteration_history[]` entry (sole writer!) + redesign brief | 🧑 Tier 1 record confirmed; offer `new-term` re-entry |

## 4. Passport data flow

```
professor input ──→ Stage 0 writes course/ (incl. region_preset), learner_profile/, term_calendar/
course-designer ──→ learning_outcomes[], assessment_plan[], schedule[], policies (incl. grading_model);
                    blueprint_planner_agent persists workload_audit (Gate D1 reads it, never writes)
gate_runner     ──→ gates.* (only writer of gate fields; read-only otherwise)
lesson-builder  ──→ schedule[].activities, schedule[].artifact_refs
assessment-architect → assessment_plan[].artifact_ref, .ai_resilience;
                    assessment_analyst_agent stages aggregate findings in iteration_evidence[]
cohort-analyst  ──→ learner_profile.cohort_evidence[] (AGGREGATES ONLY; P11 guard enforces)
submission-auditor  → stages anonymous class-pattern counts in iteration_evidence[]
                      (NEVER writes per-student audit paths to artifacts[])
teaching-reflector  → stages aggregate eval/midcourse summaries in iteration_evidence[]
iteration_coach ──→ iteration_history[] (SOLE WRITER — consumes iteration_evidence[] + reports)
ALL skills      ──→ artifacts[] ledger entries (confirmed_by_professor at checkpoints; no per-student files)

NEVER in the passport: data about identifiable students (hard rule —
checkpoint_protocol.md "Person-affecting work", student-mentor iron rules, check_passport.py P11).
```

Write discipline: append-don't-overwrite; no skill mutates another stage's fields;
`confirmed_by_professor` set only at real checkpoints (Passport Iron Rules 1, 4).

## 5. Skill dependency graph (15 skills · 90 modes · 44 agents)

```
                      teaching-pipeline (orchestrator, 3 agents)
                   /       |          |           |          |         \
      course-designer  lesson-   assessment-  student-  submission-  teaching-
        (4 agents)     builder   architect    mentor    auditor      reflector
            |         (3 agents) (6 agents) (4 agents) (3 agents)  (3 agents)
            └─────────────┴──────────┴───────────┴───────────┴──────────┘
                                       |
             shared/: course_passport_schema · regional_presets ·
             pedagogy_foundations · alignment_gate_protocol ·
             quality_gate_protocol · ai_era_integrity ·
             checkpoint_protocol · output_self_check · workload_constants
```

Every `SKILL.md` explicitly mounts every file in its `agents/` directory and
`shared/output_self_check.md` (enforced in CI by `check_registry_consistency.py` R10–R11).
Independent read-only auditors and verifiers remain strictly separated from drafters:
`alignment_auditor_agent`, `answer_key_agent`, `integrity_auditor_agent`,
`integrity_case_agent`, `gate_runner_agent`, `solution_verifier_agent`,
`terminology_auditor_agent`, `accommodation_designer_agent`, and
`recommendation_writer_agent`.

Handoffs: `course-designer` → (`learning_outcomes`, `schedule`) → `lesson-builder`;
`course-designer` → (`assessment_plan`) → `assessment-architect`; `assessment-architect`
& `lab-forge` → (briefs, rubrics, autograder hooks) → `submission-auditor`;
`assessment-architect`, `submission-auditor`, `teaching-reflector` →
(`iteration_evidence[]`, anonymous aggregates) → `teaching-pipeline` Stage 6
`iteration_coach_agent` → `iteration_history[]` → `course-designer` `redesign`.
`teaching-reflector`'s `sotl` mode hands off externally to Academic Research Skills for
the publication phase.

## 5b. Extension skills (8 extensions · 18 agents)

Eight extension skills layer production, operations, and compliance work on the core
pipeline. They follow every shared protocol (passport discipline, checkpoints, honesty
markers, `output_self_check.md`) and are dispatched on demand — gates never depend on them.

| Extension | Agents | Attaches at | Consumes | Produces |
|-----------|--------|-------------|----------|----------|
| `deck-studio` | 3 | Stage 2 | `lesson-builder` outlines, existing `.pptx`/`.md` | rendered decks (Marp/Pandoc/Beamer/pptx), themes, colorblind-safe figures, handouts, restyled decks, posters |
| `lab-forge` | 3 | Stage 2–3 | `assessment_plan`, outcomes | executable labs, seeded datasets (`instructor_only/ground_truth.md`), starter code, autograders (+ `submission_spec_hooks.json`), independently executed solutions |
| `media-scripter` | 2 | Stage 2 | lecture notes, flipped specs | EN/ZH video scripts, storyboards, 6–9 min episode series, captions/transcripts, audio adaptations |
| `course-publisher` | 2 | Stage 4 | passport schedule/policies/artifacts | announcement (email / 微信群公告) & weekly-email drafts, static course site, full-course IMS CC 1.3 packages (`export_lms.py --passport --to imscc`), living FAQ |
| `ta-coordinator` | 2 | Stage 4 | rubrics, assessment plan | TA handbooks, calibration packages, allocation plans, weekly logs, local consistency analyses (`analyze_scores.py --mode ta`) |
| `accreditation-mapper` | 2 | Stage 1 / 6 | `learning_outcomes`, `artifacts`, `iteration_history` | ABET/AACSB/CN-2024/ESG/EUR-ACE/QAA matrices, evidence indexes, gap analyses, honesty-capped self-study drafts |
| `bilingual-courseware` | 2 | cross-cutting | any course artifact | confirmed glossary, glossary-bound translations, sync registry, three-way drift reports, read-only terminology audits |
| `cohort-analyst` | 2 | cross-cutting (Stage 0/1; Stage 4) | professor-held diagnostic/survey files (`analyze_scores.py --mode cohort`) | ungraded diagnostics, aggregate readiness profiles (`cohort_evidence[]`), lesson calibrations, two-tier grouping plans (strategy from aggregates; pseudonymous sets via `--group`) |

## 6. Gate inventory

| Gate | Stage | Blocking checks | Advisory checks |
|------|-------|-----------------|-----------------|
| Alignment (1.5) | post-design | A1–A3 triangle closure (+ empty-course guard), B2 bloom/domain tags, C1 weights sum (exempted for non-weighted `grading_model`), D1 workload computed | A4–A5 (`NOT_EVALUABLE` when unscheduled), B1 (EN+ZH weak verbs, CN nested-verb aware)/B3/B4 (`<3` or `>12`), C2 (`region_preset` caps 40%/70%/80%)–C4, D2 (snapshot drift guard)–D3 (`per_item_weight`/`milestones`) |
| Quality (3.5) | post-build/assess | Q1 AI policy exists (EN+ZH), Q2 integrity audit ran, T1 TILT sections (EN+ZH) | Q3–Q4 (negation-aware EN+ZH detector check across policy/syllabus/artifacts), T2 (`grading_model` aware)–T4 (`check_content_markers.py` with count-snapshot guard), U1–U3 UDL, I1–I2 inclusion, W1 workload re-audit |

Shared gate mechanics: findings cite passport IDs; BLOCK → return to producing stage
(max 3 rounds via `gates.*.round`, then reframed as a professor decision); WARN/BLOCK
resolutions logged via `dismissed` or `resolved` (with `snapshot` drift checks on D2/T4);
professor acknowledgment closes the gate.

## 6b. Machine-checkable & Python tooling layer (v1.3.0)

All scripts live in `scripts/` (invoked via `${CLAUDE_PLUGIN_ROOT}/scripts/...` in Claude
Code or `ts/scripts/...` in Codex) and run standalone with Python 3:

| Component | Purpose | Runs |
|-----------|---------|------|
| `shared/course_passport.schema.json` | Schema v1.1: `region_preset`, `grading_model`, nullable weights, `domain`/`domain_level`, `cohort_evidence[]`, `iteration_evidence[]`, `gates.*.round`/`resolved`/`snapshot`, `term_calendar` | via `check_passport.py` |
| `scripts/check_passport.py` | P1–P10 invariants (honoring `grading_model`) + **P11 recursive PII guard** (emails, int/str student IDs, CN PII terms, per-student `artifacts[]` paths; date-keyed compact dates exempt) | on load; CI |
| `scripts/check_alignment_gate.py` | Gate 1.5 deterministic A1–D3 (`region_preset`, `grading_model`, EN+ZH B1, empty-course guard, `resolved` & D2 snapshot drift) | Gate 1.5; `align-check`; CI |
| `scripts/check_quality_gate.py` | Gate 3.5 deterministic Q1/Q2/Q4/T1/T2/T4/W1 (bilingual, negation-aware Q4, T4 marker-count snapshot guard) | Gate 3.5; CI |
| `scripts/check_content_markers.py` | Scans `[NEEDS PROFESSOR INPUT|VERIFY|MATERIAL GAP|NEEDS CONTENT|PENDING RENDER]` ignoring headings/HTML comments/inline code/resolved meta lines; `--strict`, `--json` | Gate T4; CI |
| `scripts/analyze_scores.py` | Local CSV/XLSX deterministic analytics (`item`, `grades`, `cohort` + `--group`, `ta`, `evals` + straight-lining) with automatic EN/ZH PII stripping & pseudonymization (`S001..`) | `assessment-architect`, `cohort-analyst`, `ta-coordinator`, `teaching-reflector` |
| `scripts/ingest_materials.py` | Local `.docx`/`.pptx`/`.pdf`/`.md` ingestion (`--detect`, `syllabus` → starter passport, `deck-audit` R1/R4/R7/R10, `submission-check` + `--autograder-json`) | `teaching-pipeline`, `deck-studio`, `submission-auditor` |
| `scripts/export_lms.py` | Validated Moodle GIFT (legal fraction table), QTI 2.1 (`MAXSCORE` + NCName sanitization), full-course IMS Common Cartridge 1.3 (`--passport` + QTI 1.2 wired into `<organizations>`, `instructor_only/` excluded), `--variants N` A/B forms | `assessment-architect`, `course-publisher` |
| `scripts/render_document.py` | Markdown → DOCX/PDF via Pandoc with auto CJK font detection, `--resource-path`, graceful fallback or `--require-tools` (`rc=3`) | on demand |
| `scripts/build_dashboard.py` | Single-file HTML course dashboard with live Gate 1.5 + Gate 3.5 + content markers, `term_calendar`, `iteration_evidence[]`, dict-safe `iteration_history[]` | `dashboard` mode |
| `scripts/check_registry_consistency.py` | R1–R13 anti-drift linter (SKILL.md ↔ MODE_REGISTRY ↔ `agents/` ↔ manifests ↔ `ARCHITECTURE.md` ↔ `README*` ↔ explicit agent/self-check mounts ↔ `commands/`) | CI |
| `scripts/check_links.py` | Resolves every internal backticked path across repo (including `${CLAUDE_PLUGIN_ROOT}/...` and `evals/`) | CI |
| `scripts/build_codex.py` | Generates sibling Codex distribution (`teaching-skills-codex` v0.3.0): `<=1024`-char balanced EN+ZH router, comprehensive path rewriting, `.codexignore`, safe README install | release; CI |
| `evals/` & `tests/` | Bilingual EN/ZH behavioral & contract regression suite (`evals/run_evals.py`) + unit/mutation tests (`pytest`) across both showcases | CI (`.github/workflows/ci.yml`) |

## 7. Cross-cutting protocols

- **Two-Tier Checkpoints** — `shared/checkpoint_protocol.md`: Tier 1 full 4-block for
  structural/gate/person-affecting decisions; Tier 2 compact 1-line for routine in-stage
  batches; "just proceed" never overrides gates or person-affecting review.
- **Regional Presets** — `shared/regional_presets.md`: `US`, `CN`, `EU-UK`, `custom`
  presets for credit/hour math, C2 weight caps, speech/caption/slide rates, LMS channels,
  and accreditation standards.
- **Honesty markers** — `[NEEDS PROFESSOR INPUT: …]`, `[VERIFY: …]`, `[MATERIAL GAP: …]`,
  `[MANDATED]`, `NOT_EVALUABLE`.
- **AI-era integrity** — `shared/ai_era_integrity.md`: P/D/O + 5-level `L1`–`L5` tiers,
  student AI declaration template, 5-minute sampled oral viva, coding-agent git/diff
  verification, zero AI-detector reliance.
- **Output self-check** — `shared/output_self_check.md`: mounted in every `SKILL.md` to
  catch internal-jargon leaks, broken markers, and student-facing boundary violations.
