# PRD & Bench-Driven Dev Skills

**中文** | [English](./README_EN.md)

> **`Goal and Bench (Rubric) is everything all you need.`**
> 把 **「写 PRD（产品定义）」** 与 **「干活（自动化开发与验收）」** 拆成 4 个职责正交、契约咬合的 AI Agent Skills —— 彻底消灭 **20 段没人看得下去的 AI Slop PRD**、**静态假画板原型** 与 **单窗口上下文腐化的脆弱代码**。

兼容 **Antigravity**（`~/.agents/skills`）、**Claude Code**（`~/.claude/skills`）、**Codex**（`~/.codex/skills`）及支持 `SKILL.md` 规范的各类 Coding Agent。零第三方 Python 依赖（标准库即装即跑）。

---

## 为什么要拆成 4 个 Skill？

AI 时代，凡是能事无巨细想清楚的事情，AI 都能做出来；人的核心价值是把 **75% 的心智花在「事无巨细的定义」与「清晰可执行的验收标准（Bench / Rubric）」上**：

1. **当产品还是模糊的时候，Rubric 就写不出来**：写不出 `Yes/No` 硬门槛、`0/1/2` 好坏标尺与正反验收用例的地方，本质就是产品定义还没想透。
2. **写 PRD 本身就是一种 Coding 行为（拒绝 `AI Slop PRD`）**：脱离真实代码仓库拍脑袋写的长文必然沦为废话；但把 20 个工程细节全铺在正文里，人又根本看不下去。因此必须采用 **「一屏极简表格嵌图给人拍板 + 末尾默认折叠技术契约与 `bench.json` 给研发和 Coding Agent 执行」** 的双层结构。
3. **PRD 与干活拆开 + 多子智能体 DAG 分治对抗上下文腐化**：单窗口既读几万行源码、又脑暴极端场景、再写前后端代码并自己给自己测试，必然导致上下文腐化。拆成 4 个独立阶段 Skill，配合 `run_workflow`（Python DAG）并行子智能体与独立盲审裁判，既可**按需单点调用**，又能**串成全自动交付流水线**。

```mermaid
flowchart LR
  G["真实代码库穿透"] --> S1["1. prd-spec-writer<br/>极简表格嵌图 PRD"]
  S1 <-->|"12维红队挑刺 & 锁契约"| S2["2. prd-edge-bench<br/>极端场景 & bench.json"]
  S1 <-->|"@2x 表内切图 / 跑通交互"| S3["3. interactive-prototype<br/>全状态机可运行雏形"]
  S2 <-->|"同源状态夹具"| S3
  S2 -->|"折叠技术章 + bench.json"| S4["4. bench-driven-dev<br/>Bench 先行 + Python DAG 盲审开发"]
```

---

## 4 个 Skill 一览

| Skill | 负责阶段 | 触发场景示例 | 核心产物与内置门禁工具 |
| --- | --- | --- | --- |
| **[`prd-spec-writer`](./skills/prd-spec-writer/SKILL.md)** | **极简表格嵌图 PRD** | 「写个 xxx 的 PRD」「精简重构这份飞书需求文档」「同步 Jira 一句话卡片」 | 极简 PRD（`.xml` / `.md` / `.docx`）+ 结构与反黑话校验器 [`prd_lint.py`](./skills/prd-spec-writer/scripts/prd_lint.py) + 飞书一键写入&末章自动折叠器 [`feishu_prd_publish.py`](./skills/prd-spec-writer/scripts/feishu_prd_publish.py) |
| **[`prd-edge-bench`](./skills/prd-edge-bench/SKILL.md)** | **12 维边界挑刺 & Bench 生成** | 「挑刺一下这份方案漏了哪些极端情况」「给这个功能定一套验收 Bench / Rubric」 | 80/20 边界决策表 + `<feature>.bench.json` + 反 Slop 与 `pass^k` 验收门禁 [`bench_gate.py`](./skills/prd-edge-bench/scripts/bench_gate.py) |
| **[`interactive-prototype`](./skills/interactive-prototype/SKILL.md)** | **可运行交互雏形 & `@2x` 切图** | 「先做个可交互原型跑通交互看看」「切几张 `@2x` 原型图嵌进 PRD 表格」 | 端内纯净 UI + 画布外置极端状态切换台 + `393×835` & `320×667` 双视口实测 + `@2x` 表内配图 |
| **[`bench-driven-dev`](./skills/bench-driven-dev/SKILL.md)** | **Bench 驱动开发 & 独立盲审** | 「按这篇 PRD 开始写代码」「开发这个新产品 / MVP」 | 可执行 `check_command` 小测试先行 + `run_workflow` Python DAG 并行编码 + 未碰代码的独立盲审裁判 `pass^k` 验收报告 |

---

## 极简 PRD 规范长什么样？（`prd-spec-writer`）

遵循 **「简洁再简洁，需要出画板的就出画板，不要长文字，图都配在表格里，技术方案收进末章默认折叠」** 六块固定骨架：

1. **开篇严格仅 2 行单句**：
   - `问题/背景`（1 句话直击现状痛点，零长篇背景小作文）
   - `目的/价值`（1 句话讲清核心做法与用户/业务直接收益）
2. **`核心流程`（按需原生画板）**：有多分支路由（如 `≥2 / =1 / =0`）、状态流转或异步拦截门禁才画流程图（飞书原生可编辑 `<whiteboard type="mermaid"/>` / Markdown `mermaid`），不写长段文字；纯静态单路径页面直接省略本章。
3. **`需求说明`（唯一核心三列主表，图 100% 嵌在单元格内）**：
   - 固定三列：`模块 | 需求说明 | 原型&设计稿`（飞书黄金列宽 `128 / 362 / 290`）；
   - 第 2 列用两级短条目写清模块内容与边界防呆（空态、置灰、防重推、离线可用），**严禁泄漏代码类名、表字段或枚举代号**；
   - 第 3 列把 `@2x` 原型/设计稿直接嵌入对应行 `<td>` 单元格内，拒绝表外散落大图。
4. **`埋点需求`（必要 vs 建议 Insight 五列分层表）**：
   - 固定五列：`事件名 | 级别 | 触发时机 | 核心属性（不含公参） | 用途 / 可得 Insight`；
   - **`必要埋点`**（浅橙底）：上线必看的核心曝光分母、转化漏斗与异常监控；
   - **`建议埋点`**（浅灰底）：用于沉淀下一阶段产品策略 **Insight** 的细分行为分布（明确写清 `Insight：看什么分布 → 反哺什么策略迭代`）。
5. **`验收与红线`（3～5 行量化表）**：锁死 `0%` 容忍红线指标、分支路由准确率 `100%` 与多视口（`393×835` & `320×667`）零溢出底线。
6. **末章 `技术实现方案（研发点击展开）`（强制【默认折叠】）**：集中放置穿透真实代码库得到的文件路径、表结构/接口契约、Figma 节点与绑定的 `<feature>.bench.json`。飞书文档写入后自动将末章一级标题设为 `style.folded = true` 原生默认折叠；Markdown 使用 `<details>` 默认收起。

---

## 一键安装

```bash
git clone https://github.com/Yoangloo/prd-bench-skills.git
cd prd-bench-skills
./install.sh
```

- 默认将 4 个 Skill 安装到 `~/.agents/skills/`（若本机存在 `~/.claude` 或 `~/.codex`，也会自动同步安装到 `~/.claude/skills/` 与 `~/.codex/skills/`）。
- 如果希望本地改仓库文件实时同步生效，可传入软链模式：`./install.sh --symlink`。

---

## 内置自动化门禁 CLI 速查

### 1. 极简 PRD 结构与反黑话校验（`prd_lint.py`）

自动拦截：开篇超过 2 行、图片散落在表格外、可见主正文泄漏 `.py`/类名/数据库蛇形字段或 AI Slop 空话、漏写 `必要埋点` / `建议埋点`、缺末尾折叠技术章，支持自定义项目禁用词：

```bash
python3 ~/.agents/skills/prd-spec-writer/scripts/prd_lint.py ./prd.xml --strict \
  --banned-terms "禁用旧词A,禁用旧词B"
```

### 2. 飞书云文档一键发布 + 末章自动折叠回读（`feishu_prd_publish.py`）

需本机已配置 [`lark-cli`](https://github.com/larksuite/lark-cli)。自动完成 `XML parse 预检 → 创建或原地覆盖文档（自动上传表内图片并渲染原生 Mermaid 画板）→ PATCH 末章一级标题 folded=true → docs +fetch 回读核验`：

```bash
python3 ~/.agents/skills/prd-spec-writer/scripts/feishu_prd_publish.py \
  --xml ./prd.xml \
  --doc-id <已有飞书doc_id则原地更新，省略则新建>
```

### 3. 四层 Bench 反 Slop 门禁与 `pass^k` 自动验收（`bench_gate.py`）

```bash
# 1) 初始化 bench.json 模板
python3 ~/.agents/skills/prd-edge-bench/scripts/bench_gate.py init \
  --out ./feature.bench.json --title "会话热词确认卡片" --mode prd

# 2) 严格锁版校验（拦截空洞套话、缺四类黄金用例、未决 open_questions）
python3 ~/.agents/skills/prd-edge-bench/scripts/bench_gate.py lint ./feature.bench.json --strict-lock

# 3) 开发阶段连续运行 pass^k（如连续 3 轮）自动化验收并产出报告
python3 ~/.agents/skills/prd-edge-bench/scripts/bench_gate.py run ./feature.bench.json \
  --use-pass-k --report-out ./bench_report.md
```

---

## 高阶搭配建议

- **深挖模糊边界**：写 PRD 前搭配 `/grill-me`，让 `prd-edge-bench` 先跑完 12 维极端场景扫描，再用零黑话选择题把关键体验分叉一题题敲死。
- **长周期无人值守收敛**：锁好 `bench.json` 后搭配 `/goal` 触发 `bench-driven-dev`，以独立盲审裁判跑通 `bench_gate.py run --use-pass-k` 全绿作为唯一停机条件。

## License

[MIT](./LICENSE) © Yoangloo
