#!/usr/bin/env python3
"""Codex sibling-distribution generator.

Reads the canonical Teaching Skills suite and emits a complete OpenAI Codex CLI
package — a single Codex skill that vendors every skill's content and routes to
it by intent, emulating the Claude Code `/ts-*` slash commands as aliases.

Why a generator (not a hand-maintained second copy): the Codex package is a
*build product*. The canonical SKILL.md files stay the single source of truth;
this script reproduces them in Codex layout with no drift.

Usage:
  python3 scripts/build_codex.py [-o dist/teaching-skills-codex] [--date YYYY-MM-DD]

Output is a complete repository tree ready to push to a `teaching-skills-codex`
GitHub repo. Exit codes: 0 = written · 2 = error
"""

import argparse
import datetime
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Independent Codex-package version (tracks the adapter, not the suite).
CODEX_VERSION = "0.3.0"
SUITE_NAME = "teaching-suite"
MAX_ROUTER_DESC_CHARS = 1024

# Directories that are NOT skills (no SKILL.md, or infrastructure).
NON_SKILL_DIRS = {"shared", "scripts", "commands", "docs", "tests", "skills",
                  "examples", "evals", "dist", ".git", ".github", ".claude-plugin"}

# Scripts that travel to Codex (runtime tool-agnostic only — dev linters & generators excluded).
VENDORED_SCRIPTS = [
    "check_passport.py",
    "check_alignment_gate.py",
    "check_quality_gate.py",
    "check_content_markers.py",
    "build_dashboard.py",
    "render_document.py",
    "export_lms.py",
    "analyze_scores.py",
    "ingest_materials.py",
]

CJK_RE = re.compile(r"[\u4e00-\u9fff]")


def sh(*args):
    return subprocess.run(args, cwd=ROOT, capture_output=True, text=True).stdout.strip()


def discover_skills():
    """Skill dirs = top-level dirs containing a SKILL.md."""
    skills = []
    for d in sorted(ROOT.iterdir()):
        if d.is_dir() and d.name not in NON_SKILL_DIRS and (d / "SKILL.md").exists():
            skills.append(d)
    return skills


def frontmatter(skill_md):
    text = skill_md.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    fm = m.group(1) if m else ""
    out = {}
    dm = re.search(r'^description:\s*"?(.*?)"?\s*$', fm, re.M)
    if dm:
        out["description"] = dm.group(1)
    sm = re.search(r"pipeline_stage:\s*(\S+)", fm)
    out["stage"] = sm.group(1) if sm else "support"
    return out


def intent_hint(description):
    """Leading sentence of the description = the human-readable 'when to use' hint."""
    first = re.split(r"(?<=[.!?])\s", description.strip())[0]
    return first.rstrip(".")


def trigger_terms(description):
    """Pull the 'Triggers [on]: ...' tail of a description into a keyword list."""
    m = re.search(r"Triggers(?:\s+on)?:\s*(.+)$", description, re.I)
    if not m:
        return []
    return [t.strip().rstrip(".") for t in m.group(1).split(",") if t.strip()]


def parse_commands():
    """{alias: {skill, mode, desc}} from commands/ts-*.md."""
    cmds = {}
    for f in sorted((ROOT / "commands").glob("ts-*.md")):
        body = f.read_text(encoding="utf-8")
        dm = re.search(r'^description:\s*"?(.*?)"?\s*$', body, re.M)
        sm = re.search(r"Trigger the `([a-z-]+)` skill in `([a-z-]+)` mode", body)
        if sm:
            cmds[f.stem] = {"skill": sm.group(1), "mode": sm.group(2),
                            "desc": dm.group(1).strip() if dm else ""}
    return cmds


def _balanced_trigger_terms(skills, metas, char_budget):
    """Round-robin EN + ZH trigger sampling across ALL skills within char_budget.

    Prevents alphabetical truncation where the last 11+ skills lost all their triggers.
    Guarantees every skill contributes both English and Chinese anchor terms.
    """
    per_skill_en = []
    per_skill_zh = []
    for s in skills:
        terms = trigger_terms(metas[s.name].get("description", ""))
        en = [t for t in terms if not CJK_RE.search(t) and len(t) <= 32]
        zh = [t for t in terms if CJK_RE.search(t) and len(t) <= 16]
        per_skill_en.append(en)
        per_skill_zh.append(zh)

    picked, seen = [], set()
    used = 0

    def try_add(term):
        nonlocal used
        key = term.lower()
        if key in seen:
            return False
        add_len = len(term) + (2 if picked else 0)
        if used + add_len > char_budget:
            return False
        seen.add(key)
        picked.append(term)
        used += add_len
        return True

    # Interleave rounds: 1 EN per skill, then 1 ZH per skill, repeating up to 4 rounds
    for r in range(4):
        progressed = False
        for en_list in per_skill_en:
            if r < len(en_list) and try_add(en_list[r]):
                progressed = True
        for zh_list in per_skill_zh:
            if r < len(zh_list) and try_add(zh_list[r]):
                progressed = True
        if not progressed:
            break
    return picked


# --- emit: router SKILL.md -----------------------------------------------------

def emit_router(skills, cmds):
    metas = {s.name: frontmatter(s / "SKILL.md") for s in skills}
    aliases = sorted(cmds)

    routing_rows = "\n".join(
        f"| {intent_hint(metas[s.name].get('description', s.name))} "
        f"| `ts/{s.name}/WORKFLOW.md` |"
        for s in skills)

    alias_rows = "\n".join(
        f"| `/{a}`, `{a}` | `ts/commands/{a}.md` | `ts/{cmds[a]['skill']}/WORKFLOW.md` "
        f"in `{cmds[a]['mode']}` mode |"
        for a in aliases)

    lead = (
        "University teaching lifecycle suite for Codex: backward course design, lessons, "
        "assessments, rubrics, student mentoring, suspected-misconduct process routing, "
        "submission auditing, reflection, slides, STEM labs, video scripts, publishing, "
        "TA coordination, accreditation, bilingual courseware, and cohort analysis (学情分析). "
        "Supports US/CN/EU-UK presets and /ts-* / ts-* aliases. Triggers on: "
    )
    budget = MAX_ROUTER_DESC_CHARS - len(lead) - 2  # trailing period + safety margin
    terms = _balanced_trigger_terms(skills, metas, budget)
    desc = lead + ", ".join(terms) + "."
    assert len(desc) <= MAX_ROUTER_DESC_CHARS, (
        f"Codex router description ({len(desc)} chars) exceeds {MAX_ROUTER_DESC_CHARS} cap"
    )

    return f"""---
name: {SUITE_NAME}
version: "{CODEX_VERSION}"
description: >
  {desc}
author:
  name: "Jiaxing Yu"
metadata:
  version: "{CODEX_VERSION}"
  upstream_suite: "teaching-skills"
  codex_adapter: true
allowed-tools: Read, Write, Edit, Glob, Grep, WebSearch, Bash(python3 *), Bash(python *)
---

# Teaching Suite for Codex

Codex adapter for the **Teaching Skills** suite (course design → build →
assess → deliver → reflect → improve). The vendored upstream content lives
under `ts/`; route through this file first.

This is the sibling Codex distribution of the Claude Code suite
[`YujxZJCN/teaching-skills`](https://github.com/YujxZJCN/teaching-skills). Same
workflow content, Codex-native packaging.

## First Rule — load lazily, mount agents explicitly

Do **not** load the whole suite by default. Select one workflow, read that
workflow's `ts/<skill>/WORKFLOW.md`, then **explicitly read the required
`ts/<skill>/agents/<role>.md` file before executing that phase/mode** and apply
`ts/shared/output_self_check.md` before every checkpoint. The vendored workflow
entry files are named `WORKFLOW.md` (not `SKILL.md`) so Codex registers only
this one router skill instead of every vendored workflow.

## Non-negotiables (apply in every workflow)

These are the suite's standing rules. Read `ts/shared/checkpoint_protocol.md`,
`ts/shared/output_self_check.md`, `ts/shared/regional_presets.md`, and
`ts/shared/pedagogy_foundations.md` when a task touches them; never violate
them even when reading lazily:

1. **The professor is the pilot.** Surface every consequential default at a
   checkpoint; respect "just proceed" via Tier 2 compact confirmations where
   permitted; never auto-finalize person-affecting output or gates.
2. **No invented context.** Empty learner/institution facts are asked for or
   marked `[NEEDS PROFESSOR INPUT: …]`; uncertain domain claims get `[VERIFY: …]`.
3. **Person-affecting outputs are evidence-bound** (feedback, letters,
   interventions, accommodations, integrity cases): only material the professor
   provided, no invented anecdotes, verify-before-send reminder, and **student
   data never enters the Course Passport** (`ts/shared/course_passport_schema.md`).
4. **Integrity by design, not detection** (`ts/shared/ai_era_integrity.md`): no
   AI-detection tools, ever; all suspected misconduct routes strictly to
   `ts/student-mentor/WORKFLOW.md` (`integrity-case`).
5. **Evidence honesty.** Student evaluations are biased small-N signal, not a score.

## Course Passport & deterministic tooling

State lives in `course_passport.yaml` (`ts/shared/course_passport_schema.md`),
not the conversation. All tool-agnostic scripts travel to Codex — run them when
Python 3 is available:

```bash
python3 ts/scripts/check_passport.py course_passport.yaml                 # schema + id mirrors + PII guard
python3 ts/scripts/check_alignment_gate.py course_passport.yaml           # Gate 1.5 (A1–D3, US/CN/EU-UK presets)
python3 ts/scripts/check_quality_gate.py course_passport.yaml             # Gate 3.5 (Q1/Q2/Q4/T1/T2/T4/W1)
python3 ts/scripts/check_content_markers.py course_passport.yaml --strict # unresolved markers before release
python3 ts/scripts/build_dashboard.py course_passport.yaml                # single-file HTML overview
python3 ts/scripts/render_document.py syllabus.md --to pdf                # DOCX/PDF with CJK auto-detection
python3 ts/scripts/export_lms.py --passport course_passport.yaml --to imscc -o course.imscc
python3 ts/scripts/analyze_scores.py --mode grades grades.csv             # local PII-stripped statistics
python3 ts/scripts/ingest_materials.py --mode syllabus old_syllabus.docx  # brownfield file ingestion/audit
```

## Workflow Router

Choose the workflow by intent, then read its `WORKFLOW.md`:

| User intent | Read first |
|---|---|
{routing_rows}

For a whole-course or multi-stage request ("teach / prepare my course", "new
semester"), start with `ts/teaching-pipeline/WORKFLOW.md`; it orchestrates the
others through the alignment and quality gates.

## Claude-Style Alias Router

Codex does not install Claude slash commands, but this package emulates their
intent. If the request starts with a slash alias (`/ts-exam`) or a plain alias
(`ts-exam`), strip the alias token, read the matching `ts/commands/<alias>.md`
recipe, then route to the workflow below. The `model:` field in any recipe
frontmatter is a Claude hint only — Codex uses the current model.

| Alias | Read recipe | Then route to |
|---|---|---|
{alias_rows}

## What is vendored

`ts/` contains every skill's `WORKFLOW.md` + `agents/` + `references/` +
`templates/`, the `shared/` contracts (passport schema v1.1, regional presets,
gate protocols, pedagogy foundations, AI-era integrity, checkpoint protocol,
output self-check), the tool-agnostic `scripts/` (validators, dashboard,
renderer, LMS exporter, local score analyzer, materials ingestor), the
`commands/` alias recipes, and `MODE_REGISTRY.md`. Dev-only repo linters and
Claude Code plugin loader files are intentionally excluded. See `manifest.json`
for the source commit pin.
"""


def emit_manifest(skills, commit, date):
    return json.dumps({
        "name": SUITE_NAME,
        "version": CODEX_VERSION,
        "adapter_version": CODEX_VERSION,
        "author": {"name": "Jiaxing Yu"},
        "version_file": "VERSION",
        "generated_for": "codex",
        "generated_date": date,
        "source_repositories": [{
            "name": "teaching-skills",
            "url": "https://github.com/YujxZJCN/teaching-skills.git",
            "commit": commit,
            "included_paths": [s.name for s in skills] + [
                "shared",
                "scripts (validators + dashboard + render/LMS + score analysis + ingestion)",
                "commands",
                "MODE_REGISTRY.md",
                "assets/icon.svg",
                "SECURITY.md",
            ],
        }],
        "excluded_patterns": [
            ".git", ".github", ".claude-plugin", "skills/ symlinks",
            "scripts/build_codex.py", "scripts/check_links.py",
            "scripts/check_registry_consistency.py", "tests/", "evals/",
            "examples/showcase/*.html",
        ],
        "rename_rule": "every vendored <skill>/SKILL.md -> ts/<skill>/WORKFLOW.md "
                       "so Codex registers only the root router skill",
    }, indent=2) + "\n"


def emit_plugin_json(date):
    return json.dumps({
        "name": "teaching-skills",
        "version": CODEX_VERSION,
        "description": "Codex-native Teaching Skills suite for university professors: "
                       "course design, lessons, assessment, mentoring, submission "
                       "auditing, reflection, and 8 extension skills (US/CN/EU-UK presets).",
        "author": {"name": "Jiaxing Yu"},
        "homepage": "https://github.com/YujxZJCN/teaching-skills-codex",
        "repository": "https://github.com/YujxZJCN/teaching-skills-codex",
        "license": "MIT",
        "keywords": ["teaching", "higher-education", "course-design", "syllabus",
                     "assessment", "rubric", "pedagogy", "codex"],
        "skills": "./skills/",
        "interface": {
            "displayName": "Teaching Skills",
            "shortDescription": "Course design, lessons, assessment, mentoring, and reflection.",
            "composerIcon": "./assets/icon.svg",
            "longDescription": "Teaching Skills for Codex covers the full university "
                               "teaching lifecycle: backward course design with US/CN/EU-UK "
                               "presets and constructive-alignment gates, lesson building, "
                               "blueprint-first assessment with AI-era integrity audits, "
                               "spec-driven submission auditing, student mentoring, "
                               "local PII-stripped analytics, LMS CC 1.3 packaging, and "
                               "a one-file HTML course dashboard.",
            "developerName": "Jiaxing Yu",
            "category": "Education",
            "capabilities": ["Interactive", "Read", "Write"],
            "websiteURL": "https://github.com/YujxZJCN/teaching-skills-codex",
            "defaultPrompt": [
                "Design a new undergraduate course for 90 students.",
                "Build a blueprint-first midterm exam for my course.",
                "Check these student lab reports against my template.",
            ],
            "brandColor": "#2563EB",
        },
    }, indent=2) + "\n"


def emit_openai_yaml():
    return (
        'interface:\n'
        '  display_name: "Teaching Skills"\n'
        '  short_description: "Teaching lifecycle workflows plus Claude-style ts-* aliases"\n'
        '  brand_color: "#2563EB"\n'
        '  default_prompt: "Use $teaching-suite with ts-course to design a course backward '
        'from learning outcomes."\n'
        '\n'
        'policy:\n'
        '  allow_implicit_invocation: true\n')


def emit_codexignore():
    return (
        ".git/\n"
        ".DS_Store\n"
        "__pycache__/\n"
        "*.pyc\n"
        ".pytest_cache/\n"
        "*.egg-info/\n"
    )


def emit_readme(skills, commit, date):
    n = len(skills)
    install = (
        'python3 "$HOME/.codex/skills/.system/skill-installer/scripts/'
        'install-skill-from-github.py" \\\n'
        '  --repo YujxZJCN/teaching-skills-codex \\\n'
        '  --ref main \\\n'
        f'  --path skills/{SUITE_NAME} \\\n'
        '  --method git')
    return f"""# Teaching Skills for Codex

Codex-native packaging of the **Teaching Skills** suite — the full university
teaching lifecycle (design → build → assess → deliver → reflect → improve)
for OpenAI Codex CLI. This is the sibling Codex distribution of
[Teaching Skills for Claude Code](https://github.com/YujxZJCN/teaching-skills).

This repository vendors the suite as a **single Codex skill** that routes to
{n} workflows by intent:

```text
skills/{SUITE_NAME}/
  SKILL.md            # router (<=1024-char description): intent -> workflow + ts-* aliases
  manifest.json       # adapter metadata + upstream commit pin
  VERSION
  agents/openai.yaml
  ts/                 # vendored content (each upstream SKILL.md -> WORKFLOW.md)
    <{n} skills>/WORKFLOW.md + agents/ references/ templates/
    shared/ scripts/ commands/ MODE_REGISTRY.md
```

> Generated, not hand-edited. The canonical source is the Claude Code repo; this
> package is reproduced by `scripts/build_codex.py` there, with no drift. Do not
> edit files here directly — change the upstream suite and regenerate.

## Which repo do I want?

- **Claude Code** (CLI / VS Code / JetBrains): use
  [`YujxZJCN/teaching-skills`](https://github.com/YujxZJCN/teaching-skills) —
  native skills, `/plugin` install, `/ts-*` slash commands.
- **Codex CLI**: use this repo — the single-suite Codex skill with `ts-*` aliases.

## Install or update

Install the skill from this repo with the Codex skill installer:

```bash
{install}
```

To update an existing installation safely, move the old directory aside as a backup
(or delete it via your file manager) before rerunning the installer:

```bash
mv "$HOME/.codex/skills/{SUITE_NAME}" "$HOME/.codex/skills/{SUITE_NAME}.bak-$(date +%Y%m%d)"
{install}
```

On macOS / most Linux, Python 3 is `python3`. If your only `python` is Python 3,
substitute it.

## Use

Ask in natural language ("design a course on machine learning for 90 students",
"帮我设计一门中国高校 16 周的数据结构课程"), or use a Claude-style alias as a mode
shortcut: `ts-course`, `ts-exam`, `ts-rubric`, `ts-feedback`, `ts-case`,
`ts-grades`, `ts-cohort`, `ts-dashboard`, and more. The router
(`skills/{SUITE_NAME}/SKILL.md`) dispatches to the right workflow and enforces
the suite's non-negotiables.

The deterministic tooling travels too (runnable from any course directory after install):

```bash
python3 "$HOME/.codex/skills/{SUITE_NAME}/ts/scripts/check_passport.py" course_passport.yaml
python3 "$HOME/.codex/skills/{SUITE_NAME}/ts/scripts/check_alignment_gate.py" course_passport.yaml
python3 "$HOME/.codex/skills/{SUITE_NAME}/ts/scripts/check_quality_gate.py" course_passport.yaml
python3 "$HOME/.codex/skills/{SUITE_NAME}/ts/scripts/build_dashboard.py" course_passport.yaml
python3 "$HOME/.codex/skills/{SUITE_NAME}/ts/scripts/analyze_scores.py" --mode grades grades.csv
python3 "$HOME/.codex/skills/{SUITE_NAME}/ts/scripts/ingest_materials.py" --mode syllabus old_syllabus.docx
```

## Versioning

Codex package `{CODEX_VERSION}`. Vendored from
`YujxZJCN/teaching-skills@{commit[:12]}` on {date}. The package version tracks
the adapter independently of the upstream suite version; see `manifest.json`.

## License

MIT — same as the upstream suite. Architecture inspired by
[academic-research-skills](https://github.com/Imbad0202/academic-research-skills)
and its Codex sibling.
"""


# --- comprehensive path rewriting (keep ALL vendored refs valid in ts/) -------

OWN_DIR_SEGMENTS = {"templates", "references", "agents"}
ROOT_SEGMENTS = {"shared", "scripts"}


def rewrite_refs(text, owner_skill, skill_names):
    """Rewrite ALL repo-relative and plugin-root-relative path references in a vendored
    markdown file to the suite-root-relative `ts/...` form — including inside backticked
    commands with spaces, fenced code blocks, and bare prose path tokens.
    """
    vendored_scripts = set(VENDORED_SCRIPTS)
    skill_alt = "|".join(re.escape(s) for s in sorted(skill_names, key=len, reverse=True))

    # 1. Strip ${CLAUDE_PLUGIN_ROOT}/ or ../ before known suite prefixes so step 2 rewrites cleanly
    text = re.sub(
        r"(?:\$\{CLAUDE_PLUGIN_ROOT\}/|\.\./)(?=(?:shared|scripts|" + skill_alt + r")/)",
        "",
        text,
    )

    # 2. Rewrite any path token not preceded by URL scheme, alphanumeric/slash/dot, or `ts/`
    path_pat = re.compile(
        r"(?<![A-Za-z0-9_/:.-])"
        r"((?:" + skill_alt + r"|shared|scripts|templates|references|agents)"
        r"/[A-Za-z0-9_./<>-]*[A-Za-z0-9_>/-])"
    )

    def repl_path(m):
        token = m.group(1)
        start = m.start()
        # Skip if already inside ts/... or part of a URL (:// earlier in same token)
        prefix = text[max(0, start - 6):start]
        if prefix.endswith("ts/") or "://" in prefix:
            return token
        first, rest = token.split("/", 1)
        # Skip non-file prose like "agents/ references/" trailing bare dirs unless valid
        if first in skill_names:
            if rest == "SKILL.md":
                rest = "WORKFLOW.md"
            return f"ts/{first}/{rest}"
        if first == "shared":
            return f"ts/shared/{rest}"
        if first == "scripts":
            fname = rest.split("/")[0]
            # Only rewrite scripts that are actually vendored (leave dev-only generator mentions alone)
            if fname in vendored_scripts or "<" in fname or "*" in fname:
                return f"ts/scripts/{rest}"
            return token
        if first in OWN_DIR_SEGMENTS and owner_skill:
            # Verify not a generic runtime path like templates/foo when it's a directory listing
            return f"ts/{owner_skill}/{token}"
        return token

    text = path_pat.sub(repl_path, text)

    # 3. Rewrite standalone MODE_REGISTRY.md references
    text = re.sub(r"(?<![A-Za-z0-9_/:.-])(?<!ts/)MODE_REGISTRY\.md\b", "ts/MODE_REGISTRY.md", text)

    # 4. Rewrite bare `SKILL.md` or prose SKILL.md references to WORKFLOW.md inside vendored docs
    text = re.sub(r"(?<![A-Za-z0-9_/-])SKILL\.md\b", "WORKFLOW.md", text)

    return text


def copy_skill(skill_dir, dest, skill_names):
    """Copy a skill dir, renaming SKILL.md -> WORKFLOW.md and rewriting path refs."""
    owner = skill_dir.name
    for src in skill_dir.rglob("*"):
        if src.is_dir() or ".git" in src.parts:
            continue
        rel = src.relative_to(skill_dir)
        target = dest / rel
        if src.name == "SKILL.md":
            target = dest / rel.parent / "WORKFLOW.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        if src.suffix == ".md":
            target.write_text(
                rewrite_refs(src.read_text(encoding="utf-8"), owner, skill_names),
                encoding="utf-8")
        else:
            shutil.copy2(src, target)


def copy_tree_rewritten(src_dir, dest_dir, skill_names, owner=None):
    """Copy a directory, rewriting path refs in .md files."""
    for src in src_dir.rglob("*"):
        if src.is_dir() or ".git" in src.parts:
            continue
        target = dest_dir / src.relative_to(src_dir)
        target.parent.mkdir(parents=True, exist_ok=True)
        if src.suffix == ".md":
            target.write_text(
                rewrite_refs(src.read_text(encoding="utf-8"), owner, skill_names),
                encoding="utf-8")
        else:
            shutil.copy2(src, target)


def build(out_dir, date=None):
    commit = sh("git", "rev-parse", "HEAD") or "unknown"
    date = date or datetime.date.today().isoformat()
    skills = discover_skills()
    cmds = parse_commands()

    out = Path(out_dir)
    if out.exists():
        for child in out.iterdir():
            if child.name == ".git":
                continue
            shutil.rmtree(child) if child.is_dir() else child.unlink()
    suite = out / "skills" / SUITE_NAME
    ts = suite / "ts"
    (suite / "agents").mkdir(parents=True, exist_ok=True)
    ts.mkdir(parents=True, exist_ok=True)

    # router + manifests + version
    (suite / "SKILL.md").write_text(emit_router(skills, cmds), encoding="utf-8")
    (suite / "manifest.json").write_text(emit_manifest(skills, commit, date), encoding="utf-8")
    (suite / "VERSION").write_text(CODEX_VERSION + "\n", encoding="utf-8")
    (suite / "agents" / "openai.yaml").write_text(emit_openai_yaml(), encoding="utf-8")

    skill_names = {s.name for s in skills}

    # vendored skills (SKILL.md -> WORKFLOW.md, path refs rewritten)
    for s in skills:
        copy_skill(s, ts / s.name, skill_names)

    # shared/, commands/, MODE_REGISTRY (path refs rewritten)
    copy_tree_rewritten(ROOT / "shared", ts / "shared", skill_names)
    copy_tree_rewritten(ROOT / "commands", ts / "commands", skill_names)
    (ts / "MODE_REGISTRY.md").write_text(
        rewrite_refs((ROOT / "MODE_REGISTRY.md").read_text(encoding="utf-8"), None, skill_names),
        encoding="utf-8")

    # tool-agnostic runtime scripts only
    (ts / "scripts").mkdir(exist_ok=True)
    for name in VENDORED_SCRIPTS:
        shutil.copy2(ROOT / "scripts" / name, ts / "scripts" / name)

    # repo-level files
    (out / ".codex-plugin").mkdir(exist_ok=True)
    (out / ".codex-plugin" / "plugin.json").write_text(emit_plugin_json(date), encoding="utf-8")
    (out / ".codexignore").write_text(emit_codexignore(), encoding="utf-8")
    (out / ".gitignore").write_text("__pycache__/\n*.py[cod]\n.pytest_cache/\n.DS_Store\n", encoding="utf-8")
    (out / "README.md").write_text(emit_readme(skills, commit, date), encoding="utf-8")
    (out / "VERSION").write_text(CODEX_VERSION + "\n", encoding="utf-8")
    (out / "assets").mkdir(exist_ok=True)
    shutil.copy2(ROOT / "assets" / "icon.svg", out / "assets" / "icon.svg")
    shutil.copy2(ROOT / "SECURITY.md", out / "SECURITY.md")
    if (ROOT / "LICENSE").exists():
        shutil.copy2(ROOT / "LICENSE", out / "LICENSE")

    return out, skills, cmds


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("-o", "--out", default=str(ROOT / "dist" / "teaching-skills-codex"))
    ap.add_argument("--date", default=None)
    args = ap.parse_args(argv)
    try:
        out, skills, cmds = build(args.out, args.date)
    except Exception as ex:
        print(f"error: {type(ex).__name__}: {ex}", file=sys.stderr)
        return 2
    print(f"codex package written: {out}")
    print(f"  {len(skills)} skills vendored, {len(cmds)} aliases routed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
