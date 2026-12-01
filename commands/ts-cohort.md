---
description: "Aggregate cohort readiness profile (via analyze_scores.py) / 班级学情画像分析"
argument-hint: "[path/to/diagnostic_results.csv|xlsx, enrollment N]"
---

Trigger the `cohort-analyst` skill in `cohort-profile` mode. Runs `${CLAUDE_PLUGIN_ROOT}/scripts/analyze_scores.py --mode cohort` (auto-stripping PII) to produce an aggregate readiness profile with mandatory caveats and verbatim `learner_profile.cohort_evidence[]` proposal.

User arguments: $ARGUMENTS

Mode reference: `MODE_REGISTRY.md`. Skill entry: `cohort-analyst/SKILL.md`.
