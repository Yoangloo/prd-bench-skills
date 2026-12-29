# `run_workflow` Python DAG 多智能体分治开发与独立盲审蓝图

> 「因为写 coding 的时候，`subagent` 依然还是会污染 `main agent` 的上下文，并且没办法做复杂编排。`run_workflow` 就是 `main agent` 先用 Python 规划好 DAG 控制逻辑，直接调 `n` 个并行 `child agent` 去跑，跑完再汇总干净的上下文回。」

> [!IMPORTANT]
> 本会话首次调用 `run_workflow` 前，先 `read_file` 读取 宿主内置 `run-workflow` 技能的 `SKILL.md` 对齐原语签名。在无 `run_workflow` 的 CLI 宿主（如 Codex / Claude Code）中，用独立并行子 Agent + 独立测试子进程执行同等分治与盲审隔离。

---

## DAG A：动工前多轨代码库穿透（零污染主窗口上下文）

将数万行源码阅读隔离在并行只读子 Agent 中，主窗口只拿精确文件路径、接口契约与风险列表：

```python
# scratch/workflow_dev_grounding.py
spec_summary = args.get("spec_summary", "")
tracks = [
    ("Backend & Schema", "核实涉及的后端路由、Service/Gate 逻辑、数据库表字段与幂等约束、既有测试命令，返回精确文件路径与行号。"),
    ("Frontend & Tracking", "核实涉及的前端页面/组件、设计样式 Token、空/错/回执状态机及现有 PostHog 埋点调用封装，返回精确文件路径。"),
    ("Integration & Risks", "核实跨模块级联影响、Feature Flag、老版本兼容风险及必须复用的公共模块，列出禁止破坏的既有不变量。"),
]

track_schema = {
    "type": "object",
    "properties": {
        "track": {"type": "string"},
        "files_to_touch": {"type": "array", "items": {"type": "string"}},
        "reusable_helpers": {"type": "array", "items": {"type": "string"}},
        "test_commands": {"type": "array", "items": {"type": "string"}},
        "invariants_and_risks": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["track", "files_to_touch", "reusable_helpers", "test_commands", "invariants_and_risks"],
}

phase("Parallel Architecture Grounding")
grounding = await with_budget(
    lambda: parallel(
        tracks,
        lambda t: agent(
            f"待实现规格摘要：\n{spec_summary}\n\n专项轨道：{t[0]}\n任务：{t[1]}\n所有结论必须基于代码库真实文件核实，严禁猜测。",
            schema=track_schema,
            role=f"Arch Grounding: {t[0]}",
        ),
    ),
    max_agents=4,
    max_seconds=240,
)
print(grounding)
```

---

## DAG B：按模块无冲突分片并行实现（大功能 / 全栈新产品适用）

当后端契约与 `bench.json` 已锁定，且前后端修改的文件集合**完全不重叠**时，可并行派发干净上下文的模块编码子 Agent：

```python
# scratch/workflow_parallel_build.py
bench_path = args["bench_path"]
prd_path = args["prd_path"]
slices = args["slices"]  # [{"name": "backend", "owned_paths": [...], "task": "..."}, ...]

slice_schema = {
    "type": "object",
    "properties": {
        "slice_name": {"type": "string"},
        "modified_files": {"type": "array", "items": {"type": "string"}},
        "local_check_cmd": {"type": "string"},
        "local_check_passed": {"type": "boolean"},
        "notes": {"type": "string"},
    },
    "required": ["slice_name", "modified_files", "local_check_cmd", "local_check_passed", "notes"],
}

phase("Parallel Slice Implementation")
results = await with_budget(
    lambda: parallel(
        slices,
        lambda s: agent(
            f"请严格按 PRD ({prd_path}) 与 Bench ({bench_path}) 实现模块分片【{s['name']}】。\n"
            f"你只允许新建或修改以下路径范围内的文件：{s['owned_paths']}\n"
            f"具体任务：{s['task']}\n"
            "完成后运行本模块最快单测/语法检查并如实汇报。",
            schema=slice_schema,
            role=f"Builder: {s['name']}",
        ),
    ),
    max_agents=4,
    max_seconds=600,
)
print(results)
```

---

## DAG C：独立裁判盲审循环（写代码的人绝不给自己判卷）

实现完成后，启动**未参与写代码的独立 Verifier Agent** 实跑 `bench_gate.py` 并审查测试真伪（拦截假 Mock、漏埋点或硬编码欺骗测试）：

```python
# scratch/workflow_blind_judge.py
bench_path = args["bench_path"]
project_root = args["project_root"]
prd_path = args.get("prd_path", "")

verdict_schema = {
    "type": "object",
    "properties": {
        "all_passed": {"type": "boolean"},
        "bench_run_summary": {"type": "string"},
        "hard_gate_or_redline_failures": {"type": "array", "items": {"type": "string"}},
        "fake_mock_or_missing_tracking": {"type": "array", "items": {"type": "string"}},
        "fix_instructions": {"type": "array", "items": {"type": "string"}},
    },
    "required": [
        "all_passed",
        "bench_run_summary",
        "hard_gate_or_redline_failures",
        "fake_mock_or_missing_tracking",
        "fix_instructions",
    ],
}

phase("Independent Blind Bench Judge")
verdict = await agent(
    f"你是铁面无私的独立盲审裁判（未参与任何业务代码编写）。\n"
    f"1. 读取验收基准：{bench_path}（及 PRD：{prd_path}）。\n"
    f"2. 在 {project_root} 实跑：\n"
    f"   `python3 ~/.agents/skills/prd-edge-bench/scripts/bench_gate.py run {bench_path} --cwd {project_root} --use-pass-k`\n"
    f"3. 审计 check_command 对应的测试源码与业务实现：确认真的校验了真实状态流转、边界防呆与 PRD 埋点事件（严禁永真断言或假 Mock 自嗨）。\n"
    f"4. 只要有任何 1 项未达标或存在偷懒假实现，all_passed 必须判 false 并输出精确到文件与原因的 fix_instructions。",
    schema=verdict_schema,
    role="Independent Blind Judge",
)

log("Blind Judge all_passed:", verdict["all_passed"])
print(verdict)
```
