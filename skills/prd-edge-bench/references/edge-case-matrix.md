# 12 维极端场景穷举矩阵与 `run_workflow` 红队挑刺 DAG

> 「AI 时代，能想清楚的，AI 都能做。写的时候需要反复去遍历极端场景，一个一个了解清楚，再做完产品定义。」

Happy Path 只占真实线上情况的 20%，80% 的返工和线上事故都出在没想清楚的边界状态。

---

## 一、12 维必扫极端场景清单

1. **冷启动、首访与数量分档（Cold Start & Cardinality）**
   - 0 历史数据或前置依赖未就绪（未绑设备/未授权连接器）时展示什么引导？
   - `N = 0`（静默不发）、`N = 1`（紧凑单卡）、`N = 2..K`（聚合表单）、`N > 上限`（折叠 `+N`）路由是否全部定死？
2. **权限拒绝、中途撤回与登录态异常（Permissions & Auth Lifecycle）**
   - 首次拒绝权限或仅授部分相册（`.limited`）时的降级体验；中途去系统设置关权限、Token 过期或换绑账号回前台时的无损自愈。
3. **弱网、超时、连点幂等与离线补传（Network, Timeout & Idempotency）**
   - 请求 `>10s` 或断网时不锁死导航返回；用户焦虑连点 3 次确认/提交时的前端置灰防抖 + 后端幂等键；离线产生的数据联网后补传顺序。
4. **并发冲突、多端同步与回调时序倒置（Concurrency & Out-of-Order Events）**
   - 用户已点「跳过/关闭/取消」后旧异步请求才返回时，按 `request_id` 丢弃过期回调防诈尸闪烁；事件发生时间与入库可见时间的时钟口径区分。
5. **极端输入、脏数据与多语言窄屏排版（Boundary Inputs & `320px` i18n）**
   - 空串/纯空格（按钮实时置灰防误存）、超长文本、特殊字符转义；德语/英文长词与 3 行昵称在 `320×667` 小屏上零截断、零横向滚动。
6. **存量旧数据兼容与回溯边界（Backward Compatibility & Backfill Scope）**
   - 新规则/新词库生效后是**仅对当次及未来新数据生效（保护历史快照）**，还是**异步回刷历史存量**？老版本客户端遇到新卡片枚举如何优雅降级不闪退？
7. **跨模块联动、改删级联与永不重推账本（Cross-Module Cascade & Dedupe Ledger）**
   - A 页改名/删除后，B 页顶栏、搜索与回执是否实时一致？已确认或已跳过关闭的事项是否写入去重账本确保**后续永不重复推送打扰**？
8. **AI 策略专项：幻觉、归属串台与克制静默 `Sit-`（AI Attribution & Restraint）**
   - 多人交谈或短视频外放混杂时的说话人归属锁死；证据不足时诚实拒答不顺着假前提硬编；无增量/已过期/同日已推时稳定选择**静默不打扰（`Sit-`）**。
9. **时效死线与发送前最后一道失效拦截（Latency SLA & Staleness Kill-Switch）**
   - 若排队或离线补传导致产出时已过有效时间窗（会开完了才推会前提醒），发送前最后一道闸门必须直接拦截作废，过期废单触达率 `= 0%`。
10. **物理硬件状态与跨机型差异（Hardware, BLE & Sensors，涉硬件必查）**
    - 设备关机、低电量（`<20%`）、蓝牙断连、衣物遮挡镜头时，App 入口、开关置灰与离线教程可读性如何联动；一代 vs 二代硬件机型（如无屏配件 vs 带屏设备）及 iOS/Android 差异。
11. **配额耗尽、限流与三方故障降级（Quota, Rate Limit & Outage Fallback）**
    - 生图/模型额度用满、`429` 限流或外部连接器故障时的自动重试次数与优雅降级形态（如生图失败自动降级为卡片而非整条丢失）。
12. **隐私脱敏、商店提审与 AI 合规红线（Privacy, Store Review & AI Labeling）**
    - 外部调用脱敏；含账号必有彻底注销，含 UGC 必有举报拉黑与隐私页；国内 AI 生成内容满足页面生成提示与明暗水印留痕要求。

---

## 二、80 / 20 分流收敛法则

1. **80% 技术/常规体验边界 → Agent 查代码自决**：直接写死明确规则进入 PRD 表格与 `bench.json`。
2. **20% 真实业务取舍分叉 → 大白话选择题拍板**：
   - 严禁抛代码枚举名（如 `ASYNC_RETROACTIVE_MUTATION`）；
   - 必须写成：「处境例子 + `(Recommended)` 推荐做法及理由 + 备选做法及代价」。
3. **拍板即三处同步锁死**：更新 PRD `需求说明` 表、更新 `bench.json`（清空 `open_questions`）、同步原型外置状态切换台。

---

## 三、`run_workflow` Python DAG：三视角红队并行挑刺脚本

面对复杂功能时，在调用前先 `read_file` 阅读内置 `run-workflow` 技能说明，再将以下脚本写入 `<Artifact Directory Path>/scratch/workflow_edge_redteam.py` 并通过 `run_workflow` 运行，把上下文开销完全隔离在并行子 Agent 中：

```python
# scratch/workflow_edge_redteam.py
feature_context = args.get("feature_context", "")
angles = [
    ("状态分档与输入排版", "穷举：冷启动/N=0/N=1/N>=2/超上限、权限拒绝与中途撤回、空白/超长/特殊字符输入防呆、320x667窄屏与多语言排版、存量历史数据回溯 vs 仅未来生效。"),
    ("网络并发与跨模块级联", "穷举：弱网超时与离线可用、连点3次幂等防重、取消后晚到回调防诈尸、跨页面改删同步一致性、已确认/已关闭事项永不重推去重账本。"),
    ("AI克制、硬件与合规红线", "穷举：多人/外放归属防串台、缺证据拒答、不该推时静默(Sit-)、超时失效拦截(Kill-Switch)、硬件关机/低电/断连/遮挡联动、配额满降级与隐私/AI水印合规。"),
]

edge_schema = {
    "type": "object",
    "properties": {
        "auto_decidable_rules": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "scenario": {"type": "string"},
                    "deterministic_rule": {"type": "string"},
                },
                "required": ["scenario", "deterministic_rule"],
            },
        },
        "product_decision_forks": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "question_plain_cn": {"type": "string"},
                    "recommended_option": {"type": "string"},
                    "alternative_option": {"type": "string"},
                    "tradeoff_impact": {"type": "string"},
                },
                "required": ["question_plain_cn", "recommended_option", "alternative_option", "tradeoff_impact"],
            },
        },
    },
    "required": ["auto_decidable_rules", "product_decision_forks"],
}

phase("12D Parallel Edge-Case Red-Teaming")
slices = await with_budget(
    lambda: parallel(
        angles,
        lambda a: agent(
            f"当前需求与代码上下文：\n{feature_context}\n\n"
            f"请作为红队产品架构师，从【{a[0]}】（{a[1]}）穷举所有可能线上翻车的边界。\n"
            "拆为两类输出：1) 工程常识或现有代码可直接定死的确定性规则；2) 确实需要和产品负责人拍板的大白话取舍选择题（严禁技术黑话）。",
            schema=edge_schema,
            role=f"RedTeam: {a[0]}",
        ),
    ),
    max_agents=4,
    max_seconds=240,
)
print(slices)
```
