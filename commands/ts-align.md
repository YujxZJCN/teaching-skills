---
description: "Read-only constructive-alignment audit (Gate 1.5) / 教学一致性对齐检查"
argument-hint: "[path/to/course_passport.yaml]"
---

Trigger the `course-designer` skill in `align-check` mode. Runs `${CLAUDE_PLUGIN_ROOT}/scripts/check_alignment_gate.py` plus read-only Alignment Gate audit over the course design (`shared/alignment_gate_protocol.md`).

User arguments: $ARGUMENTS

Mode reference: `MODE_REGISTRY.md`. Skill entry: `course-designer/SKILL.md`.
