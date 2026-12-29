# PRD & Bench-Driven Dev Skills

[中文](./README.md) | **English**

> **`Goal and Bench (Rubric) is everything all you need.`**
> A modular 4-skill suite for AI coding agents that cleanly decouples **Product Definition (Ultra-Clean Table PRDs)** from **Execution (Bench-First Multi-Agent Coding & Blind Verification)** — eliminating 20-paragraph AI-slop PRDs, static fake mockups, and context-rotted code.

Compatible with **Antigravity** (`~/.agents/skills`), **Claude Code** (`~/.claude/skills`), **Codex** (`~/.codex/skills`), and any agent runtime supporting the `SKILL.md` standard. Zero third-party Python dependencies.

---

## Why 4 Decoupled Skills Instead of One Monolith?

1. **If you can't write the Rubric, the product definition is still fuzzy**: Vague adjectives ("seamless UX", "smart recommendations") turn into hallucinated edge cases in code. Forcing `Yes/No` Hard Gates, `0/1/2` observable rubrics, and positive/negative fixtures flushes out every ambiguity up front.
2. **Writing a PRD is itself an act of coding**: Disconnected prose becomes AI slop, yet dumping 20 raw database fields into the main doc makes humans stop reading. Our **Ultra-Clean Table-First PRD** keeps the visible body scannable in 60 seconds (2-line opening, flow diagram on demand, 3-column table with embedded `@2x` UI screenshots, tiered tracking table) while tucking exact file paths, schemas, and `bench.json` into a **default-folded final technical chapter**.
3. **Multi-agent DAG divide-and-conquer against single-window context rot**: Reading tens of thousands of lines of code, red-teaming edge cases, implementing modules, and grading your own code in one context window degrades quality fast. Each skill owns one sharp stage and leverages parallel Python DAGs (`run_workflow`) plus an independent blind judge.

```mermaid
flowchart LR
  G["Codebase Grounding"] --> S1["1. prd-spec-writer<br/>Ultra-Clean Table PRD"]
  S1 <-->|"12D Red-Team & Lock"| S2["2. prd-edge-bench<br/>Edge Cases & bench.json"]
  S1 <-->|"@2x Captures / UX Loop"| S3["3. interactive-prototype<br/>State-Complete Prototype"]
  S2 <-->|"Shared Fixtures"| S3
  S2 -->|"Folded Tech Spec + bench.json"| S4["4. bench-driven-dev<br/>Bench-First DAG Coding & Blind Judge"]
```

---

## The 4-Skill Suite

| Skill | Stage | What It Enforces & Includes |
| --- | --- | --- |
| **[`prd-spec-writer`](./skills/prd-spec-writer/SKILL.md)** | **Ultra-Clean Table PRD** | 2-line opening (`Problem/Context` + `Goal/Value`) → on-demand native flow whiteboard → 3-column `需求说明` table with all `@2x` UI screenshots embedded inside table cells → tiered `埋点需求` (`Required` vs `Recommended Insight`) → quantified `验收与红线` → **default-folded** final `技术实现方案`. Includes [`prd_lint.py`](./skills/prd-spec-writer/scripts/prd_lint.py) & [`feishu_prd_publish.py`](./skills/prd-spec-writer/scripts/feishu_prd_publish.py). |
| **[`prd-edge-bench`](./skills/prd-edge-bench/SKILL.md)** | **12D Edge-Case Red-Teaming & Bench** | 12-dimension edge-case sweep (80% engineering auto-decisions vs. 20% plain-language product trade-off choices) + 4-layer `bench.json` (`Hard Gates`, `HV Redlines` & `pass^k`, `0/1/2` rubric with `Sit+/Sit-` denominator isolation, 4 golden case categories). Includes [`bench_gate.py`](./skills/prd-edge-bench/scripts/bench_gate.py). |
| **[`interactive-prototype`](./skills/interactive-prototype/SKILL.md)** | **Runnable Prototype & `@2x` Captures** | Realistic data fixtures across full state machines (`N=0/1/>=2`, empty, disabled validation, receipt, offline), 100% pure in-frame UI + external state switcher, dual-viewport (`393×835` & `320×667`) checks, and `@2x` screenshot export for PRD tables. |
| **[`bench-driven-dev`](./skills/bench-driven-dev/SKILL.md)** | **Bench-First Coding & Blind Verification** | Writes executable `check_command` harnesses before feature code, orchestrates clean child agents via Python DAGs (`run_workflow`), and mandates an independent fresh-context **Blind Judge** passing `pass^k` runs with 4-tier evidence reporting (`Implemented / Tested / Visually Verified / Unverified`). |

---

## Quick Install

```bash
git clone https://github.com/Yoangloo/prd-bench-skills.git
cd prd-bench-skills
./install.sh
```

Pass `./install.sh --symlink` if you prefer live symlinks instead of standalone copies.

## License

[MIT](./LICENSE) © Yoangloo
