# Quickstart

## 1. Install

```text
/plugin marketplace add YujxZJCN/teaching-skills
/plugin install teaching-skills
```

or clone + symlink the skill directories into `~/.claude/skills/`.

## 2. Your first session — a new course in ~30 minutes of your attention

Say (in English or Chinese, optionally naming your regional preset `US`, `CN`, or `EU-UK`):

```
I'm teaching "Introduction to Machine Learning" next semester.
Undergraduate, 3rd year, about 90 students, 16 weeks, 3 hours/week, in person, region_preset: US.
Run the full pipeline.
```

Or if you **already have a syllabus** (`.docx`, `.pdf`, or `.md`):

```
/ts-midentry path/to/existing_syllabus.pdf
```

What happens, and where your attention goes:

1. **Stage 0 — Context.** A few questions you can answer in one message (who are these
   students, what do they struggle with, regional preset `US` / `CN` / `EU-UK`, grading model
   `weighted` vs `specs` / `mastery` / `contract`). This creates `course_passport.yaml`.
2. **Stage 1 — Design.** You'll see 3–8 draft learning outcomes **with an alternative
   set** when the design genuinely forks. This is the highest-leverage checkpoint — spend
   your attention here. Then assessment plan (types, weights or specs bundles, P/D/O +
   L1–L5 AI tiers), week-by-week arc, and syllabus with `[NEEDS PROFESSOR INPUT]` markers
   for institutional policies.
3. **Gate 1.5.** Deterministic alignment audit via `scripts/check_alignment_gate.py`.
   BLOCK findings loop back (max 3 rounds); advisory warnings can be dismissed or resolved
   with a logged reason.
4. **Stages 2–3.** Choose build-ahead depth ("build weeks 1–3 now, rest just-in-time").
   Exams start from a confirmed test blueprint **before** any item is written, with
   independent answer-key verification (and Python/SymPy checks for STEM), optional A/B
   variants, and LMS export via `scripts/export_lms.py`.
5. **Gate 3.5.** Deterministic quality check (`check_quality_gate.py` + `check_content_markers.py`)
   for AI policy, integrity audit, TILT transparency, accessibility, and workload.

During the semester:
- `/ts-status` or `"week 5 — what's due?"`
- `/ts-weekly 5` for the week's student bulletin (draft only)
- `/ts-studyguide "Weeks 1–7"` before the midterm
- `/ts-feedback` / `/ts-audit` for student work; `/ts-case` if you suspect academic misconduct
- `/ts-midcourse` at 30%–45% of the term while there is still time to adjust

After finals:
- `/ts-grades grades.csv` and `/ts-evals evals.csv` run local Python analytics (`analyze_scores.py`)
  that strip PII automatically and stage aggregate findings into `iteration_evidence[]`.
- Stage 6 (`iteration_coach_agent`) compiles `iteration_history[]` → next term, `new-term`
  re-enters Stage 1 with the evidence attached.

## 3. Standalone commands (no pipeline required)

| You say | You get |
|---------|---------|
| `/ts-outcomes` "…for a graduate seminar on X" | Bloom/domain-tagged outcome set |
| `/ts-syllabus` · `/ts-async` | Syllabus or online/hybrid adaptation |
| `/ts-lesson` · `/ts-activities` · `/ts-studyguide` | Class-meeting package, activity, or student exam review guide |
| `/ts-exam` · `/ts-rubric` · `/ts-group` | Blueprint-first exam, rubric, or CATME group project |
| `/ts-integrity` "audit my take-home final" | L1–L5 AI-resilience audit + declaration/viva redesign options |
| `/ts-grades grades.csv` · `/ts-cohort diag.csv` | Local PII-stripped grade/cohort analytics (`analyze_scores.py`) |
| `/ts-spec` · `/ts-audit` | Submission Spec + deterministic/quoted submission audit |
| `/ts-feedback` · `/ts-letter` · `/ts-case` | Evidence-bound feedback, `[C#]`-traced letter, or misconduct process record |
| `/ts-deck` · `/ts-restyle slides.pptx` · `/ts-lab` | Rendered slides, `.pptx` audit+rebuild, or executable STEM lab |
| `/ts-evals evals.csv` · `/ts-statement` | Bias-caveated eval analysis or elicited teaching philosophy |
| `/ts-dashboard` | Single-file HTML course overview with live gates & local links |

## 4. Three habits that make it work

- **Answer the intake questions once, well.** The passport remembers your `region_preset`,
  `grading_model`, and learner profile so you won't be asked twice.
- **Push back at checkpoints.** Agents hold their flags only when evidence warrants; your
  discipline and institutional context win, and the resolution is logged either way.
- **Use the local Python tools for real data.** Pass CSV/XLSX exports to `analyze_scores.py`
  and existing `.docx`/`.pptx`/`.pdf` files to `ingest_materials.py` instead of pasting raw
  student rosters into chat.
