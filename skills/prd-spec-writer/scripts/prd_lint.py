#!/usr/bin/env python3
"""
prd_lint.py — Structural & Anti-Slop Linter for Ultra-Clean Table-First PRDs (.xml & .md)

Enforces Yoang's finalized PRD standard:
  1. Opening has strictly 2 concise lines: 问题/背景 + 目的/价值 (no sprawling prose).
  2. Required chapters present: 需求说明, 埋点需求, 验收与红线, 技术实现方案（研发点击展开）.
  3. All UI images (<img> or ![...](...)) live INSIDE table cells of 需求说明 — zero loose images outside tables.
  4. Tiered tracking table includes BOTH 必要埋点 and 建议埋点 (with explicit Insight explanation).
  5. Product main sections (opening + 需求说明 + 验收与红线) have ZERO leaked code jargon or AI-slop clichés.
  6. Final 技术实现方案 chapter is properly marked for default folding (<details> in .md; H1 check for Feishu .xml).
  7. Optional --banned-terms / .prd-rules.json copy-ban check across all visible product sections.
"""

from __future__ import annotations

import argparse
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import List, Tuple

TECH_JARGON_PATTERNS = (
    r"\b[a-zA-Z0-9_-]+\.(?:py|ts|tsx|js|jsx|swift|go|sql|yaml|yml)\b",
    r"\b(?:SELECT|INSERT|UPDATE|ALTER\s+TABLE|CREATE\s+TABLE)\b",
    r"\b(?:Redis|Webhook|PostgreSQL|MySQL|MongoDB|Temporal)\b",
    r"\b[a-z]+_[a-z0-9_]{3,}\b",  # snake_case DB table/column or function names in product prose
    r"\b[A-Z][a-z0-9]+(?:[A-Z][a-z0-9]+){2,}\b",  # UpperCamelCase internal class names like HotwordPushGate
)

# Whitelisted common product/brand tokens that may match camel/snake patterns
JARGON_WHITELIST = {
    "PostHog", "TestFlight", "Google", "AppStore", "GitHub", "Figma",
    "WeChat", "iPhone", "Android", "HarmonyOS", "OpenAI", "Gemini", "YouTube",
}

SLOP_PATTERNS = (
    r"提升用户体验",
    r"优化用户体验",
    r"交互流畅自然",
    r"赋能",
    r"抓手",
    r"心智闭环",
    r"打造闭环",
    r"全面提升",
)

PLACEHOLDER_RE = re.compile(r"(\[模块/分支|\[1 句话讲清|\[短句规则|\bTODO\b|\bTBD\b|待补充)", re.IGNORECASE)


def strip_tags(s: str) -> str:
    return re.sub(r"<[^>]+>", " ", s)


def scan_product_prose(
    text: str,
    section_name: str,
    banned_terms: Tuple[str, ...],
    strict: bool,
    errors: List[str],
    warnings: List[str],
    check_jargon: bool = True,
) -> None:
    if PLACEHOLDER_RE.search(text):
        errors.append(f"[{section_name}] 仍包含未替换的模板占位符（{PLACEHOLDER_RE.search(text).group(0)}）。")

    for bad in banned_terms:
        if bad and bad in text:
            errors.append(f"[{section_name}] 检测到项目禁用词「{bad}」，请替换为规范产品术语。")

    for pat in SLOP_PATTERNS:
        m = re.search(pat, text)
        if m:
            msg = f"[{section_name}] 检测到空洞 AI Slop 套话「{m.group(0)}」，请改为具体动作或量化结果。"
            (errors if strict else warnings).append(msg)

    if check_jargon:
        for pat in TECH_JARGON_PATTERNS:
            for m in re.finditer(pat, text):
                tok = m.group(0)
                if tok in JARGON_WHITELIST:
                    continue
                msg = f"[{section_name}] 产品主正文疑似泄漏技术实现黑话 `{tok}` —— 请移入末章默认折叠的「技术实现方案」。"
                (errors if strict else warnings).append(msg)


def sanitize_feishu_xml(raw: str) -> str:
    """Match lark-cli's HTML-like XML parser tolerance (e.g. `<20%` or bare `&`)."""
    s = re.sub(r"<(?![/a-zA-Z!?])", "&lt;", raw)
    s = re.sub(r"&(?!(?:amp|lt|gt|quot|apos|#\d+|#x[0-9a-fA-F]+);)", "&amp;", s)
    return s


def lint_xml(raw: str, banned_terms: Tuple[str, ...], strict: bool) -> Tuple[List[str], List[str]]:
    errors: List[str] = []
    warnings: List[str] = []

    wrapped = f"<root>{sanitize_feishu_xml(raw)}</root>"
    try:
        root = ET.fromstring(wrapped)
    except ET.ParseError as exc:
        return [f"XML 语法解析失败（请检查标签闭合与属性引号）：{exc}"], []

    children = list(root)
    h1_indices = [i for i, el in enumerate(children) if el.tag == "h1"]
    if not h1_indices:
        errors.append("缺少一级章节标题 `<h1>`。")
        return errors, warnings

    # 1. Opening checks (before first <h1>)
    pre_h1 = [el for el in children[: h1_indices[0]] if el.tag != "title"]
    p_blocks = [el for el in pre_h1 if el.tag == "p"]
    non_p = [el.tag for el in pre_h1 if el.tag != "p"]
    if non_p:
        errors.append(f"开篇在首个 `<h1>` 前出现了多余元素 {non_p}（开篇只允许 2 行 `<p>`：问题/背景 + 目的/价值）。")
    if len(p_blocks) != 2:
        errors.append(f"开篇 `<p>` 段落数为 {len(p_blocks)}，极简规范要求严格等于 2 行（问题/背景 + 目的/价值）。")
    if len(p_blocks) >= 1 and "问题/背景" not in "".join(p_blocks[0].itertext()):
        errors.append("开篇第 1 行必须以 `问题/背景` 开头。")
    if len(p_blocks) >= 2 and "目的/价值" not in "".join(p_blocks[1].itertext()):
        errors.append("开篇第 2 行必须以 `目的/价值` 开头。")
    for idx, pb in enumerate(p_blocks, start=1):
        ptxt = "".join(pb.itertext()).strip()
        if len(ptxt) > 150:
            warnings.append(f"开篇第 {idx} 行长达 {len(ptxt)} 字，建议压缩至 1 句 100 字以内。")
        scan_product_prose(ptxt, f"开篇第{idx}行", banned_terms, strict, errors, warnings, check_jargon=True)

    # Split sections by <h1>
    sections = {}
    section_order = []
    for pos, h_idx in enumerate(h1_indices):
        title = "".join(children[h_idx].itertext()).strip()
        next_idx = h1_indices[pos + 1] if pos + 1 < len(h1_indices) else len(children)
        sections[title] = children[h_idx + 1 : next_idx]
        section_order.append(title)

    # 2. Required chapters & final chapter check
    required_prefixes = ["需求说明", "埋点需求", "验收与红线", "技术实现方案"]
    for req in required_prefixes:
        if not any(t.startswith(req) for t in section_order):
            errors.append(f"缺少必选章节 `<h1>{req}...</h1>`。")

    if section_order and not section_order[-1].startswith("技术实现方案"):
        errors.append(f"最后一个一级章节必须是 `技术实现方案（研发点击展开）`（当前末章为 `{section_order[-1]}`），以便飞书设为默认折叠。")

    # 3. Check loose images outside <td> across the entire XML
    for el in children:
        if el.tag == "img":
            errors.append("检测到散落在表格外部的顶层 `<img/>`！所有原型与设计图必须嵌入 `需求说明` 三列主表的 `<td>` 单元格内。")
        elif el.tag != "table":
            for sub in el.iter("img"):
                errors.append(f"检测到位于 `<{el.tag}>` 内的非表格图片 `<img/>`！图片必须全部放入表格 `<td>` 内。")

    # 4. Inspect 需求说明 3-col table
    for t_name, els in sections.items():
        if t_name.startswith("核心流程"):
            long_paras = ["".join(e.itertext()).strip() for e in els if e.tag == "p" and len("".join(e.itertext()).strip()) > 60]
            if long_paras:
                warnings.append("[核心流程] 存在超过 60 字的说明段落；极简规范要求有流程直接出画板，不要长文字。")
            if not any(e.tag == "whiteboard" for e in els):
                errors.append("[核心流程] 章节下未找到 `<whiteboard>` 原生画板（若无需画板，请直接删去整个 `核心流程` 章节）。")

        elif t_name.startswith("需求说明"):
            tables = [e for e in els if e.tag == "table"]
            if len(tables) != 1:
                errors.append(f"[需求说明] 必须且仅能由 1 张三列主表承载（当前检测到 {len(tables)} 张表）。")
            else:
                tbl = tables[0]
                extra_p = [e for e in els if e.tag == "p" and len("".join(e.itertext()).strip()) > 0]
                if extra_p:
                    warnings.append("[需求说明] 表格外存在额外文字段落，建议全部收进三列主表内。")
                rows = list(tbl.findall(".//tbody/tr")) or list(tbl.findall("./tr"))[1:]
                if not rows:
                    errors.append("[需求说明] 主表为空，至少需要 1 行功能模块说明。")
                img_count = 0
                for r_i, tr in enumerate(rows, start=1):
                    tds = list(tr.findall("./td"))
                    if len(tds) != 3:
                        errors.append(f"[需求说明] 第 {r_i} 行列数为 {len(tds)}，必须严格为 3 列（模块 | 需求说明 | 原型&设计稿）。")
                        continue
                    mod_txt = "".join(tds[0].itertext()).strip()
                    desc_txt = "".join(tds[1].itertext()).strip()
                    scan_product_prose(f"{mod_txt} {desc_txt}", f"需求说明:第{r_i}行", banned_terms, strict, errors, warnings, check_jargon=True)
                    if list(tds[0].iter("img")) or list(tds[1].iter("img")):
                        errors.append(f"[需求说明] 第 {r_i} 行把图片放进了第 1/2 列，图片只能放在第 3 列 `原型&设计稿`。")
                    imgs_col3 = list(tds[2].iter("img"))
                    img_count += len(imgs_col3)
                if img_count == 0:
                    warnings.append("[需求说明] 第 3 列尚未嵌入任何 `<img/>` 原型/设计图（纯后端需求除外，涉及前端页面请补齐 `@2x` 切图嵌表）。")

        elif t_name.startswith("埋点需求"):
            full_track_txt = " ".join("".join(e.itertext()) for e in els)
            if "必要埋点" not in full_track_txt:
                errors.append("[埋点需求] 缺少 `必要埋点` 分层标记。")
            if "建议埋点" not in full_track_txt:
                errors.append("[埋点需求] 缺少 `建议埋点` 分层标记（用于沉淀后续产品迭代 Insight）。")
            if "Insight" not in full_track_txt and "insight" not in full_track_txt:
                warnings.append("[埋点需求] 建议埋点的用途列建议显式写明 `Insight：...` 分析价值。")
            # Check banned copy words in tracking descriptions too (exclude code tags)
            non_code_parts = []
            for e in els:
                xml_s = ET.tostring(e, encoding="unicode")
                xml_no_code = re.sub(r"<code>.*?</code>", " ", xml_s, flags=re.DOTALL)
                non_code_parts.append(strip_tags(xml_no_code))
            scan_product_prose(" ".join(non_code_parts), "埋点需求", banned_terms, strict, errors, warnings, check_jargon=False)

        elif t_name.startswith("验收与红线"):
            acc_txt = " ".join("".join(e.itertext()) for e in els)
            scan_product_prose(acc_txt, "验收与红线", banned_terms, strict, errors, warnings, check_jargon=True)
            if not re.search(r"(\d+\s*%|0\s*处|\d+×\d+|\d+x\d+|100%|0%)", acc_txt):
                errors.append("[验收与红线] 缺少可量化的数字或 `0%` 红线指标。")

    return errors, warnings


def lint_markdown(raw: str, banned_terms: Tuple[str, ...], strict: bool) -> Tuple[List[str], List[str]]:
    errors: List[str] = []
    warnings: List[str] = []

    # Separate folded <details> tech block first
    details_m = re.search(r"<details>.*?</details>", raw, flags=re.DOTALL | re.IGNORECASE)
    if not details_m:
        errors.append("Markdown PRD 末尾缺少 `<details><summary>...技术实现方案...</summary>...</details>` 默认折叠块。")
        visible_md = raw
    else:
        if "技术实现方案" not in details_m.group(0):
            errors.append("末尾 `<details>` 折叠块标题未注明 `技术实现方案`。")
        visible_md = raw[: details_m.start()].strip()

    lines = [ln for ln in visible_md.splitlines()]
    # Find first heading after title
    h_indices = [i for i, ln in enumerate(lines) if re.match(r"^#{1,2}\s+", ln)]
    if len(h_indices) < 2:
        errors.append("Markdown PRD 缺少必要的章节标题（需求说明 / 埋点需求 / 验收与红线）。")
        return errors, warnings

    # Opening lines between title (h_indices[0]) and first section heading (h_indices[1])
    opening_paras = [ln.strip() for ln in lines[h_indices[0] + 1 : h_indices[1]] if ln.strip()]
    if len(opening_paras) != 2:
        errors.append(f"开篇非空行数应严格等于 2 行（问题/背景 + 目的/价值），当前为 {len(opening_paras)} 行。")
    else:
        if "问题/背景" not in opening_paras[0]:
            errors.append("开篇第 1 行必须包含 `问题/背景`。")
        if "目的/价值" not in opening_paras[1]:
            errors.append("开篇第 2 行必须包含 `目的/价值`。")
        for idx, p in enumerate(opening_paras, start=1):
            scan_product_prose(p, f"开篇第{idx}行", banned_terms, strict, errors, warnings, check_jargon=True)

    for req in ("需求说明", "埋点需求", "验收与红线"):
        if not re.search(rf"^#{{1,2}}\s+{req}", visible_md, flags=re.MULTILINE):
            errors.append(f"缺少一级/二级章节 `# {req}`。")

    # Check loose images outside markdown table rows
    for idx, ln in enumerate(lines, start=1):
        s = ln.strip()
        if ("![" in s or "<img" in s) and not s.startswith("|"):
            errors.append(f"第 {idx} 行存在散落在表格外的图片 `{s[:50]}` —— 图片必须全部嵌入 `需求说明` 三列表格单元格内。")

    if "必要埋点" not in visible_md or "建议埋点" not in visible_md:
        errors.append("[埋点需求] 必须同时标注 `必要埋点` 与 `建议埋点`（含 Insight 用途）。")

    # Strip backtick code spans in tracking section before jargon/copy checks
    no_track = re.split(r"^#{1,2}\s+埋点需求", visible_md, flags=re.MULTILINE)[0]
    scan_product_prose(no_track, "主正文", banned_terms, strict, errors, warnings, check_jargon=True)

    return errors, warnings


def main() -> int:
    ap = argparse.ArgumentParser(description="Lint an Ultra-Clean Table-First PRD (.xml or .md)")
    ap.add_argument("path", help="Path to PRD .xml or .md file")
    ap.add_argument("--banned-terms", default="", help="Comma-separated banned product terms (e.g. '旧词A,旧词B')")
    ap.add_argument("--rules-file", default="", help="Optional JSON rules file with {'banned_terms': [...]}")
    ap.add_argument("--strict", action="store_true", help="Treat jargon leaks and AI-slop clichés as hard errors")
    args = ap.parse_args()

    banned_list = [x.strip() for x in args.banned_terms.split(",") if x.strip()]
    if args.rules_file:
        import json as _json
        banned_list.extend(_json.loads(Path(args.rules_file).read_text(encoding="utf-8")).get("banned_terms", []))

    p = Path(args.path).expanduser().resolve()
    if not p.exists():
        print(f"[ERROR] File not found: {p}", file=sys.stderr)
        return 1

    raw = p.read_text(encoding="utf-8")
    is_xml = p.suffix.lower() == ".xml" or raw.lstrip().startswith("<title>")
    banned_tuple = tuple(dict.fromkeys(banned_list))
    errors, warnings = lint_xml(raw, banned_tuple, args.strict) if is_xml else lint_markdown(raw, banned_tuple, args.strict)

    kind = "Feishu-XML" if is_xml else "Markdown"
    print(f"=== Ultra-Clean PRD Lint ({kind}, banned_terms={len(banned_tuple)}): {p.name} ===")
    for w in warnings:
        print(f"  [WARN]  {w}")
    for e in errors:
        print(f"  [ERROR] {e}")

    if errors:
        print(f"\n[PRD LINT FAILED] {len(errors)} error(s), {len(warnings)} warning(s).")
        return 1

    print(f"\n[PRD LINT PASSED] 0 errors, {len(warnings)} warning(s). 结构极简、图在表内、埋点分层、末章折叠契约校验通过。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
