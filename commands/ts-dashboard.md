---
description: "Generate single-file HTML course dashboard / 生成单文件HTML课程总览看板"
argument-hint: "[path/to/course_passport.yaml]"
---

Trigger the `teaching-pipeline` skill in `dashboard` mode. Runs `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/build_dashboard.py <passport>` to generate `course_dashboard.html` next to the passport with live Gate 1.5/3.5 checks, content markers, calendar, alignment matrix, and clickable local links.

User arguments: $ARGUMENTS

Mode reference: `MODE_REGISTRY.md`. Skill entry: `teaching-pipeline/SKILL.md`.
