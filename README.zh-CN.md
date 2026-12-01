[English](README.md) | 简体中文

# Claude Code 教学技能套件（Teaching Skills）

一套面向高校教师的完整 Claude Code 技能套件，覆盖教学全生命周期：**设计 → 构建 → 评估 → 实施 → 反思 → 改进**。

15 个技能 · 90 种模式 · 44 个智能体协同 · 2 道可执行门控 · 1 份课程护照（支持 US / CN / EU-UK 区域预设）

> **AI 是你的助教，不是你的替代者。** 这套工具不会替你教书。它接手的是结构性工作和琐碎的苦活——起草学习成果、先建蓝图再出试卷、机器校验教学一致性、本地 Python 脱敏统计成绩与评教、打包全课程 LMS 归档——好让你专注于真正非你不可的事情：精通你的学科、了解你的学生、判断什么才重要。每一个有分量的决定，都会经过检查点，由你亲自拍板。

本套件的架构受 [Academic Research Skills](https://github.com/Imbad0202/academic-research-skills)
（Cheng-I Wu）启发——它是本套件在科研侧的姊妹项目。如果你同时也写论文，两者可以衔接：
`teaching-reflector` 的 SoTL（教学学术）模式可直接交棒给 ARS 的 `deep-research` 与 `academic-paper` 技能。

## 安装

**插件方式（推荐）：**

```text
/plugin marketplace add YujxZJCN/teaching-skills
/plugin install teaching-skills
```

**手动安装：**克隆本仓库，将各技能目录软链接到
`~/.claude/skills/`（或项目内的 `.claude/skills/`）。

**验证安装：**在包含 `course_passport.yaml` 的目录下运行 `/ts-status`，或直接说一句：
*「为 60 名大二学生设计一门关于 X 的新课程（中国高校预设 CN，48 学时，期末占比不超过 60%）。」*

## 按任务速查入口

| 你现在要做的事 | 快捷命令 / 说一句话 |
|----------------|---------------------|
| 从零备一门新课（全流程） | `/ts-full` 或「帮我按完整流程设计这门新课」 |
| 已有大纲（`.docx`/`.pdf`/`.md`），中途接入 | `/ts-midentry path/to/syllabus.docx` |
| 准备下周课程或学生考前复习指南 | `/ts-lesson` · `/ts-activities` · `/ts-studyguide` |
| 蓝图先行出试卷（支持 A/B 卷、SymPy 验算、LMS 导出） | `/ts-exam` · `/ts-rubric` · `/ts-integrity` |
| 本地脱敏分析成绩 / 学情 / 助教一致性 / 评教 | `/ts-grades` · `/ts-cohort` · `/ts-calibrate` · `/ts-evals` |
| 按规范审查作业或重构已有 PPT 课件 | `/ts-spec` · `/ts-audit` · `/ts-restyle slides.pptx` |
| 审慎起草涉个人文书（仅草稿，绝不入护照） | `/ts-feedback` · `/ts-letter` · `/ts-case`（疑似抄袭作弊流程） |
| 发布通知（邮件 / 微信群公告）或整门课归档看板 | `/ts-announce` · `/ts-weekly` · `/ts-dashboard` |

## 技能一览

| 技能 | 阶段 | 功能说明 |
|-------|-------|--------------|
| **course-designer**（课程设计） | 1 设计 | 反向设计（支持 US/CN/EU-UK 预设、加权或等级/掌握度评分）：学习目标（支持 CN 教务处嵌套动词写法）→ 评估方案 → 学期进度 → 教学大纲、课程改革、一致性审查、混合式/线上设计。 |
| **lesson-builder**（课时构建） | 2 构建 | 课时计划、讲义、幻灯片提纲、主动学习活动、教学案例、讨论引导、翻转课堂、学生考前复习指南与公式卡。 |
| **assessment-architect**（考核设计） | 3 评估 | 蓝图先行试卷（含 A/B 卷与 Python/SymPy 验算）、评分量表、TILT 任务书、小组作业与 CATME 同伴互评、AI 诚信审查（L1–L5）、试题与成绩分析（`analyze_scores.py`）、合理便利调整。 |
| **student-mentor**（学生指导） | 4 实施 | 循证评语、学业困难干预、先访谈后起草的推荐信（含 `[C#]` 溯源附录）、棘手邮件、答疑准备、导师计划、疑似学术不端合规路由（`integrity-case`）。 |
| **submission-auditor**（作业审查） | 4 实施 | 规范驱动提交检查（`ingest_materials.py` + `lab-forge` 自动评分 JSON）：编译模板/量表为提交规范、单份或批量审查、每生草稿（不写入护照）+ 匿名全班共性报告。 |
| **teaching-reflector**（教学反思） | 5 反思 | 偏差诚实的评教分析（`analyze_scores.py`，含国内「评教后查成绩」直线勾选检测）、期中反馈（学期 30%–45%）、同行听课、教学档案（支持教学创新大赛/一流课程）、教学陈述、SoTL 设计。 |
| **teaching-pipeline**（教学流水线） | 编排器 | 基于课程护照运行 Stage 0 → 6 全流程、大纲中途导入、两道可执行门控、每周循环、单文件 HTML 看板、Stage 6 唯一写入 `iteration_history[]`。 |

**扩展技能** —— 制作、运维与合规层；每个技能都可独立使用，流水线按需调度：

| 技能 | 阶段 | 功能说明 |
|-------|-------|--------------|
| **deck-studio**（幻灯片工坊） | 2 | 真正渲染幻灯片（Marp/Pandoc/Beamer/python-pptx），WCAG 主题、代码生成图表、讲义、已有 `.pptx`/`.md` 审查重构（`ingest_materials.py`）、学术海报。绝不伪造渲染。 |
| **lab-forge**（实验锻造） | 2 | 可执行 STEM 实验：TILT 实验指导书、每生独立合成数据集（真值隔离在 `instructor_only/ground_truth.md`）、起步代码、对接 `submission-auditor` 的自动评分器、独立运行验证的参考答案。 |
| **media-scripter**（媒体脚本） | 2 | 录播媒体脚本（中英文语速与字幕字数预设）：6–9 分钟微课讲稿、分镜脚本、系列节目、字幕与逐字稿清理、播客音频改编。 |
| **course-publisher**（课程发布） | 4 | 基于课程护照生成学生沟通与整门课发布包：通知（邮件/微信群/QQ群公告）、周报、静态课程网站、完整 IMS CC 1.3 打包（`export_lms.py --passport --to imscc`）与多平台上传清单（含雨课堂/超星/PTA/头歌）、持续更新 FAQ。 |
| **ta-coordinator**（助教协调） | 4 | 教学团队运营：助教手册、评分校准会（`analyze_scores.py --mode ta`）、按工时均衡分工、周会纪要与决策日志、跨助教一致性分析（不做排名榜）。 |
| **accreditation-mapper**（认证映射） | 1 | 面向专业认证（含 2024 版工程教育认证 11 条毕业要求、本科审核评估、ABET、AACSB、EU-UK ESG/EUR-ACE/QAA）：目标矩阵（`CLAIMED`/`EVIDENCED`/`HOLLOW`）、证据索引、差距分析、诚实封顶的自评草稿。 |
| **bilingual-courseware**（双语课件） | 支持 | 术语严格受控的双语材料（默认 EN⇄简体中文，支持任意语种对）：教师确认术语表、受术语表约束翻译、双语同步与三方漂移报告、只读术语审查。 |
| **cohort-analyst**（学情分析） | 支持 | 学情分析：无分前测设计、班级学情画像（`analyze_scores.py --mode cohort` 自动脱敏）、课时校准、双层边界循证分组。只写入聚合统计——涉及具体学生一律转交 `student-mentor`。 |

## 流水线

```
Stage 0 CONTEXT  → 初始化课程护照 v1.1（或 /ts-midentry 导入）     🧑 Tier 1
Stage 1 DESIGN   → course-designer（US / CN / EU-UK 预设）        🧑 Tier 1
Gate 1.5 ALIGNMENT — check_alignment_gate.py                      ✓ 确定性脚本 + 教师确认
Stage 2 BUILD    → lesson-builder（默认按需即时构建）               🧑 Tier 1/2
Stage 3 ASSESS   → assessment-architect + L1–L5 诚信审查           🧑 Tier 1
Gate 3.5 QUALITY — check_quality_gate.py + check_content_markers  ✓ 确定性脚本 + 教师确认
Stage 4 DELIVER  → 每周循环：教学材料 · 学生指导 · 作业审查 · 期中反馈（30%–45%）
Stage 5 REFLECT  → teaching-reflector（暂存 iteration_evidence[]） 🧑 Tier 1
Stage 6 IMPROVE  → iteration_coach 唯一写入 iteration_history[] → 下学期 Stage 1
```

🧑 = 教师检查点（`shared/checkpoint_protocol.md`） · ✓ = 确定性脚本门控，随后由你确认

## 示例展示：实际产出长什么样

两套完整的合成示范课程，每次推送均由 CI 全量通过门控校验：

- **[STEM 讲授课 →](examples/showcase/)** —— CS 304 机器学习导论（90 人）：课程护照、教学大纲、含已驳回警告轨迹的对齐门控报告、课时计划与活动单、考试蓝图与独立验证答案、AI 诚信审查报告及 HTML 课程总览看板。
- **[人文研讨课 →](examples/showcase-seminar/)** —— HIST 247 大西洋世界（18 人）：讨论/写作研讨课与等级制考核，**含可检视的涉个人产出样例**（带 `[C#]` 溯源附录的推荐信、访谈记录、作业反馈报告及 HTML 看板）。

完整的首次使用示例见 [QUICKSTART.md](QUICKSTART.md)，全部 90 种模式见 [MODE_REGISTRY.md](MODE_REGISTRY.md)。

## 设计原则

1. **教师是机长（两级检查点）。** 关键设计、门控、涉个人决策走完整四块检查点；常规批次走紧凑确认；「直接继续」永远不会跳过门控或涉个人核验。
2. **循证默认，按需本地化。** 各项建议援引 `shared/pedagogy_foundations.md`，并通过 `course.region_preset`（`US`/`CN`/`EU-UK`/`custom`）与 `policies.grading_model`（加权/规格/掌握度/契约/通过不通过）适配不同高校制度。
3. **绝不虚构背景信息。** 缺失的校规/校历使用 `[NEEDS PROFESSOR INPUT]`，不确定的学科论断使用 `[VERIFY]`，并由 `check_content_markers.py` 机械把关。
4. **涉个人输出严格基于证据且零 PII 入护照。** 反馈、推荐信、干预与疑似不端记录均为草稿，禁止虚构，由 `check_passport.py` P11 递归拦阻学生隐私进入护照。
5. **以设计保障诚信，而非依赖检测。** `shared/ai_era_integrity.md` 结合 P/D/O 与 L1–L5 分级、AI 使用声明、5 分钟抽样口头核验与编程代理 git 核验；全套件严禁使用 AI 检测工具。
6. **契约由机器校验，数据由本地 Python 处理。** 护照与门控校验脚本、自动脱敏的成绩/学情/评教统计（`analyze_scores.py`）、文档/PPT/作业解析（`ingest_materials.py`）、全课程 LMS 导出（`export_lms.py`）、中英双语 `evals/` 与 `pytest` 在 CI 中持续运行。
7. **诚实解读证据。** 评教与学情报告附带不可移除的偏差、回复率与小样本限定说明。

## 仓库结构

```
course-designer/        SKILL.md + agents/ + references/ + templates/
lesson-builder/         〃
assessment-architect/   〃
student-mentor/         〃
submission-auditor/     〃
teaching-reflector/     〃
teaching-pipeline/      SKILL.md + agents/ + references/
deck-studio/            扩展技能，目录结构同上（共 8 个）
lab-forge/              〃
media-scripter/         〃
course-publisher/       〃
ta-coordinator/         〃
accreditation-mapper/   〃
bilingual-courseware/   〃
cohort-analyst/         〃
shared/                 课程护照 Schema v1.1 · regional_presets · 教学法基础 · 门控协议
                        · AI 时代诚信 · 检查点协议 · 输出自检
scripts/                校验器 · analyze_scores.py · ingest_materials.py · export_lms.py
                        · render_document.py · build_dashboard.py · build_codex.py
evals/                  中英双语行为与契约回归测试集
tests/                  pytest 测试套件
commands/               38 个 /ts-* 斜杠命令
docs/                   ARCHITECTURE.md
.claude-plugin/         插件与市场清单
skills/                 插件自动发现软链接
```

## 跨工具可移植性

- **Claude Code：** 原生插件（`/plugin`）、15 个技能、38 个 `/ts-*` 斜杠命令。
- **Python 工具链（`scripts/`）：** 独立 Python 3 运行，无需 AI。
- **OpenAI Codex CLI：** 由 `scripts/build_codex.py` 自动生成并发布于
  [`YujxZJCN/teaching-skills-codex`](https://github.com/YujxZJCN/teaching-skills-codex)
  ——单个严格 `<=1024` 字符的中英均衡路由技能，含全部 `ts-*` 别名。

## 许可证

MIT。本项目架构受 [Academic Research Skills](https://github.com/Imbad0202/academic-research-skills)
启发（CC BY-NC 4.0），未复制其内容。
