#!/usr/bin/env python3
"""
bench_gate.py — Deterministic Anti-Slop Linter, Acceptance Runner (`pass^k`),
and Markdown / Feishu-XML Renderer for the multi-skill suite (`prd-edge-bench`,
`prd-spec-writer`, `interactive-prototype`, `bench-driven-dev`).

Zero external dependencies (Python 3.8+ standard library only).

Subcommands:
  init               Scaffold a starter bench.json file
  lint               Validate completeness, 4-category coverage, 0/1/2 anchors, and anti-slop rules
  run                Execute automated check_commands (supports --use-pass-k / --repeat k)
  render-md          Render bench.json into a clean Markdown Bench appendix
  render-feishu-xml  Render bench.json into ultra-clean Feishu XML tables (`验收与红线` + folded `技术实现方案`)
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

REQUIRED_CATEGORIES = (
    "happy_path",
    "boundary_extreme",
    "negative_or_restraint",
    "recovery_or_degradation",
)

CATEGORY_LABELS_CN = {
    "happy_path": "主链路闭环 (Happy Path)",
    "boundary_extreme": "边界与极端场景 (Boundary & Extreme)",
    "negative_or_restraint": "反例与克制静默 (Negative / Sit-)",
    "recovery_or_degradation": "异常恢复与降级自愈 (Recovery & Fallback)",
}

VALID_MODES = ("prd", "prototype", "product")

SLOP_PATTERNS = [
    r"提升用户体验",
    r"优化用户体验",
    r"交互流畅自然",
    r"响应迅速",
    r"高性能低延迟",
    r"智能处理",
    r"智能推荐",
    r"合理提示",
    r"友好提示",
    r"妥善处理",
    r"做好兼容",
    r"无缝衔接",
    r"赋能",
    r"抓手",
    r"心智闭环",
    r"\bseamless(?:ly)?\b",
    r"\bintuitive\s+ui\b",
    r"\brobust\s+handling\b",
    r"\buser[- ]friendly\b",
]

CONCRETE_ANCHOR_RE = re.compile(
    r"(\d+\s*(ms|s|秒|分钟|min|h|小时|px|%|条|次|字|字符|MB|KB|行|层)|"
    r"HTTP\s*\d{3}|\b[245]\d{2}\b|<=|>=|==|!=|≤|≥|= 0|"
    r"`[^`]+`|[a-zA-Z_]+_[a-zA-Z0-9_]+|true|false|N\s*[=<>≥≤])",
    re.IGNORECASE,
)

PLACEHOLDER_RE = re.compile(r"(\bTODO\b|\bTBD\b|\bFIXME\b|PLACEHOLDER|待补充|待定|\.\.\.)", re.IGNORECASE)


def now_iso() -> str:
    tz = dt.timezone(dt.timedelta(hours=8))
    return dt.datetime.now(tz).replace(microsecond=0).isoformat()


def esc_xml(s: str) -> str:
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def load_json(path: Path) -> Dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise SystemExit(f"[ERROR] Failed to parse JSON at {path}: {exc}")


def check_slop(text: str, field_label: str, warnings: List[str], errors: List[str], strict: bool) -> None:
    if not text:
        return
    for pat in SLOP_PATTERNS:
        m = re.search(pat, text, re.IGNORECASE)
        if m and not CONCRETE_ANCHOR_RE.search(text):
            msg = (
                f"{field_label}: 检测到无量化/无状态锚点的空洞套话「{m.group(0)}」"
                f" —— 请改写为可观测的具体数值、状态字段、像素视口或明确动作。"
            )
            (errors if strict else warnings).append(msg)


def cmd_init(args: argparse.Namespace) -> int:
    out_path = Path(args.out).expanduser().resolve()
    if out_path.exists() and not args.force:
        print(f"[ERROR] {out_path} already exists. Pass --force to overwrite.", file=sys.stderr)
        return 1

    template_path = Path(__file__).resolve().parent.parent / "assets" / "bench-spec.template.json"
    data = load_json(template_path) if template_path.exists() else {"schema_version": "1.0"}
    data["title"] = args.title or "新产品/新功能 Bench"
    data["mode"] = args.mode
    data["updated_at"] = now_iso()

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[OK] Initialized Bench spec at {out_path} (mode={args.mode})")
    return 0


def lint_bench_data(
    data: Dict[str, Any],
    strict_lock: bool = False,
    require_commands: bool = False,
    prd_text: str | None = None,
) -> Tuple[List[str], List[str]]:
    errors: List[str] = []
    warnings: List[str] = []

    mode = data.get("mode", "prd")
    if mode not in VALID_MODES:
        errors.append(f"mode 必须是 {VALID_MODES} 之一，当前为: {mode!r}")

    need_cmds = require_commands or mode in ("prototype", "product")

    title = str(data.get("title", "")).strip()
    if not title or title == "示例功能名称":
        errors.append("title 未填写真实功能名称（严禁保留模板默认『示例功能名称』）。")

    goal = str(data.get("goal", "")).strip()
    if len(goal) < 20:
        errors.append("goal 过短（< 20 字）：必须写清楚谁在什么处境下触发什么动作、达成什么确定性结果。")
    check_slop(goal, "goal", warnings, errors, strict_lock)

    non_goals = data.get("non_goals")
    if not isinstance(non_goals, list) or len(non_goals) < 1:
        errors.append("non_goals 至少需明确列出 1 条『本次坚决不做』的边界。")

    hard_gates = data.get("hard_gates")
    if not isinstance(hard_gates, list) or len(hard_gates) < 2:
        errors.append("hard_gates 至少需要 2 条可做 Yes/No 判定的客观硬门槛。")
    else:
        for idx, hg in enumerate(hard_gates):
            label = f"hard_gates[{idx}]({hg.get('id', '?')})"
            crit = str(hg.get("criterion", "")).strip()
            if len(crit) < 12:
                errors.append(f"{label}: criterion 描述过短，无法客观判定 Yes/No。")
            check_slop(crit, label, warnings, errors, strict_lock)
            if strict_lock and PLACEHOLDER_RE.search(crit):
                errors.append(f"{label}: 仍含未决占位符（TODO/TBD/...）。")

    redlines = data.get("redlines_hv")
    if not isinstance(redlines, list) or len(redlines) < 1:
        errors.append("redlines_hv 至少需要 1 条一票否决安全/正确性红线。")
    else:
        for idx, hv in enumerate(redlines):
            desc = str(hv.get("description", "")).strip()
            if len(desc) < 12:
                errors.append(f"redlines_hv[{idx}]({hv.get('id', '?')}): description 过短。")

    rubrics = data.get("rubric_0_1_2")
    if not isinstance(rubrics, list) or len(rubrics) < 1:
        errors.append("rubric_0_1_2 至少需要 1 个『好与坏 (0/1/2)』质量衡量维度。")
    else:
        for idx, rub in enumerate(rubrics):
            label = f"rubric_0_1_2[{idx}]({rub.get('id', '?')})"
            for key in ("dimension", "score_2_good", "score_1_acceptable_gap", "score_0_bad", "good_example", "bad_example"):
                val = str(rub.get(key, "")).strip()
                min_len = 4 if key == "dimension" else 14
                if len(val) < min_len:
                    errors.append(f"{label}.{key} 缺失或过于笼统（< {min_len} 字），必须写出可观察的具体表现与真实正反例。")
                check_slop(val, f"{label}.{key}", warnings, errors, strict_lock)
                if strict_lock and PLACEHOLDER_RE.search(val):
                    errors.append(f"{label}.{key}: 仍含未决占位符（TODO/TBD/...）。")

    cases = data.get("acceptance_cases")
    seen_cats = set()
    automated_cmd_count = 0
    if not isinstance(cases, list):
        errors.append("acceptance_cases 必须是列表，且至少包含 4 条黄金验收用例。")
    else:
        if len(cases) < 4:
            errors.append("acceptance_cases 至少需要 4 条黄金验收用例，完整覆盖主链路、极端边界、反例克制、异常恢复。")
        for idx, ac in enumerate(cases):
            label = f"acceptance_cases[{idx}]({ac.get('id', '?')})"
            cat = str(ac.get("category", "")).strip()
            if cat not in REQUIRED_CATEGORIES:
                errors.append(f"{label}: category={cat!r} 非法，必须是 {REQUIRED_CATEGORIES} 之一。")
            else:
                seen_cats.add(cat)
            for key in ("title", "given", "when", "then"):
                val = str(ac.get(key, "")).strip()
                min_len = 5 if key == "title" else 12
                if len(val) < min_len:
                    errors.append(f"{label}.{key} 过短（< {min_len} 字），必须写清具体前置数据、触发动作与可断言结果。")
                if key == "then":
                    check_slop(val, f"{label}.then", warnings, errors, strict_lock)
                if strict_lock and PLACEHOLDER_RE.search(val):
                    errors.append(f"{label}.{key}: 仍含未决占位符（TODO/TBD/...）。")
            if str(ac.get("check_command", "")).strip():
                automated_cmd_count += 1

        missing_cats = [c for c in REQUIRED_CATEGORIES if c not in seen_cats]
        if missing_cats:
            errors.append(f"acceptance_cases 缺少必测类别: {missing_cats}（严禁只写正常流程漏掉边界/反例/恢复）。")

    if isinstance(hard_gates, list):
        for hg in hard_gates:
            if str(hg.get("check_command", "")).strip():
                automated_cmd_count += 1

    if need_cmds and automated_cmd_count == 0:
        errors.append(
            f"当前 mode={mode!r}（原型或产品代码交付），但 hard_gates 与 acceptance_cases 中没有任何可执行的 check_command！"
        )

    ui_contract = data.get("ui_contract")
    if ui_contract is not None:
        if not isinstance(ui_contract, dict):
            errors.append("ui_contract 必须是对象或 null。")
        else:
            if ui_contract.get("in_frame_debug_clutter_allowed") is True:
                errors.append("ui_contract.in_frame_debug_clutter_allowed 必须为 false（端内严禁塞入调试横幅或规则说明）。")
            vps = ui_contract.get("viewports", [])
            if not isinstance(vps, list) or len(vps) < 1:
                errors.append("ui_contract.viewports 至少需指定 1 个验收视口（移动端建议 ['393x835', '320x667']）。")

    open_qs = data.get("open_questions", [])
    if isinstance(open_qs, list):
        unresolved = [q for q in open_qs if not (isinstance(q, dict) and q.get("status") == "resolved")]
        if unresolved and strict_lock:
            errors.append(
                f"open_questions 仍有 {len(unresolved)} 个未拍板模糊问题 ——『当产品还是模糊的时候 rubric 就写不了』，请先与用户确认清零。"
            )
        elif unresolved:
            warnings.append(f"open_questions 尚有 {len(unresolved)} 个待确认分叉（正式锁版前需加 --strict-lock 清零）。")

    if prd_text is not None:
        for line_no, line in enumerate(prd_text.splitlines(), start=1):
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or stripped.startswith(">"):
                continue
            check_slop(stripped, f"PRD:L{line_no}", warnings, errors, False)

    return errors, warnings


def cmd_lint(args: argparse.Namespace) -> int:
    bench_path = Path(args.bench).expanduser().resolve()
    data = load_json(bench_path)
    prd_text = None
    if args.prd:
        prd_path = Path(args.prd).expanduser().resolve()
        if not prd_path.exists():
            print(f"[ERROR] PRD file not found: {prd_path}", file=sys.stderr)
            return 1
        prd_text = prd_path.read_text(encoding="utf-8")

    errors, warnings = lint_bench_data(
        data,
        strict_lock=args.strict_lock,
        require_commands=args.require_commands,
        prd_text=prd_text,
    )

    print(f"=== Bench Gate Lint: {data.get('title', bench_path.name)} (mode={data.get('mode')}) ===")
    for w in warnings:
        print(f"  [WARN]  {w}")
    for e in errors:
        print(f"  [ERROR] {e}")

    if errors:
        print(f"\n[LINT FAILED] {len(errors)} error(s), {len(warnings)} warning(s).")
        return 1

    print(
        f"\n[LINT PASSED] 0 errors, {len(warnings)} warning(s) | "
        f"HardGates={len(data.get('hard_gates', []))} | "
        f"Redlines={len(data.get('redlines_hv', []))} | "
        f"Rubrics={len(data.get('rubric_0_1_2', []))} | "
        f"AcceptanceCases={len(data.get('acceptance_cases', []))}"
    )
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    bench_path = Path(args.bench).expanduser().resolve()
    data = load_json(bench_path)
    cwd = Path(args.cwd).expanduser().resolve() if args.cwd else bench_path.parent

    errors, _ = lint_bench_data(data, strict_lock=True, require_commands=True)
    if errors:
        print("[RUN ABORTED] bench.json 未通过严格门禁校验，请先修复 lint 错误：", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1

    repeat = max(1, args.repeat or int(data.get("pass_k", 1) or 1)) if args.use_pass_k else max(1, args.repeat or 1)

    tasks: List[Tuple[str, str, str]] = []
    for hg in data.get("hard_gates", []):
        cmd = str(hg.get("check_command", "")).strip()
        if cmd:
            tasks.append(("HardGate", f"{hg.get('id')}: {hg.get('title')}", cmd))
    for ac in data.get("acceptance_cases", []):
        cmd = str(ac.get("check_command", "")).strip()
        if cmd:
            tasks.append((f"Case[{ac.get('category')}]", f"{ac.get('id')}: {ac.get('title')}", cmd))

    print(f"=== Running Executable Bench: {data.get('title')} ({len(tasks)} checks x {repeat} round(s), cwd={cwd}) ===")
    results: List[Dict[str, Any]] = []
    all_ok = True

    for r_idx in range(1, repeat + 1):
        if repeat > 1:
            print(f"\n--- Round {r_idx}/{repeat} (pass^{repeat}) ---")
        for kind, label, cmd in tasks:
            t0 = time.time()
            proc = subprocess.run(cmd, shell=True, cwd=str(cwd), capture_output=True, text=True, timeout=args.timeout)
            elapsed = round(time.time() - t0, 2)
            passed = proc.returncode == 0
            if not passed:
                all_ok = False
            status_str = "PASS" if passed else f"FAIL(exit={proc.returncode})"
            print(f"  [{status_str}] {kind} | {label} ({elapsed}s)")
            if not passed:
                snippet = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()[-600:]
                if snippet:
                    print(f"    output: {snippet}")
            results.append(
                {
                    "round": r_idx,
                    "kind": kind,
                    "label": label,
                    "command": cmd,
                    "passed": passed,
                    "returncode": proc.returncode,
                    "elapsed_s": elapsed,
                }
            )

    passed_cnt = sum(1 for r in results if r["passed"])
    total_cnt = len(results)
    verdict = "BENCH PASSED (可交付)" if all_ok else "BENCH FAILED (严禁带病交付)"
    print(f"\n=== [{verdict}] {passed_cnt}/{total_cnt} checks green across {repeat} round(s) ===")

    if args.report_out:
        rp = Path(args.report_out).expanduser().resolve()
        lines = [
            f"# Bench 自动验收报告：{data.get('title')}",
            "",
            f"- **验收时间**：`{now_iso()}`",
            f"- **总判定**：**{verdict}**（`{passed_cnt}/{total_cnt}` 通过，连续轮次 `k={repeat}`）",
            "",
            "| 轮次 | 类型 | 验收项 | 耗时 | 结果 |",
            "| --- | --- | --- | --- | --- |",
        ]
        for r in results:
            mark = "PASS" if r["passed"] else f"FAIL ({r['returncode']})"
            lines.append(f"| {r['round']} | `{r['kind']}` | {r['label']} | `{r['elapsed_s']}s` | **{mark}** |")
        rp.parent.mkdir(parents=True, exist_ok=True)
        rp.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"[OK] Wrote Bench execution report to {rp}")

    return 0 if all_ok else 2


def render_markdown(data: Dict[str, Any]) -> str:
    lines: List[str] = [
        f"## 验收 Bench：{data.get('title', '')}",
        "",
        f"- **核心 Goal**：{data.get('goal', '')}",
    ]
    non_goals = data.get("non_goals", [])
    if non_goals:
        lines.append("- **明确不做（Non-Goals）**：" + "；".join(str(x) for x in non_goals))
    pass_k = data.get("pass_k")
    if pass_k:
        lines.append(f"- **连续稳定性要求**：关键验收项连续运行 `pass^{pass_k}` 零红线、100% 过关")
    lines.append("")

    lines.append("### 1. Hard Gates（Yes/No 硬门槛）与一票否决红线（HV）")
    lines.append("")
    lines.append("| 编号 | 类型 | 验收项目 | 客观判定标准（错一处即不通过） |")
    lines.append("| --- | --- | --- | --- |")
    for hg in data.get("hard_gates", []):
        lines.append(f"| `{hg.get('id', '')}` | 硬门槛 (Yes/No) | {hg.get('title', '')} | {hg.get('criterion', '')} |")
    for hv in data.get("redlines_hv", []):
        lines.append(f"| `{hv.get('id', '')}` | **一票否决红线 (HV)** | **{hv.get('title', '')}** | {hv.get('description', '')} |")
    lines.append("")

    lines.append("### 2. 好与坏的衡量标准（0 / 1 / 2 质量标尺与正反例）")
    lines.append("")
    for rub in data.get("rubric_0_1_2", []):
        lines.append(f"#### `{rub.get('id', '')}` {rub.get('dimension', '')}")
        if rub.get("applies_when"):
            lines.append(f"- **适用与分母口径**：{rub.get('applies_when')}")
        lines.append(f"- **`2 分（好）`**：{rub.get('score_2_good', '')}")
        lines.append(f"- **`1 分（及格但有短板）`**：{rub.get('score_1_acceptable_gap', '')}")
        lines.append(f"- **`0 分（坏）`**：{rub.get('score_0_bad', '')}")
        lines.append(f"- **正例（Good Case）**：{rub.get('good_example', '')}")
        lines.append(f"- **反例（Bad Case）**：{rub.get('bad_example', '')}")
        lines.append("")

    lines.append("### 3. 四类黄金验收用例集（Acceptance Cases）")
    lines.append("")
    lines.append("| 用例 ID | 类别 | 场景名称 | Given（前置处境与数据） | When（触发动作） | Then（确定性预期结果） |")
    lines.append("| --- | --- | --- | --- | --- | --- |")
    for ac in data.get("acceptance_cases", []):
        cat = ac.get("category", "")
        cat_cn = CATEGORY_LABELS_CN.get(cat, cat)
        lines.append(
            f"| `{ac.get('id', '')}` | {cat_cn} | {ac.get('title', '')} | "
            f"{ac.get('given', '')} | {ac.get('when', '')} | {ac.get('then', '')} |"
        )
    lines.append("")
    return "\n".join(lines)


def render_feishu_xml(data: Dict[str, Any], bench_filename: str = "bench.json") -> str:
    """Render ultra-clean Feishu XML blocks for folded `技术实现方案（研发点击展开）`."""
    rows = []
    pass_k = data.get("pass_k", 3)
    for hg in data.get("hard_gates", []):
        rows.append(
            (
                f"硬门槛 {hg.get('id', '')}｜{hg.get('title', '')}",
                esc_xml(hg.get("criterion", "")),
            )
        )
    for ac in data.get("acceptance_cases", []):
        cat_cn = CATEGORY_LABELS_CN.get(ac.get("category", ""), ac.get("category", ""))
        rows.append(
            (
                f"{ac.get('id', '')} · {cat_cn}",
                f"Given：{esc_xml(ac.get('given', ''))} → When：{esc_xml(ac.get('when', ''))} → Then：{esc_xml(ac.get('then', ''))}",
            )
        )
    rows.append(
        (
            "自动化 Bench 契约文件",
            f"绑定 {esc_xml(bench_filename)}（要求 pass^{pass_k} 连续运行全绿且 0 红线）。",
        )
    )

    tr_xml = "".join(
        f'<tr><td vertical-align="top"><p><b>{esc_xml(k)}</b></p></td><td vertical-align="top"><p>{v}</p></td></tr>'
        for k, v in rows
    )
    return (
        '<table><colgroup><col width="180"/><col width="600"/></colgroup>'
        '<thead><tr>'
        '<th background-color="light-gray" vertical-align="top"><p><b>验收与工程项</b></p></th>'
        '<th background-color="light-gray" vertical-align="top"><p><b>确定性断言与 Bench 契约</b></p></th>'
        f"</tr></thead><tbody>{tr_xml}</tbody></table>"
    )


def cmd_render_md(args: argparse.Namespace) -> int:
    bench_path = Path(args.bench).expanduser().resolve()
    md = render_markdown(load_json(bench_path))
    if args.out:
        out_path = Path(args.out).expanduser().resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(md, encoding="utf-8")
        print(f"[OK] Rendered Markdown Bench section to {out_path}")
    else:
        print(md)
    return 0


def cmd_render_feishu_xml(args: argparse.Namespace) -> int:
    bench_path = Path(args.bench).expanduser().resolve()
    xml = render_feishu_xml(load_json(bench_path), bench_path.name)
    if args.out:
        out_path = Path(args.out).expanduser().resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(xml + "\n", encoding="utf-8")
        print(f"[OK] Rendered Feishu XML Bench table to {out_path}")
    else:
        print(xml)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="PRD Edge-Case & Bench Gate CLI")
    sub = parser.add_subparsers(dest="subcommand", required=True)

    p_init = sub.add_parser("init", help="Initialize a starter bench.json")
    p_init.add_argument("--out", required=True, help="Output path for bench.json")
    p_init.add_argument("--title", default="新产品/新功能 Bench", help="Feature or product title")
    p_init.add_argument("--mode", choices=VALID_MODES, default="prd", help="Delivery mode: prd | prototype | product")
    p_init.add_argument("--force", action="store_true", help="Overwrite existing file")
    p_init.set_defaults(func=cmd_init)

    p_lint = sub.add_parser("lint", help="Lint bench.json against AI-slop and missing edge cases")
    p_lint.add_argument("bench", help="Path to bench.json")
    p_lint.add_argument("--prd", help="Optional path to PRD file for anti-slop prose scanning")
    p_lint.add_argument("--strict-lock", action="store_true", help="Fail on open_questions, placeholders, or unanchored slop")
    p_lint.add_argument("--require-commands", action="store_true", help="Require executable check_command entries")
    p_lint.set_defaults(func=cmd_lint)

    p_run = sub.add_parser("run", help="Execute automated check_command gates in bench.json")
    p_run.add_argument("bench", help="Path to bench.json")
    p_run.add_argument("--cwd", help="Working directory for running check commands")
    p_run.add_argument("--repeat", type=int, default=None, help="Repeat all checks k times (pass^k)")
    p_run.add_argument("--use-pass-k", action="store_true", help="Use pass_k from bench.json as default repeat count")
    p_run.add_argument("--timeout", type=int, default=180, help="Per-command timeout in seconds")
    p_run.add_argument("--report-out", help="Optional path to write Markdown execution report")
    p_run.set_defaults(func=cmd_run)

    p_md = sub.add_parser("render-md", help="Render bench.json into clean Markdown")
    p_md.add_argument("bench", help="Path to bench.json")
    p_md.add_argument("--out", help="Optional output markdown file path")
    p_md.set_defaults(func=cmd_render_md)

    p_xml = sub.add_parser("render-feishu-xml", help="Render bench.json into Feishu XML table for folded tech chapter")
    p_xml.add_argument("bench", help="Path to bench.json")
    p_xml.add_argument("--out", help="Optional output XML file path")
    p_xml.set_defaults(func=cmd_render_feishu_xml)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
