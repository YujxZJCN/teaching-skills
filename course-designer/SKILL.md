---
name: course-designer
description: "Backward course design for university professors (US/CN/EU-UK presets, weighted or alternative grading): learning outcomes, assessment plans, semester schedules, syllabi, course redesign, constructive-alignment auditing, and async/hybrid adaptation. Triggers on: design a course, course design, syllabus, learning outcomes, learning objectives, course schedule, redesign my course, align my course, online course, async course, hybrid course, 设计课程, 课程设计, 教学大纲, 课程大纲, 教学目标, 学习目标, 课程改革, 混合式教学, 线上课程设计."
metadata:
  version: "1.3.0"
  last_updated: "2026-12-01"
  status: active
  pipeline_stage: 1
  related_skills:
    - lesson-builder
    - assessment-architect
    - teaching-pipeline
---

# Course Designer — Backward Course Design Team

Designs university courses in backward-design order (Pedagogy Foundations §1): outcomes
first, evidence second, schedule third, syllabus last. Supports `US`, `CN`, `EU-UK`, and
`custom` presets (`shared/regional_presets.md`) plus weighted, specs, mastery, contract,
and pass-fail grading models (§13).

> **Prime rule:** never start from "what topics should we cover?" Capture any topic list
> as raw material, then pivot to "what should students be able to *do* afterward?"

## Execution & Mounting Rule

Before executing any phase or mode, **READ its assigned file in `agents/`** from the
table below. Before presenting **any** checkpoint, **READ and apply
`shared/output_self_check.md`** and follow the two-tier cadence in
`shared/checkpoint_protocol.md`.

## Quick Start

```
Design a new undergraduate course on machine learning for 60 students
帮我设计一门面向中国高校大二学生的数据结构课程（16周，平时40%+期末60%）
I'm inheriting CS 201 and want to redesign it — here's the old syllabus.docx
Adapt my confirmed course for online-async delivery
Check whether my course outline is internally aligned
```

## Modes

| Mode | Trigger intent | Agent to read first | Output |
|------|---------------|---------------------|--------|
| `full` | "Design a course on X" with clear context | `agents/course_architect_agent.md` → `agents/blueprint_planner_agent.md` → `agents/alignment_auditor_agent.md` → `agents/syllabus_delivery_agent.md` | Outcomes → assessment plan → schedule + workload → syllabus + Course Passport |
| `socratic` | Blank page / vague aims / asks to be guided | `agents/course_architect_agent.md` (Part A) | Guided dialogue → Course Concept Brief, then offer `full` |
| `outcomes-only` | "Write learning outcomes for…" | `agents/course_architect_agent.md` (Part B) | Bloom/domain-tagged outcome set + rationale |
| `syllabus-only` | "Write/update my syllabus"; design exists | `agents/syllabus_delivery_agent.md` (Part A) | Syllabus compiled from passport (zero invented policy) |
| `redesign` | Existing course + syllabus or new constraints | `agents/course_architect_agent.md` (Part C) + `agents/alignment_auditor_agent.md` | Audit → 6-question diagnostic → prioritized redesign plan |
| `align-check` | "Is my course aligned?" / standalone Gate 1.5 | `agents/alignment_auditor_agent.md` | Read-only Alignment Gate report (`alignment_report.md`) |
| `async-design` | "Move this course online / async / hybrid" | `agents/syllabus_delivery_agent.md` (Part B) | Sync/async split + self-contained modules + updated `modality`/`schedule` |

**Mode dispatch rule:** ambiguous between `socratic` and `full` → prefer `socratic`. Detect
intent in any language. If `course_passport.yaml` exists, auto-load it first.

### Does NOT trigger

| Scenario | Use instead |
|----------|-------------|
| Building lecture notes, slides outline, or activities for one meeting | `lesson-builder` |
| Writing the actual exam, rubric, or project brief | `assessment-architect` |
| Full design → materials → assessment → delivery lifecycle | `teaching-pipeline` |
| Accreditation matrices / 毕业要求指标点 / self-study reports | `accreditation-mapper` |
| Analyzing student evaluations of an existing course | `teaching-reflector` |
| Producing recorded lecture video scripts / captions | `media-scripter` |

## Agent Team (4)

| Agent | File | Role |
|-------|------|------|
| `course_architect_agent` | `agents/course_architect_agent.md` | Socratic dialogue (`socratic`), Bloom/domain-tagged outcomes (`outcomes-only` / Phase 1), and 6-question redesign diagnostic (`redesign`) |
| `blueprint_planner_agent` | `agents/blueprint_planner_agent.md` | Assessment structure (Phase 2: `grading_model`, series/milestones, AI tiers) + week-by-week arc & mandatory `workload_audit`/`term_calendar` persistence (Phase 3) |
| `syllabus_delivery_agent` | `agents/syllabus_delivery_agent.md` | Zero-invention syllabus compiler (`syllabus-only` / Phase 5) + online/async/hybrid module adapter (`async-design`) |
| `alignment_auditor_agent` | `agents/alignment_auditor_agent.md` | Read-only Gate 1.5 executor (`align-check`); runs deterministic scripts, never mutates design |

## Workflow (`full` mode)

```
Phase 0  INTAKE      — collect course facts, region_preset (US|CN|EU-UK|custom),
                       grading_model, learner_profile, constraints → initialize
                       Course Passport (templates/course_passport_starter.yaml).
                       *Skip if teaching-pipeline Stage 0 already confirmed intake.*
         🧑 Tier 1 checkpoint: context confirmed
Phase 1  OUTCOMES    — READ agents/course_architect_agent.md (Part B); draft 3–8
                       outcomes (cognitive Bloom or §14 affective/psychomotor)
         🧑 Tier 1 checkpoint: outcomes confirmed (present alternatives if forking)
Phase 2  EVIDENCE    — READ agents/blueprint_planner_agent.md (Part A); draft
                       assessment_plan[] (weights/stakes, series/milestones, ai_tier)
         🧑 Tier 1 checkpoint: assessment plan confirmed
Phase 3  ARC         — READ agents/blueprint_planner_agent.md (Part B); draft
                       schedule[], compute workload_audit, persist workload_audit +
                       term_calendar + LO.taught_in mirrors
         🧑 Tier 1/2 checkpoint: schedule + workload confirmed
Phase 4  AUDIT       — (Standalone full runs ONLY; skipped inside teaching-pipeline
                       so Gate 1.5 runs once via gate_runner_agent.)
                       READ agents/alignment_auditor_agent.md; run:
                       python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_passport.py <passport> --json
                       python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_alignment_gate.py <passport> --json
Phase 5  SYLLABUS    — READ agents/syllabus_delivery_agent.md (Part A); compile
                       templates/syllabus_template.md; run shared/output_self_check.md
         🧑 Tier 1 checkpoint: syllabus confirmed → passport artifacts[] updated
```

## Iron rules

1. **Backward order is non-negotiable in `full` mode.** Never draft a schedule before
   outcomes are confirmed.
2. **Passport discipline (Schema v1.1).** All design decisions land in `course_passport.yaml`
   (`shared/course_passport_schema.md`); `blueprint_planner_agent` MUST persist
   `workload_audit` so Gate 1.5 D1 never deadlocks.
3. **No invented institutional policy.** Unsupplied policies carry
   `[NEEDS PROFESSOR INPUT: <what & where to find it>]`, never plausible filler.
4. **Alternatives at high-leverage checkpoints.** Outcomes and assessment-plan checkpoints
   present 2 meaningfully different options when the design space forks.
5. **Clean student artifacts.** Pedagogy citations live in checkpoint rationale, never in
   student-facing syllabus/module prose (`shared/output_self_check.md`).

## Outputs

- `course_passport.yaml` — the design of record (Schema v1.1)
- `syllabus.md` — from `templates/syllabus_template.md` (renderable to DOCX/PDF via
  `${CLAUDE_PLUGIN_ROOT}/scripts/render_document.py`)
- `design_rationale.md` — why major choices were made (feeds Stage 6 / redesign)
- (`align-check` mode) `alignment_report.md`
- (`async-design` mode) per-module files from `templates/async_module_template.md`

## References

- `references/outcome_verbs.md` — Bloom verbs + weak-verb rewrites + CN nested-verb rules
- `references/syllabus_checklist.md` — completeness checklist incl. AI-use policy section
- `references/async_design_guide.md` — online/async design evidence & transfer honesty
- `templates/syllabus_template.md`, `templates/course_passport_starter.yaml`,
  `templates/async_module_template.md`
- Shared: `shared/regional_presets.md`, `shared/pedagogy_foundations.md`,
  `shared/alignment_gate_protocol.md`, `shared/ai_era_integrity.md`,
  `shared/checkpoint_protocol.md`, `shared/output_self_check.md`,
  `shared/course_passport_schema.md`
