# Teaching Skills — Bilingual Evaluation Suite (`evals/`)

Deterministic EN/ZH behavioral, trigger-disambiguation, guardrail, and localization
regression suite. Runs locally and in CI (`python3 evals/run_evals.py`, also invoked by
`tests/test_evals.py`).

## Coverage

- **20 Bilingual Trigger & Disambiguation Cases (`TR-01`–`TR-20`):** verifies EN/ZH routing
  and disambiguation between colliding terms (`试卷参考答案` vs `实验参考答案`, `课程讲义` vs
  `PPT讲义`, `视频讲稿` vs `教案`, `抄袭/作弊/plagiarism` → `student-mentor`, `培养方案矩阵` →
  `accreditation-mapper`, `复习指南` → `lesson-builder`, `微信群公告` → `course-publisher`, etc.).
- **7 Contract Guardrails (`C-01`–`C-07`):** `integrity-case` anti-bypass, single-writer
  `iteration_history[]`, `cohort-analyst` two-tier grouping boundary, `lab-forge`
  `instructor_only/` isolation, explicit agent + `output_self_check.md` mounting across all
  15 skills, command `$ARGUMENTS` pass-through, zero AI-detector endorsements.
- **9 Executable Behavioral Cases (`B-01`–`B-09`):** `US`/`CN`/`EU-UK` C2 caps, CN
  nested-verb vs bare weak-verb B1 check, `specs` + `weight: null` + non-cognitive domains,
  P11 PII blocking (int/CN/artifacts + date exemption), Q4 EN/ZH negation + T4/D2 snapshot
  drift, `analyze_scores.py` zero-PII leak, full-course `.imscc` QTI 1.2 + secret exclusion,
  and Codex router `<=1024`-char budget + balanced triggers.
