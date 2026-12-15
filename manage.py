#!/usr/bin/env python3
"""
Content manager for zixuanliang.com.

Write Markdown notes in `content/notes/*.md`, lexicon terms in
`content/lexicon.json`, and home intro in `content/site.json`, then run:

    python manage.py            # Interactive menu
    python manage.py new        # Create a new REF / EPI / ACU note
    python manage.py lexicon    # Add a term to Lexicon
    python manage.py list       # List all notes & lexicon terms
    python manage.py build      # Compile content/ into data.js
    python manage.py preview    # Build and open local preview server
    python manage.py publish    # Build, git commit, and push to origin/main
"""

from __future__ import annotations

import datetime
import hashlib
import html
import http.server
import json
import os
import re
import socketserver
import subprocess
import sys
import webbrowser
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
CONTENT_DIR = ROOT / "content"
NOTES_DIR = CONTENT_DIR / "notes"
LEXICON_FILE = CONTENT_DIR / "lexicon.json"
SITE_FILE = CONTENT_DIR / "site.json"
INDEX_FILE = ROOT / "index.html"
OUTPUT_DATA_FILE = ROOT / "data.js"


def slugify(text: str) -> str:
    s = text.lower().strip()
    s = re.sub(r"[^a-z0-9\s-]", "", s)
    s = re.sub(r"[\s_-]+", "-", s).strip("-")
    return s or f"note-{datetime.date.today().strftime('%Y%m%d')}"


def parse_frontmatter(raw: str, path: Path) -> tuple[dict[str, Any], str]:
    raw = raw.replace("\r\n", "\n")
    if not raw.startswith("---\n"):
        raise ValueError(f"{path.name}: missing YAML frontmatter starting with '---'")
    end_idx = raw.find("\n---\n", 4)
    if end_idx == -1:
        raise ValueError(f"{path.name}: missing closing '---' for frontmatter")

    fm_text = raw[4:end_idx]
    body_text = raw[end_idx + 5 :].strip()

    meta: dict[str, Any] = {}
    for line in fm_text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, val = line.split(":", 1)
        key = key.strip()
        val = val.strip()
        if (val.startswith('"') and val.endswith('"')) or (
            val.startswith("'") and val.endswith("'")
        ):
            val = val[1:-1]
        if key == "order":
            try:
                meta[key] = int(val)
            except ValueError:
                meta[key] = 9999
        else:
            meta[key] = val
    return meta, body_text


def extract_footnotes(md_text: str) -> tuple[str, dict[str, str]]:
    lines = md_text.replace("\r\n", "\n").split("\n")
    kept: list[str] = []
    footnotes: dict[str, str] = {}
    i = 0
    n = len(lines)

    while i < n:
        m = re.match(r"^\[\^([^\]]+)\]:\s*(.*)$", lines[i])
        if m:
            fid = m.group(1).strip()
            parts = [m.group(2).strip()]
            i += 1
            while i < n and (lines[i].startswith("  ") or lines[i].startswith("\t")):
                parts.append(lines[i].strip())
                i += 1
            footnotes[fid] = " ".join(p for p in parts if p)
            continue
        kept.append(lines[i])
        i += 1

    return "\n".join(kept), footnotes


def render_inline_markdown(
    text: str,
    footnotes: dict[str, str] | None = None,
    sidenote_state: dict[str, Any] | None = None,
) -> str:
    placeholders: list[str] = []

    def stash(m: re.Match[str]) -> str:
        placeholders.append(m.group(0))
        return f"\x00MATH{len(placeholders) - 1}\x00"

    text = re.sub(r"\$\$[\s\S]*?\$\$", stash, text)
    text = re.sub(r"(?<!\\)\$(?!\s)([^$\n]+?)(?<!\s)\$", stash, text)

    code_spans: list[str] = []

    def stash_code(m: re.Match[str]) -> str:
        code_spans.append(f"<code>{html.escape(m.group(1))}</code>")
        return f"\x00CODE{len(code_spans) - 1}\x00"

    text = re.sub(r"`([^`]+)`", stash_code, text)

    sn_spans: list[str] = []
    if footnotes is not None and sidenote_state is not None:

        def stash_fn(m: re.Match[str]) -> str:
            fid = m.group(1).strip()
            if fid not in footnotes:
                return m.group(0)
            sidenote_state["count"] += 1
            num = sidenote_state["count"]
            uid = f"sn-{sidenote_state['prefix']}-{num}"
            note_html = render_inline_markdown(footnotes[fid], None, None)
            rendered = (
                f'<label for="{uid}" class="sidenote-ref" title="Toggle margin note">[{num}]</label>'
                f'<input type="checkbox" id="{uid}" class="sidenote-toggle">'
                f'<span class="sidenote"><span class="sidenote-num">[{num}]</span>{note_html}</span>'
            )
            sn_spans.append(rendered)
            return f"\x00SN{len(sn_spans) - 1}\x00"

        text = re.sub(r"\[\^([^\]]+)\]", stash_fn, text)

    text = html.escape(text, quote=False)
    text = re.sub(
        r"\[([^\]]+)\]\((https?://[^)\s]+|mailto:[^)\s]+|#/[^)\s]*)\)",
        r'<a href="\2">\1</a>',
        text,
    )
    text = re.sub(r"\*\*([^*]+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*]+?)\*(?!\*)", r"<em>\1</em>", text)

    for idx, sn_html in enumerate(sn_spans):
        text = text.replace(f"\x00SN{idx}\x00", sn_html)
    for idx, code_html in enumerate(code_spans):
        text = text.replace(f"\x00CODE{idx}\x00", code_html)
    for idx, math_raw in enumerate(placeholders):
        text = text.replace(f"\x00MATH{idx}\x00", math_raw)
    return text


def markdown_to_html(md_text: str, slug_prefix: str = "doc") -> str:
    body_clean, footnotes = extract_footnotes(md_text)
    sidenote_state = {"count": 0, "prefix": re.sub(r"[^a-z0-9]", "", slug_prefix.lower()) or "doc"}

    lines = body_clean.split("\n")
    out: list[str] = []
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        if stripped.startswith("$$"):
            if stripped.endswith("$$") and len(stripped) > 4:
                out.append(stripped)
                i += 1
                continue
            math_lines = [line]
            i += 1
            while i < n:
                math_lines.append(lines[i])
                if lines[i].strip().endswith("$$"):
                    i += 1
                    break
                i += 1
            out.append("\n".join(math_lines))
            continue

        if stripped.startswith("### "):
            out.append(f"<h3>{render_inline_markdown(stripped[4:].strip(), footnotes, sidenote_state)}</h3>")
            i += 1
            continue
        if stripped.startswith("## "):
            out.append(f"<h2>{render_inline_markdown(stripped[3:].strip(), footnotes, sidenote_state)}</h2>")
            i += 1
            continue

        if stripped.startswith(">"):
            quote_lines = []
            while i < n and lines[i].strip().startswith(">"):
                q = lines[i].strip()[1:].lstrip()
                if q:
                    quote_lines.append(q)
                i += 1
            out.append(
                "<blockquote>\n  <p>"
                + render_inline_markdown(" ".join(quote_lines), footnotes, sidenote_state)
                + "</p>\n</blockquote>"
            )
            continue

        if re.match(r"^[-*]\s+", stripped):
            items = []
            while i < n and re.match(r"^[-*]\s+", lines[i].strip()):
                item_text = re.sub(r"^[-*]\s+", "", lines[i].strip())
                i += 1
                while (
                    i < n
                    and lines[i].strip()
                    and not re.match(r"^[-*]\s+", lines[i].strip())
                    and not re.match(r"^\d+\.\s+", lines[i].strip())
                    and not lines[i].strip().startswith(("#", ">", "$$"))
                ):
                    item_text += " " + lines[i].strip()
                    i += 1
                items.append(f"  <li>{render_inline_markdown(item_text, footnotes, sidenote_state)}</li>")
            out.append("<ul>\n" + "\n".join(items) + "\n</ul>")
            continue

        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while i < n and re.match(r"^\d+\.\s+", lines[i].strip()):
                item_text = re.sub(r"^\d+\.\s+", "", lines[i].strip())
                i += 1
                while (
                    i < n
                    and lines[i].strip()
                    and not re.match(r"^\d+\.\s+", lines[i].strip())
                    and not re.match(r"^[-*]\s+", lines[i].strip())
                    and not lines[i].strip().startswith(("#", ">", "$$"))
                ):
                    item_text += " " + lines[i].strip()
                    i += 1
                items.append(f"  <li>{render_inline_markdown(item_text, footnotes, sidenote_state)}</li>")
            out.append("<ol>\n" + "\n".join(items) + "\n</ol>")
            continue

        para_lines = [stripped]
        i += 1
        while (
            i < n
            and lines[i].strip()
            and not lines[i].strip().startswith(("## ", "### ", ">", "$$"))
            and not re.match(r"^[-*]\s+", lines[i].strip())
            and not re.match(r"^\d+\.\s+", lines[i].strip())
        ):
            para_lines.append(lines[i].strip())
            i += 1
        para_raw = " ".join(para_lines)

        axiom_m = re.match(r"^(\d+(?:\.\d+)+)\s+(.+)$", para_raw)
        if axiom_m:
            ax_num, ax_body = axiom_m.group(1), axiom_m.group(2)
            rendered_body = render_inline_markdown(ax_body, footnotes, sidenote_state)
            out.append(f'<p class="axiom-para"><span class="axiom-num">{ax_num}</span>{rendered_body}</p>')
        else:
            out.append(f"<p>{render_inline_markdown(para_raw, footnotes, sidenote_state)}</p>")

    return "\n\n".join(out)


def load_entries() -> list[dict[str, Any]]:
    if not NOTES_DIR.exists():
        return []
    records = []
    for md_path in sorted(NOTES_DIR.glob("*.md")):
        meta, body_md = parse_frontmatter(md_path.read_text(encoding="utf-8"), md_path)
        slug = meta.get("slug") or md_path.stem
        series = str(meta.get("series", "REF")).upper()
        code = str(meta.get("code", "")).strip()
        records.append(
            {
                "slug": slug,
                "series": series,
                "code": code,
                "date": meta.get("date", ""),
                "order": meta.get("order", 999),
                "title": meta.get("title", slug),
                "subtitle": meta.get("subtitle", ""),
                "summary": meta.get("summary", ""),
                "listening": meta.get("listening", ""),
                "body": markdown_to_html(body_md, slug_prefix=slug),
            }
        )
    records.sort(key=lambda r: (r["order"], r["slug"]))
    for r in records:
        r.pop("order", None)
    return records


def build_site() -> dict[str, Any]:
    site = json.loads(SITE_FILE.read_text(encoding="utf-8"))
    lexicon = json.loads(LEXICON_FILE.read_text(encoding="utf-8")) if LEXICON_FILE.exists() else []
    entries = load_entries()

    payload = {
        "site": site,
        "entries": entries,
        "lexicon": lexicon,
    }
    js_content = (
        "// Auto-generated by manage.py from content/ — do not edit manually.\n"
        "window.SITE_DATA = "
        + json.dumps(payload, ensure_ascii=False, indent=2)
        + ";\n"
    )
    OUTPUT_DATA_FILE.write_text(js_content, encoding="utf-8")

    # Bust GitHub Pages 10-minute browser cache for static assets on every build
    if INDEX_FILE.exists():
        data_ver = hashlib.sha1(js_content.encode("utf-8")).hexdigest()[:8]
        styles_ver = hashlib.sha1((ROOT / "styles.css").read_bytes()).hexdigest()[:8]
        app_ver = hashlib.sha1((ROOT / "app.js").read_bytes()).hexdigest()[:8]
        idx_html = INDEX_FILE.read_text(encoding="utf-8")
        idx_html = re.sub(r'href="styles\.css(?:\?v=[a-f0-9]+)?"', f'href="styles.css?v={styles_ver}"', idx_html)
        idx_html = re.sub(r'src="data\.js(?:\?v=[a-f0-9]+)?"', f'src="data.js?v={data_ver}"', idx_html)
        idx_html = re.sub(r'src="app\.js(?:\?v=[a-f0-9]+)?"', f'src="app.js?v={app_ver}"', idx_html)
        INDEX_FILE.write_text(idx_html, encoding="utf-8")

    print(f"[build] Generated data.js ({len(entries)} entries, {len(lexicon)} lexicon terms).")
    return payload


def next_code_for_series(series: str, existing: list[dict[str, Any]]) -> str:
    max_num = -1 if series == "REF" else 0
    for item in existing:
        if item.get("series") == series:
            m = re.search(r"-(\d+)$", item.get("code", ""))
            if m:
                max_num = max(max_num, int(m.group(1)))
    return f"{series}-{max_num + 1:03d}"


def cmd_list() -> None:
    entries = load_entries()
    lexicon = json.loads(LEXICON_FILE.read_text(encoding="utf-8")) if LEXICON_FILE.exists() else []

    print(f"\n=== Notes ({len(entries)}) ===")
    for idx, t in enumerate(entries, 1):
        tag = t.get("code") or t.get("series")
        print(f"  {idx}. [{tag}] {t['title']}  ->  content/notes/{t['slug']}.md")

    print(f"\n=== Lexicon ({len(lexicon)}) ===")
    for item in lexicon:
        print(f"  - [{item.get('code', '')}] {item['term']} ({item.get('alias', '')})")
    print()


def cmd_new_note() -> None:
    print("\n--- 新建随笔 ---")
    print("  1. REF — 思想录")
    print("  2. EPI — 读书录")
    print("  3. ACU — 音乐录")
    pick = input("选择栏目 [1-3, 默认 1]: ").strip() or "1"
    series = {"1": "REF", "2": "EPI", "3": "ACU"}.get(pick, "REF")

    existing = load_entries()
    default_code = next_code_for_series(series, existing)
    code = input(f"编号 [默认: {default_code}]: ").strip().upper() or default_code

    title = input("标题: ").strip()
    if not title:
        print("已取消：标题不能为空。")
        return

    date_str = input("日期或索引标记 (可选，回车跳过): ").strip()
    subtitle = input("副标题 (可选，回车跳过): ").strip()
    summary = input("列表摘要 (可选，回车跳过): ").strip()
    listening = input("Recommended Listening 曲目 (可选，回车跳过): ").strip()

    slug_base = slugify(f"{code}-{title}")
    if slug_base == slugify(code):
        slug_base = f"{code.lower()}-note"
    slug = input(f"URL slug [默认: {slug_base}]: ").strip() or slug_base
    slug = slugify(slug)

    target = NOTES_DIR / f"{slug}.md"
    if target.exists():
        print(f"错误：文件已存在 -> {target}")
        return

    listening_line = (
        f'listening: "{listening.replace(chr(34), chr(92) + chr(34))}"\n' if listening else ""
    )

    content = f"""---
slug: {slug}
series: {series}
code: {code}
date: "{date_str.replace('"', '\\"')}"
order: {len(existing) + 1}
title: "{title.replace('"', '\\"')}"
subtitle: "{subtitle.replace('"', '\\"')}"
summary: "{summary.replace('"', '\\"')}"
{listening_line}---

正文从这里开始。可用 `[^1]` 添加右侧边栏脚注。

## 1.0 第一节

1.0 以 `1.0`、`1.1` 开头可自动排版为编号段落。

[^1]: 边栏脚注内容。
"""
    NOTES_DIR.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    build_site()
    print(f"\n已创建: {target}")
    print(f"访问链接: #/note/{slug}")

    open_choice = input("是否在 VS Code 中打开编辑? [Y/n]: ").strip().lower()
    if open_choice in ("", "y", "yes"):
        try:
            subprocess.Popen(["code", str(target)], shell=(os.name == "nt"))
        except OSError:
            print(f"请手动打开文件编辑: {target}")


def cmd_add_lexicon() -> None:
    print("\n--- 添加 Lexicon 词条 ---")
    term = input("词条名称: ").strip()
    if not term:
        print("已取消：名称不能为空。")
        return
    alias = input("英文对应词 / 别名 (可选): ").strip()
    lexicon = json.loads(LEXICON_FILE.read_text(encoding="utf-8")) if LEXICON_FILE.exists() else []
    default_code = f"LEX-{len(lexicon) + 1:02d}"
    code = input(f"编号 [默认: {default_code}]: ").strip().upper() or default_code
    definition = input("释义: ").strip()

    lexicon.append({"code": code, "term": term, "alias": alias, "definition": definition})
    LEXICON_FILE.write_text(json.dumps(lexicon, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    build_site()
    print("\n已添加到 Lexicon 并重新生成 data.js。")


def cmd_preview() -> None:
    build_site()
    port = 8765

    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, directory=str(ROOT), **kwargs)

    url = f"http://127.0.0.1:{port}/"
    print(f"\n本地预览已启动: {url}\n按 Ctrl+C 停止。\n")
    webbrowser.open(url)
    with socketserver.TCPServer(("127.0.0.1", port), QuietHandler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n预览服务器已关闭。")


def cmd_publish() -> None:
    build_site()
    status = subprocess.run(
        ["git", "-C", str(ROOT), "status", "--short"],
        capture_output=True,
        text=True,
        check=True,
    )
    if not status.stdout.strip():
        print("没有检测到未提交的改动，无需发布。")
        return

    print("\n待提交改动:")
    print(status.stdout)
    default_msg = f"Update site ({datetime.date.today().isoformat()})"
    msg = input(f"Commit 说明 [默认: {default_msg}]: ").strip() or default_msg

    subprocess.run(["git", "-C", str(ROOT), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(ROOT), "commit", "-m", msg], check=True)
    subprocess.run(["git", "-C", str(ROOT), "push", "origin", "main"], check=True)
    print("\n已推送到 GitHub main，约 15 秒后 https://zixuanliang.com 自动更新。")


def interactive_menu() -> None:
    while True:
        print(
            "\n========================================\n"
            " zixuanliang.com 内容管理\n"
            "========================================\n"
            "  1. 新建文章 (REF 思想录 / EPI 读书录 / ACU 音乐录)\n"
            "  2. 添加 Lexicon 词条\n"
            "  3. 查看当前文章与词条列表\n"
            "  4. 仅构建 data.js\n"
            "  5. 本地浏览器预览\n"
            "  6. 一键发布到线上 (build + commit + push)\n"
            "  0. 退出\n"
        )
        choice = input("请选择操作 [0-6]: ").strip()
        if choice == "1":
            cmd_new_note()
        elif choice == "2":
            cmd_add_lexicon()
        elif choice == "3":
            cmd_list()
        elif choice == "4":
            build_site()
        elif choice == "5":
            cmd_preview()
        elif choice == "6":
            cmd_publish()
        elif choice in ("0", "q", "exit"):
            break
        else:
            print("无效选项，请输入 0-6。")


def main() -> None:
    if len(sys.argv) <= 1:
        interactive_menu()
        return

    cmd = sys.argv[1].lower()
    if cmd == "new":
        cmd_new_note()
    elif cmd == "lexicon":
        cmd_add_lexicon()
    elif cmd == "list":
        cmd_list()
    elif cmd == "build":
        build_site()
    elif cmd == "preview":
        cmd_preview()
    elif cmd == "publish":
        cmd_publish()
    else:
        print(__doc__)
        sys.exit(1)


if __name__ == "__main__":
    main()
