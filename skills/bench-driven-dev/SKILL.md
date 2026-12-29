---
name: bench-driven-dev
description: >-
  Execute production feature engineering, full-stack MVP/new-product development,
  vibe coding, or prompt-strategy engineering driven by executable Bench & Rubric
  gates and `run_workflow` Python DAG multi-agent orchestration. Trigger whenever
  the user asks to implement a PRD / write feature code / build a new app or service
  / fix or ship a product feature / tune server prompt strategies (按 PRD 开发 /
  写代码实现 / 开发新产品 / 做个新项目 / 新功能开发 / vibe coding / 改提示词实跑).
  Separates coding execution from PRD writing: consumes locked PRD + `bench.json`,
  writes executable Bench tests FIRST, orchestrates clean child agents via Python
  DAGs to prevent context rot, and enforces independent blind Bench verification
  (`pass^k`) before claiming completion.
---

# Bench 驱动自动化开发与 Python DAG 盲审技能（`bench-driven-dev`）

> **核心定位（PRD 与干活拆开 · 组合拳第 4 棒收口）**
> 「人把心智花在定义与 Bench 上，AI 维持 24 小时自动化 Coding 闭环 —— 先把 PRD 的好坏标准写成一堆可执行的 Bench 小测试，再用 `run_workflow`（Python DAG）调度干净上下文的子智能体并行干活，最后由未碰过代码的独立裁判按 Bench 盲审验出来。」

## 四条工程铁律

1. **无 `bench.json` 不写业务代码（Bench Harness First）**：
   - 若上游已交付极简 PRD（展开末章「技术实现方案」）与 `<feature>.bench.json`，直接读取并将 `mode` 升级为 `"product"`；
   - 若用户直接提一句话开发需求、尚无 `bench.json`，**先按 `prd-edge-bench` 穿透代码、收敛极端分叉并生成 `<feature>.bench.json`（过 `lint --strict-lock`）**，绝不边猜需求边胡写代码。
2. **先写可一键重跑的 Bench 小测试，拒绝假 Mock 自嗨**：
   - 把 `hard_gates`、一票否决红线（`redlines_hv`）和四类黄金验收用例（主链路 / 极端边界 / 反例静默 `Sit-` / 异常恢复）写成真实测试脚本并填入 `check_command`；测试必须断言真实进程输出、真实数据库/状态流转、真实 HTTP/DOM 响应，严禁写永远返回 `true` 的空壳单测。
3. **用 `run_workflow`（Python DAG）分治对抗单窗口上下文腐化**：
   - `subagent` 适合单点独立委托（如 `browser` 真页面验收），但多模块读库与跨前后端编码若全塞进主窗口会迅速导致上下文腐化漏细节；
   - 跨多模块任务优先用 `run_workflow` 先用 Python 规划好 DAG 控制流，并行拉起 `n` 个干净子上下文执行，主窗口只消费高信噪比结构化结果（三大标准 DAG 见 [dag-coding-and-blind-verify.md](references/dag-coding-and-blind-verify.md)）。
4. **写代码的人不给自己判卷（独立盲审 + `pass^k` 全绿门禁）**：
   - 代码写完后，启动**全新上下文的独立 Verifier Agent** 实跑 `bench_gate.py run --use-pass-k`，逐条核查是否有未闭环边界或偷懒假实现；长周期大型任务可提醒用户配合 `/goal`，以独立盲审 + `pass^k` 100% 绿灯作为唯一停机条件持续自动收敛。

---

## 标准五步开发协议

### 第 1 步：展开技术契约与并行架构穿透

1. 读取 PRD（重点展开末章 `技术实现方案`、`埋点需求` 的必要/建议事件表、`验收与红线`）与 `<feature>.bench.json`。
2. 对目标代码库执行架构穿透（跨多目录跑 [DAG A：多轨架构与既有测试穿透](references/dag-coding-and-blind-verify.md)），锁死构建命令、现有测试入口、数据库迁移方式与回滚边界。
3. **自动激活工作区专项工程硬约束**：
   - **服务端提示词策略调优任务**：基于线上 `main` 在本地拉取独立新分支工作区（保留干净基线供 Before/After 对照）→ 只修改真实服务端工程内的提示词配置文件/YAML（严禁在外部跑批脚本中硬编码拼接假 Prompt）→ 挂载真实工程代码管线连接测试环境实跑验证。
   - **多语种（i18n）词条提交任务**：先同步目标发布分支最新基线，完成术语表匹配、标点格式门禁与全量单测后再提交对应分支。

### 第 2 步：构建可执行 Bench 小测试套件（Executable Bench First）

1. 为 `bench.json` 中的每条 `hard_gates` 与 `acceptance_cases` 编写独立、可重复运行的自动化测试命令并绑定到 `check_command`（同步覆盖 PRD `埋点需求` 中各事件的触发时机与核心属性断言）。
2. 先校验门禁绑定完整性：
   ```bash
   python3 ~/.agents/skills/prd-edge-bench/scripts/bench_gate.py lint ./<feature>.bench.json \
     --strict-lock --require-commands
   ```

### 第 3 步：最小内聚实现或 `run_workflow` Python DAG 并行编码

- **小规模单模块改动（1～3 个文件）**：主 Agent 直接小步修改、保持 Diff 干净零无关重构。
- **跨模块 / 从 0 到 1 新产品开发**：按数据层/后端接口、前端界面/埋点、集成验收夹具拆解无冲突文件归属，运行 [DAG B：多模块并行编码流水线](references/dag-coding-and-blind-verify.md)。

### 第 4 步：实跑 `bench_gate.py run` + 独立裁判盲审 + 真环境目视

1. **执行连续稳定性自动验收（`pass^k`）**：
   ```bash
   python3 ~/.agents/skills/prd-edge-bench/scripts/bench_gate.py run ./<feature>.bench.json \
     --cwd <project_root> --use-pass-k --report-out ./bench_run_report.md
   ```
2. **真实界面 / 端到端走查**：涉及 UI 的功能启动真实服务或模拟器，委托 `browser` 子智能体（或 Xcode/端侧运行器）在 `393×835` 与 `320×667`（或桌面主视口）实测主链路与极端状态并留存当前构建截图。
3. **独立盲审裁判挑刺**：复杂功能或多模块开发完成后，运行 [DAG C：独立裁判盲审验收](references/dag-coding-and-blind-verify.md)；若盲审返回 `all_passed: false`，按 `fix_instructions` 修复并重跑直至全绿。

### 第 5 步：产品化收口与四态分级证据交付

按 [证据账本与产品化出厂清单](references/evidence-and-shipping-checklist.md) 做最后核对，向用户输出精炼交付摘要：
- **已完成改动与启动/复现命令**（附全部改动文件可点击链接）；
- **Bench 验收成绩单**（`Hard Gates` / `HV 红线` / 四类黄金用例 `pass^k` 实跑结果 + 埋点校验结果）；
- **严格区分四态边界**：把 **`已实现`**、**`已测试`**、**`已目视`** 与 **`未验证`**（如依赖实体硬件固件联调、生产数据库索引压测、第三方正式密钥）清楚分开，绝不把本地模拟冒充线上已验证。
