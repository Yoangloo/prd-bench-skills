---
name: interactive-prototype
description: >-
  Build or iterate on state-complete runnable interactive prototypes / UI demos
  and export crisp `@2x` component/screen captures for embedding inside PRD tables.
  Trigger whenever the user asks to build an interactive prototype / HTML demo /
  UI 雏形 (做原型 / 跑个交互 Demo / 先跑通交互看看 / 更新 HTML 原型), or when
  `prd-spec-writer` needs high-fidelity `@2x` UI screenshots for column 3 (`原型&设计稿`)
  of an ultra-clean PRD or Jira card. Enforces realistic data fixtures, full edge-state
  machines, pure in-frame production UI with an external state-switcher panel,
  and multi-viewport (`393x835` & `320x667`) real browser verification.
---

# 可运行交互雏形与 PRD 嵌图生产技能（`interactive-prototype`）

> **核心定位（在可运行雏形里跑通交互 · 组合拳第 3 棒）**
> 「跑通一遍才知道整个事儿怎么交互 —— 先快速做出状态闭环的可运行雏形，在雏形里跑通正常流与极端分支再迭代，并为极简 PRD 的三列主表直接产出 `@2x` 保真界面切图。」

## 与其他技能的衔接

- **承接 `prd-spec-writer` / `prd-edge-bench`**：消费已敲定的分档路由与 `bench.json` 中的 `ui_contract.required_states`，既可**先做雏形跑通交互再反哺定稿 PRD**，也可**在写 PRD 时生成 `@2x` 四态/单屏切图直接塞进 `需求说明` 第 3 列单元格**。
- **移交 `bench-driven-dev`**：经过真浏览器多视口点通的交互状态机与 DOM/视觉 Token，直接作为正式前后端开发的交互真值基准。

---

## 四条硬核原型规范

1. **拒绝静态假画板，必须打通全状态机闭环**：
   - 使用与 `bench.json` 同源的真实业务密度数据夹具（严禁 `Lorem ipsum`、空洞占位词或失真假数字）；
   - 完整实现并可真实交互切换：主路径、`N=0 / N=1 / N>=2` 分档、空状态、原位编辑与空值置灰防呆、确认后持久化回执（不重推）、跳过/取消无损回退、断网/离线可读或错误重试。
2. **端内 100% 线上纯净 UI + 画布外侧「极端状态一键切换台」**：
   - 手机框 / 应用视口内部严禁塞入任何 PM 规则横幅、调试角标或测试按钮（`in_frame_debug_clutter_allowed = false`）；
   - 在手机框外侧（桌面侧栏控制条或 URL query 参数）提供「极端状态一键切换器」，让评审者与研发点一下就能遍历每一种边界状态。
3. **真浏览器 / 模拟器多视口实操验收**：
   - 启动本地 HTTP 服务或模拟器，通过内置 `browser` 子智能体或自动化脚本在标准视口（`393×835`）与小屏极限视口（`320×667`）逐态点击巡检，确保**零控制台报错、零横向溢出（`scrollWidth <= clientWidth`）、零交互死胡同**。
4. **已有原型工程单一权威源原则**：
   - 若当前项目维护统一的交互原型主工程（而非单次独立 Demo），严禁另起零散分页面 HTML 历史副本；所有改动一律写入唯一权威源码目录并运行构建脚本同步更新在线预览版与完整分享包。

---

## 标准四步执行流程

1. **对齐现有组件与设计 Token**：
   - 若有 Figma 节点或既有原型工程，先读取真实间距、圆角、色板与层级约束（例如严格两层扁平结构 vs 多层套盒），直接复用现有框架而非另写一套风格割裂的假页面。
2. **实现核心流 + 极端状态机 + 外置切换面板**：
   - 把 `prd-edge-bench` 扫出的关键边界全部做成外置面板上一键可达的预置状态。
3. **双视口实测与 `UI Bench` 校验**：
   - 按 [原型多视口验收与 `@2x` 切图手册](references/prototype-capture-cookbook.md) 跑通 `393×835` 与 `320×667` 自动布局断言及真实点击走查；若绑定了 `mode="prototype"` 的 `bench.json`，跑通 `bench_gate.py run`。
4. **导出 `@2x` 高清切图回填 PRD / Jira（按需）**：
   - 使用 `deviceScaleFactor: 2` 导出干净紧凑的单屏或横向四态对照图（去除外置调试栏，只裁纯净 UI 卡片/手机画布），直接供 `prd-spec-writer` 嵌入 `需求说明` 第 3 列 `<td>` 单元格。
