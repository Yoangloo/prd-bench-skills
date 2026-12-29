---
name: prd-spec-writer
description: >-
  Write, refactor, publish, and sync ultra-clean table-first PRDs ("Coding-Agent-driven
  PRD, zero AI slop"). Trigger whenever the user asks to write, polish, shorten,
  or publish a PRD / 需求文档 / 产品方案 / 功能规格 (including Feishu online docx,
  Word .docx, Markdown PRDs, and paired one-sentence Jira cards). Enforces codebase
  grounding before writing, 2-line opening (问题/背景 + 目的/价值), on-demand native
  flow whiteboards, 3-column 需求说明 table with all @2x UI images embedded inside
  table cells, tiered 埋点需求 (必要埋点 vs 建议埋点 Insight), quantified 验收与红线,
  and a default-folded final 技术实现方案 chapter paired with bench.json. Does NOT
  implement production feature code (hand off coding to `bench-driven-dev` and
  interactive UI prototyping/screenshots to `interactive-prototype`).
---

# 极简表格嵌图 PRD 技能（`prd-spec-writer`）

> **核心定位（写 PRD 与干活拆开 · 组合拳第 1 棒）**
> 「写 PRD 本身就是一种 Coding 行为 —— 用人爱看的极简结构拍板决策，用穿透真实代码库的折叠技术契约与 `Bench` 喂给研发和 Coding Agent，绝不产出 20 个长段落没人看得下去的 `AI Slop PRD`。」

## 与完整多 Skill 组合拳的协作边界

本技能只负责**产品定义与 PRD 文档交付**，与其他 3 个独立技能按标准工件无缝串联（也可单独调用）：

| 阶段 | 负责 Skill | 核心交付工件 | 何时联动 |
| --- | --- | --- | --- |
| **1. 产品定义与 PRD** | **`prd-spec-writer`（本技能）** | 极简表格嵌图 PRD（飞书 `docx` / `.docx` / `.md`）+ Jira 一句话卡片 | 用户要求写/改/发 PRD 时主控执行 |
| **2. 边界挑刺与 Bench** | `prd-edge-bench` | 12 维极端场景拍板结论 + `bench.json`（过 `lint --strict-lock`） | 定稿复杂 PRD 前必联动，把边界锁进主表第 2 列与折叠技术章 |
| **3. 可运行雏形与切图** | `interactive-prototype` | 状态闭环可交互原型 + `@2x` 表内高清 UI 切图 | PRD 缺现成设计图或需先在雏形里跑通交互时调用 |
| **4. 自动化开发与盲审** | `bench-driven-dev` | Bench 小测试先行 + Python DAG 并行编码 + 独立盲审全绿代码 | PRD 定稿后用户要求「开始开发/写代码」时移交 |

---

## 极简 PRD 版面铁律（一屏扫完、零长段落、图全在表里）

所有 PRD 严格采用以下 **「2 句开篇 + 按需画板 + 四张紧凑表（末章默认折叠）」** 固定骨架，**严禁写大段背景散文、严禁在表格外散落大图、严禁在主正文泄漏代码类名/数据库表字段/内部枚举**：

1. **开篇严格仅 2 行单句（零章节标题包装）**：
   - `<b>问题/背景</b>`：1 句话直白讲清现状痛点（例：「会议纪要里的人名、产品名常因同音字写错，过去要在纪要页点进多层弹窗逐个改，且已确认过的熟词还会反复打扰。」）。
   - `<b>目的/价值</b>`：1 句话讲清核心做法与用户/业务收益（例：「纪要产出后直接在全局 Chat 推送两层扁平热词确认卡，点一次确认写入个人词库且后续永不重推。」）。
2. **`<h1>核心流程</h1>`（按需出原生画板，不配长段解释文字）**：
   - **何时必出**：含分支路由（如 `≥2 / =1 / =0`、地区 IP 分流、配额满降级）、跨端状态流转或异步拦截门禁的需求，直接画 1 张原生可编辑流程画板（飞书 XML `<whiteboard type="mermaid" path="@./mmd/xxx.mmd"/>`；Markdown 用 `mermaid` `flowchart LR/TD`）。
   - **何时跳过**：纯静态单路径页面或单开关半屏说明，**直接省略本章**，绝不硬凑废话流程图。
3. **`<h1>需求说明</h1>`（唯一核心三列主表，所有 UI 图 100% 嵌在第 3 列单元格内）**：
   - 固定三列：`模块 | 需求说明 | 原型&设计稿`（飞书列宽 `128 / 362 / 290`）。
   - **第 1 列（`模块`）**：按页面 / 组件 / 分支档位拆行，加粗短标题。
   - **第 2 列（`需求说明`）**：每行用两级精炼列表（`1. 模块内容/卡片结构` + `2. 交互规则/边界防呆`）写死正常行为与关键极端状态（空态、置灰防误存、防重推、离线可用、超长截断、明确不做）。全程用**零上下文读者秒懂的大白话**。
   - **第 3 列（`原型&设计稿`）**：对应行的 `@2x` 原型切图或 Figma 导出图**必须直接嵌在该行 `<td>` 单元格内**（附 1 句直白 `caption` 说明各状态）；纯后端路由行可放实跑验证链接或关联文档引用。若当前无图，先配合 `interactive-prototype` 渲染 `@2x` 保真组件/单屏图入表。
4. **`<h1>埋点需求</h1>`（五列分层表：`必要埋点` vs `建议埋点` Insight）**：
   - 固定五列：`事件名 | 级别 | 触发时机 | 核心属性（不含公参） | 用途 / 可得 Insight`（飞书列宽 `165 / 82 / 155 / 178 / 200`）。
   - 先核对项目既有埋点规范（优先复用/扩展现有 `$screen` 与漏斗事件，不乱造重复事件），严格拆为两级：
     - **`必要埋点`**（飞书浅橙底 `light-orange`）：上线必看的核心曝光分母、点击/确认转化漏斗、异常与失败率监控。
     - **`建议埋点`**（飞书浅灰底 `light-gray`）：能沉淀下一阶段产品策略 **Insight** 的细分行为指标，第 5 列必须写明 **`Insight：观察什么细分分布 → 回答什么产品假设 / 反哺什么阈值或体验迭代`**。
5. **`<h1>验收与红线</h1>`（3～5 行极简量化验收表）**：
   - 固定两列：`验收项 | 通过标准（含 0 容忍红线）`（飞书列宽 `180 / 600`）。
   - 用具体数字锁死 `0%` 容忍红线（如已确认词重推率 `= 0%`、空值入库率 `= 0%`、过期废单发送率 `= 0%`）、分支路由准确率 `100%` 及目标视口（移动端默认 `393×835` 与 `320×667`）零截断/零横向滚动。
6. **末章 `<h1>技术实现方案（研发点击展开）</h1>`（强制【默认折叠】+ 绑定 `bench.json`）**：
   - 固定两列：`工程模块 | 代码锚点与自动化验收契约`（飞书列宽 `180 / 600`）。
   - 把穿透真实代码库得到的模块文件路径、函数/Gate 名、数据库表字段与幂等规则、接口契约、Figma 节点 ID，以及配套 `bench.json` 路径集中放在本章。
   - **默认折叠硬要求**：飞书文档写入后必须将该 `heading1` 块设为 `style.folded = true` 并回读验证（详见 [飞书 XML 与 Jira 同步手册](references/feishu-xml-jira-cookbook.md)）；Markdown 使用 `<details><summary><b>技术实现方案（研发点击展开）</b></summary>...</details>`。

---

## 标准四步执行流程

### 第 1 步：代码库与业务上下文穿透（Grounding First，拒绝拍脑袋写文档）

1. **查清真实工程现状**：
   - 1～2 个已知模块直接并行 `read_file`；涉及前端 + 后端 + 提示词/埋点跨模块需求时，使用 `run_workflow` 并行启动只读子 Agent 查清真实路由、组件状态、数据库表结构、现有 PostHog 埋点公参与历史关联 PRD，主窗口只汇总干净事实契约。
2. **对齐工作区专项硬约束**：
   - 自动读取当前工作区的 `AGENTS.md`、`GEMINI.md` 或产品术语表（如固定禁用旧词、品牌配色与自然口语化表达约束）；有明确禁用词表时，在后续校验中通过 `--banned-terms` 传入执行零容忍拦截。

### 第 2 步：极端边界收敛与 `bench.json` 绑定

1. 结合 `prd-edge-bench` 过筛 12 维极端场景：
   - **80% 工程可自决边界**（防抖幂等、空值置灰、离线可读、老版本降级、`320px` 窄屏防溢出）直接定死写进 `需求说明` 第 2 列与末章折叠技术表；
   - **20% 真实体验分叉**（如「历史旧数据回刷 vs 仅未来生效」）用**大白话 + 具体用户处境选择题**（推荐项置顶）向用户一次问清拍板。
2. 复杂功能或需移交自动化开发的需求，同步生成/更新配套 `<feature>.bench.json` 并跑通 `prd-edge-bench/scripts/bench_gate.py lint --strict-lock`。

### 第 3 步：生成极简 PRD 与表内 `@2x` 配图，执行 `prd_lint.py` 机械门禁

1. 基于模板起草文档：
   - 飞书云文档优先用 [prd-ultraclean-template.xml](assets/prd-ultraclean-template.xml)；
   - 本地仓库或 Word 转换底稿用 [prd-ultraclean-template.md](assets/prd-ultraclean-template.md)。
2. 准备好所有嵌入 `需求说明` 第 3 列的 `@2x` 清晰配图（单屏或四态横向拼图，宽度与字号在单元格缩略与点开大图时均清晰可读）。
3. **发布或落盘前必须运行本技能内置门禁脚本**：
   ```bash
   python3 ~/.agents/skills/prd-spec-writer/scripts/prd_lint.py <path/to/prd.xml_or_md> --strict
   ```
   （如项目有专属禁用旧词，可额外加上 `--banned-terms "旧词1,旧词2"` 开启零容忍扫描）。任何报错（开篇超 2 段、表外散落图片、主正文黑话泄漏、缺必要/建议分层埋点、缺验收红线或末章技术区）必须当场清零直至 `PRD LINT PASSED`。

### 第 4 步：目标渠道发布、折叠回读与 Jira 一句话同步

按用户要求的交付渠道完成收口（详细命令见 [feishu-xml-jira-cookbook.md](references/feishu-xml-jira-cookbook.md)）：

1. **飞书在线云文档（`docx`）**：
   - 运行一键发布与折叠核验脚本：
     ```bash
     python3 ~/.agents/skills/prd-spec-writer/scripts/feishu_prd_publish.py \
       --xml <path/to/prd.xml> \
       --doc-id <已有doc_id原地更新，新建则省略>
     ```
   - 脚本会自动完成 `docs +script parse` 预检 → 写入文档（上传表内图片与渲染原生 Mermaid 画板）→ `PATCH` 末章一级标题 `folded: true` → `docs +fetch` 回读校验图片均在 `<td>` 内且 `folded == True`。若生成了原生画板，导出画板预览图目视检查无文字截断。
2. **面向同事转发的独立新文档（`.docx` Word）**：
   - 若用户要求写新文件发给同事/外部协作方且未指定在线飞书云文档，生成带干净原生标题与表格样式的 `.docx`（附带表内高清配图），并通过 `lark-cli` 先发到用户本人飞书私聊审阅。
3. **Jira 需求卡片同步（当需求关联 Jira 工单时）**：
   - 工单描述严禁贴长文，统一收口为：**`20~30` 字无前缀一句话直白说明**（例：`L2 设备管理页内提供功能说明页，完整介绍硬件使用。`）+ `PRD：<飞书链接>` + 内嵌核心 `@2x` HTML 原型设计图，并将飞书 PRD 绑定至置顶 `Documents` 字段，评估填写开发量/影响（1–5）与排期上线周后刷新看板回读确认。
