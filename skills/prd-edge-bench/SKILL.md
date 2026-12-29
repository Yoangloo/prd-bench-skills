---
name: prd-edge-bench
description: >-
  Exhaustively red-team product edge cases across 12 dimensions and generate
  deterministic Bench & Good/Bad Rubric specs (`bench.json` + `bench_gate.py`).
  Trigger whenever the user asks to critique/review a PRD or feature spec (挑刺
  / 评审方案 / 找漏洞 / 遍历极端场景), design acceptance criteria or evaluation
  rubrics (写验收标准 / 定 Bench / 写 Rubric / 评测集设计), OR automatically as
  the contract-locking bridge between `prd-spec-writer` (before locking a complex
  PRD) and `bench-driven-dev` (before coding when `bench.json` is missing).
---

# 极端场景红队挑刺与 Bench 生成技能（`prd-edge-bench`）

> **第一性原理：`Goal and Bench (Rubric) is everything all you need.`**
> 「当产品还是模糊的时候，Rubric 就写不了 —— 写的时候必须反复去遍历极端场景，一个一个了解清楚再锁死产品定义；通俗的 PRD = 需求 + Bench（包含好与坏的衡量标准和验收用例），研发与 Coding Agent 全部据此验收。」

## 在多 Skill 组合拳中的桥梁定位

- **向上承接 `prd-spec-writer`**：对初版方案或已有 PRD 做 12 维边界挑刺，把敲定的边界写回极简 PRD 主表第 2 列，把 `bench.json` 绑定进 PRD 末尾默认折叠的「技术实现方案」。
- **向下驱动 `interactive-prototype` 与 `bench-driven-dev`**：原型外置切换台直接消费 `bench.json` 的状态清单；自动化开发先把 `bench.json` 编译为可执行测试命令（`check_command`），跑通 `bench_gate.py run --use-pass-k` 全绿才算完工。
- **独立调用**：当用户只想对某个想法/文档挑刺、补齐边界或设计一套好坏评测集时，单独运行本技能。

---

## 标准三步执行协议

### 第 1 步：12 维极端场景红队穷举（拒绝只看 20% 的 Happy Path）

对照 [12 维极端场景矩阵与红队 DAG](references/edge-case-matrix.md)，逐项扫描当前需求：
1. **冷启动与 `N=0 / 1 / 多条 / 超上限` 分档**
2. **权限拒绝、中途撤回与登录态失效**
3. **弱网超时、连点幂等防重与离线补传**
4. **多端并发冲突与异步回调晚于取消到达的时序倒置**
5. **空字符/超长脏输入与 `320px` 窄屏多语言排版**
6. **存量旧数据兼容分叉（仅未来生效 vs 异步回刷历史快照）**
7. **跨模块改删级联、撤销回滚与全局已处理去重账本（永不重推）**
8. **AI 幻觉、多人/外放归属串台、缺证据拒答与克制静默（`Sit-`）**
9. **端到端时效死线与发送前最后一道过期拦截（Kill-Switch）**
10. **物理硬件关机/低电/断连/遮挡与跨机型差异（涉硬件必查）**
11. **配额耗尽、`429` 限流与三方服务挂掉的降级兜底**
12. **隐私脱敏、账号注销、举报拉黑与 AI 生成标识/水印合规**

> **复杂功能优先用 `run_workflow` Python DAG 并行挑刺**：启动 3 个干净子上下文分别从「状态与输入」「网络并发与级联」「AI 策略与硬件合规」独立挑刺（蓝图见 [edge-case-matrix.md](references/edge-case-matrix.md)），避免单窗口上下文腐化漏项。

### 第 2 步：80 / 20 分流拍板（不漏事、不烦人）

- **80% 工程常识或代码事实可直接定死的边界**：由 Agent 直接拍板写死具体阈值与降级表现（防抖毫秒数、幂等键、空值置灰、窄屏截断），**严禁把技术琐事甩给用户**。
- **20% 真正影响产品定位或体验取舍的分叉（通常 2～5 题）**：提炼成**零黑话大白话选择题**（配真实用户处境例子，`(Recommended)` 推荐项放第一条并写清选 A / 选 B 的后果），调用 `ask_question` 或清晰短列表与用户逐一敲定（深度拷问可推荐配合 `/grill-me`）。

### 第 3 步：生成四层解耦 `bench.json` 并通过反 Slop 门禁

按 [Bench 与 Rubric 设计手册](references/bench-rubric-playbook.md) 初始化并填写 `<feature>.bench.json`：

```bash
# 1. 初始化模板
python3 ~/.agents/skills/prd-edge-bench/scripts/bench_gate.py init \
  --out ./<feature>.bench.json --title "<功能名称>" --mode prd
```

确保四层要素完整无模糊：
1. **`hard_gates`（`Yes/No` 硬门槛）+ `redlines_hv`（一票否决红线）+ `pass_k`**：错一处即整题 `Fail`，严禁用高体验分抵消红线事故。
2. **`rubric_0_1_2`（好与坏三档可观察标尺 + 真实正反例）**：写清 `2 分（好）/ 1 分（及格但具体差在哪）/ 0 分（坏）` 及 `good_example` / `bad_example`；主动推送/提醒类需求必须隔离 **动作门控（`Sit+` 该推 / `Sit-` 该静默）** 与 **内容质量分母**（正确静默不掺入 `2.0` 均分）。
3. **`acceptance_cases`（四类黄金验收用例缺一不可）**：完整覆盖 `happy_path`、`boundary_extreme`、`negative_or_restraint`（反例/静默）、`recovery_or_degradation`（恢复/降级），每条具备确定性 `given -> when -> then`。
4. **`ui_contract`（涉前端必填）**：锁死目标视口（移动端默认 `["393x835", "320x667"]`）、必测状态集合与 `in_frame_debug_clutter_allowed: false`。

写完后**必须运行严格门禁自检**，清零所有 AI Slop 空话、缺漏类别与未决问题（`open_questions`）：

```bash
# 2. 严格门禁校验（0 errors 方可锁版）
python3 ~/.agents/skills/prd-edge-bench/scripts/bench_gate.py lint ./<feature>.bench.json --strict-lock

# 3. 按需导出 Markdown 或飞书 XML 验收表供 PRD 折叠末章直接引用
python3 ~/.agents/skills/prd-edge-bench/scripts/bench_gate.py render-md ./<feature>.bench.json
python3 ~/.agents/skills/prd-edge-bench/scripts/bench_gate.py render-feishu-xml ./<feature>.bench.json
```
