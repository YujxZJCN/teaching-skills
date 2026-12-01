---
description: "Blueprint-first exam construction + verified key / 蓝图先行出题与验证答案"
argument-hint: "[exam scope, duration, A/B forms or LMS export format]"
---

Trigger the `assessment-architect` skill in `exam` mode. Test blueprint (confirmed at a checkpoint BEFORE items are written) → items → independently solved answer key (with Python/SymPy check for STEM) → AI-resilience review → logistics and optional `${CLAUDE_PLUGIN_ROOT}/scripts/export_lms.py` export.

User arguments: $ARGUMENTS

Mode reference: `MODE_REGISTRY.md`. Skill entry: `assessment-architect/SKILL.md`.
