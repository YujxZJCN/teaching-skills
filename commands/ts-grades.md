---
description: "Aggregate grade distribution, cutoffs & curve what-ifs / 成绩分布与区分度分析"
argument-hint: "[path/to/grades.csv|xlsx, region preset (US/CN/EU-UK)]"
---

Trigger the `assessment-architect` skill in `grade-analysis` mode. Runs `${CLAUDE_PLUGIN_ROOT}/scripts/analyze_scores.py --mode grades` (stripping PII automatically) for aggregate grade distributions, shape diagnostics, and cutoff/curve what-ifs; stages findings to `iteration_evidence[]` only.

User arguments: $ARGUMENTS

Mode reference: `MODE_REGISTRY.md`. Skill entry: `assessment-architect/SKILL.md`.
