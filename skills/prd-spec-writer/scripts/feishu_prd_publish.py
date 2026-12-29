#!/usr/bin/env python3
"""
feishu_prd_publish.py — Publish or overwrite an Ultra-Clean Feishu XML PRD via lark-cli,
automatically fold the final `技术实现方案` H1 block (`style.folded = true`), and verify readback.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import List, Tuple


def find_lark_cli() -> str:
    local_bin = Path.home() / ".local" / "bin" / "lark-cli"
    if local_bin.exists():
        return str(local_bin)
    found = shutil.which("lark-cli")
    if found:
        return found
    raise SystemExit("[ERROR] `lark-cli` not found in ~/.local/bin/lark-cli or PATH.")


def run_cli(cli: str, args: List[str], cwd: Path) -> Tuple[int, str, str]:
    proc = subprocess.run([cli] + args, cwd=str(cwd), capture_output=True, text=True)
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip()


def extract_title(xml_path: Path) -> str:
    raw = xml_path.read_text(encoding="utf-8")
    safe = re.sub(r"<(?![/a-zA-Z!?])", "&lt;", raw)
    safe = re.sub(r"&(?!(?:amp|lt|gt|quot|apos|#\d+|#x[0-9a-fA-F]+);)", "&amp;", safe)
    root = ET.fromstring(f"<root>{safe}</root>")
    t = root.find("title")
    return "".join(t.itertext()).strip() if t is not None else xml_path.stem


def main() -> int:
    ap = argparse.ArgumentParser(description="Publish/update Feishu XML PRD + auto-fold final Technical H1 + verify readback")
    ap.add_argument("--xml", required=True, help="Path to Feishu PRD .xml file")
    ap.add_argument("--doc-id", default="", help="Existing Feishu doc_id to overwrite in-place (omit to create new doc)")
    ap.add_argument("--title", default="", help="Override document title when creating a new doc")
    ap.add_argument("--identity", choices=("user", "bot"), default="user", help="lark-cli --as identity (default: user)")
    ap.add_argument("--banned-terms", default="", help="Optional comma-separated banned terms passed to prd_lint.py")
    ap.add_argument("--skip-lint", action="store_true", help="Skip prd_lint.py pre-check")
    args = ap.parse_args()

    xml_path = Path(args.xml).expanduser().resolve()
    if not xml_path.exists():
        print(f"[ERROR] XML file not found: {xml_path}", file=sys.stderr)
        return 1

    if not args.skip_lint:
        linter = Path(__file__).resolve().parent / "prd_lint.py"
        cmd = [sys.executable, str(linter), str(xml_path), "--strict"]
        if args.banned_terms:
            cmd.extend(["--banned-terms", args.banned_terms])
        rc = subprocess.call(cmd)
        if rc != 0:
            print("[ABORT] Fix prd_lint.py errors before publishing to Feishu.", file=sys.stderr)
            return rc

    cli = find_lark_cli()
    cwd = xml_path.parent
    rel_xml = f"@./{xml_path.name}"

    # Step 1: Parse validation
    rc, out, err = run_cli(cli, ["docs", "+script", "--command", "parse", "--content", rel_xml, "--format", "json"], cwd)
    if rc != 0:
        print(f"[ERROR] lark-cli XML parse failed:\n{out}\n{err}", file=sys.stderr)
        return 1
    parsed = json.loads(out)
    status = parsed.get("data", {}).get("assessment", {}).get("status")
    if status == "failed":
        print(f"[ERROR] XML assessment failed:\n{out}", file=sys.stderr)
        return 1
    print(f"[1/4] XML parse OK (status={status})")

    # Step 2: Create or overwrite
    doc_id = args.doc_id.strip()
    if doc_id:
        rc, out, err = run_cli(
            cli,
            ["docs", "+update", "--doc", doc_id, "--command", "overwrite", "--doc-format", "xml", "--content", rel_xml, "--as", args.identity],
            cwd,
        )
        if rc != 0:
            print(f"[ERROR] docs +update failed:\n{out}\n{err}", file=sys.stderr)
            return 1
        resp = json.loads(out)
        rev = resp.get("data", {}).get("revision_id") or resp.get("data", {}).get("document", {}).get("revision_id")
        print(f"[2/4] Overwrote Feishu doc {doc_id} (revision={rev})")
    else:
        title = args.title.strip() or extract_title(xml_path)
        rc, out, err = run_cli(
            cli,
            ["docs", "+create", "--title", title, "--doc-format", "xml", "--content", rel_xml, "--as", args.identity],
            cwd,
        )
        if rc != 0:
            print(f"[ERROR] docs +create failed:\n{out}\n{err}", file=sys.stderr)
            return 1
        resp = json.loads(out)
        doc_id = resp.get("data", {}).get("document_id") or resp.get("data", {}).get("document", {}).get("document_id")
        url = resp.get("data", {}).get("url") or f"https://feishu.cn/docx/{doc_id}"
        print(f"[2/4] Created Feishu doc {doc_id} ({url})")

    # Step 3: Locate final `技术实现方案` H1 and PATCH folded=true
    rc, out, err = run_cli(
        cli,
        ["api", "GET", f"/open-apis/docx/v1/documents/{doc_id}/blocks", "--params", '{"page_size":200}', "--as", args.identity],
        cwd,
    )
    if rc != 0:
        print(f"[ERROR] GET blocks failed:\n{out}\n{err}", file=sys.stderr)
        return 1
    blocks = json.loads(out).get("data", {}).get("items", [])
    tech_h1_id = None
    board_tokens = []
    for b in blocks:
        if b.get("block_type") == 3:
            txt = "".join(el.get("text_run", {}).get("content", "") for el in b.get("heading1", {}).get("elements", []))
            if "技术实现方案" in txt:
                tech_h1_id = b.get("block_id")
        elif b.get("block_type") == 43:
            tok = b.get("board", {}).get("token")
            if tok:
                board_tokens.append(tok)

    if not tech_h1_id:
        print("[ERROR] Could not find `技术实现方案` heading1 block to fold!", file=sys.stderr)
        return 1

    rc, out, err = run_cli(
        cli,
        [
            "api",
            "PATCH",
            f"/open-apis/docx/v1/documents/{doc_id}/blocks/{tech_h1_id}",
            "--data",
            '{"update_text_style":{"style":{"folded":true},"fields":[3]}}',
            "--as",
            args.identity,
        ],
        cwd,
    )
    if rc != 0:
        print(f"[ERROR] PATCH folded=true failed:\n{out}\n{err}", file=sys.stderr)
        return 1
    folded_ok = bool(json.loads(out).get("data", {}).get("block", {}).get("heading1", {}).get("style", {}).get("folded"))
    print(f"[3/4] Patched final H1 ({tech_h1_id}) folded={folded_ok}; whiteboards={board_tokens}")
    if not folded_ok:
        print("[ERROR] Readback showed folded != True!", file=sys.stderr)
        return 1

    # Step 4: Full content fetch readback
    rc, out, err = run_cli(cli, ["docs", "+fetch", "--doc", doc_id, "--format", "json", "--as", args.identity], cwd)
    if rc != 0:
        print(f"[ERROR] docs +fetch readback failed:\n{out}\n{err}", file=sys.stderr)
        return 1
    fetched = json.loads(out).get("data", {}).get("document", {})
    content = fetched.get("content", "")
    rev_final = fetched.get("revision_id")
    imgs_in_td = len(re.findall(r"<td[^>]*>.*?<img\b", content, flags=re.DOTALL))
    total_imgs = len(re.findall(r"<img\b", content))
    print(f"[4/4] Readback verified (doc_id={doc_id}, rev={rev_final}, total_imgs={total_imgs}, tds_with_img={imgs_in_td}, folded={folded_ok})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
