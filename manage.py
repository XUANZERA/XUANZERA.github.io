#!/usr/bin/env python3
"""
Minimalist Content Manager for Zixuan Liang's Academic Website.

Edit Markdown notes in `content/treatises/*.md`, metadata in `content/site.json`,
and formal publications in `content/archive.json`, then build or publish with:

    python manage.py            # Interactive Chinese menu
    python manage.py new        # Create a new treatise Markdown file
    python manage.py archive    # Add a manuscript/publication to Archive
    python manage.py list       # List all treatises and archive entries
    python manage.py build      # Compile content/ into data.js
    python manage.py preview    # Build and open local preview server
    python manage.py publish    # Build, git commit, and push to origin/main
"""

from __future__ import annotations

import datetime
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
TREATISES_DIR = CONTENT_DIR / "treatises"
ARCHIVE_FILE = CONTENT_DIR / "archive.json"
SITE_FILE = CONTENT_DIR / "site.json"
OUTPUT_DATA_FILE = ROOT / "data.js"

ROMAN_NUMERALS = [
    (1000, "M"), (900, "CM"), (500, "D"), (400, "CD"),
    (100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
    (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"),
]


def to_roman(n: int) -> str:
    if n <= 0:
        return str(n)
    out = []
    for val, sym in ROMAN_NUMERALS:
        while n >= val:
            out.append(sym)
            n -= val
    return "".join(out)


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
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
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


def render_inline_markdown(text: str) -> str:
    """Convert inline Markdown while preserving $...$ and $$...$$ KaTeX verbatim."""
    placeholders: list[str] = []

    def stash(m: re.Match[str]) -> str:
        placeholders.append(m.group(0))
        return f"\x00MATH{len(placeholders) - 1}\x00"

    # Protect display math first, then inline math, then inline code
    text = re.sub(r"\$\$[\s\S]*?\$\$", stash, text)
    text = re.sub(r"(?<!\\)\$(?!\s)([^$\n]+?)(?<!\s)\$", stash, text)

    code_spans: list[str] = []

    def stash_code(m: re.Match[str]) -> str:
        code_spans.append(f"<code>{html.escape(m.group(1))}</code>")
        return f"\x00CODE{len(code_spans) - 1}\x00"

    text = re.sub(r"`([^`]+)`", stash_code, text)

    # Escape raw HTML characters in prose only
    text = html.escape(text, quote=False)

    # Links: [label](url)
    text = re.sub(
        r"\[([^\]]+)\]\((https?://[^)\s]+|mailto:[^)\s]+|#/[^)\s]*)\)",
        r'<a href="\2">\1</a>',
        text,
    )
    # Bold then italic
    text = re.sub(r"\*\*([^*]+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*]+?)\*(?!\*)", r"<em>\1</em>", text)

    for idx, code_html in enumerate(code_spans):
        text = text.replace(f"\x00CODE{idx}\x00", code_html)
    for idx, math_raw in enumerate(placeholders):
        text = text.replace(f"\x00MATH{idx}\x00", math_raw)
    return text


def markdown_to_html(md_text: str) -> str:
    """Convert structured academic Markdown + LaTeX into clean treatise HTML."""
    lines = md_text.replace("\r\n", "\n").split("\n")
    out: list[str] = []
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Standalone display math block $$...$$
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

        # Headings
        if stripped.startswith("### "):
            out.append(f"<h3>{render_inline_markdown(stripped[4:].strip())}</h3>")
            i += 1
            continue
        if stripped.startswith("## "):
            out.append(f"<h2>{render_inline_markdown(stripped[3:].strip())}</h2>")
            i += 1
            continue

        # Blockquote
        if stripped.startswith(">"):
            quote_lines = []
            while i < n and lines[i].strip().startswith(">"):
                q = lines[i].strip()[1:].lstrip()
                if q:
                    quote_lines.append(q)
                i += 1
            out.append(
                "<blockquote>\n  <p>"
                + render_inline_markdown(" ".join(quote_lines))
                + "</p>\n</blockquote>"
            )
            continue

        # Unordered list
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
                items.append(f"  <li>{render_inline_markdown(item_text)}</li>")
            out.append("<ul>\n" + "\n".join(items) + "\n</ul>")
            continue

        # Ordered list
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
                items.append(f"  <li>{render_inline_markdown(item_text)}</li>")
            out.append("<ol>\n" + "\n".join(items) + "\n</ol>")
            continue

        # Paragraph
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
        out.append(f"<p>{render_inline_markdown(' '.join(para_lines))}</p>")

    return "\n\n".join(out)


def load_treatises() -> list[dict[str, Any]]:
    if not TREATISES_DIR.exists():
        return []
    records = []
    for md_path in sorted(TREATISES_DIR.glob("*.md")):
        meta, body_md = parse_frontmatter(md_path.read_text(encoding="utf-8"), md_path)
        slug = meta.get("slug") or md_path.stem
        records.append(
            {
                "slug": slug,
                "number": meta.get("number", "Working Note"),
                "date": meta.get("date", ""),
                "order": meta.get("order", 999),
                "title": meta.get("title", slug),
                "subtitle": meta.get("subtitle", ""),
                "summary": meta.get("summary", ""),
                "body": markdown_to_html(body_md),
            }
        )
    records.sort(key=lambda r: (r["order"], r["slug"]))
    for r in records:
        r.pop("order", None)
    return records


def build_site() -> dict[str, Any]:
    site = json.loads(SITE_FILE.read_text(encoding="utf-8"))
    archive = json.loads(ARCHIVE_FILE.read_text(encoding="utf-8"))
    treatises = load_treatises()

    payload = {
        "site": site,
        "treatises": treatises,
        "archive": archive,
    }
    js_content = (
        "// Auto-generated by manage.py from content/ — do not edit manually.\n"
        "window.SITE_DATA = "
        + json.dumps(payload, ensure_ascii=False, indent=2)
        + ";\n"
    )
    OUTPUT_DATA_FILE.write_text(js_content, encoding="utf-8")
    print(
        f"[build] Generated data.js ({len(treatises)} treatises, {len(archive)} archive entries)."
    )
    return payload


def cmd_list() -> None:
    treatises = load_treatises()
    archive = json.loads(ARCHIVE_FILE.read_text(encoding="utf-8"))

    print("\n=== Section I — Treatises & Working Notes ===")
    for idx, t in enumerate(treatises, 1):
        print(f"  {idx}. [{t['date']}] {t['title']}")
        print(f"     slug: {t['slug']}  |  file: content/treatises/{t['slug']}.md")

    print("\n=== Section II — Formal Archive ===")
    for idx, a in enumerate(archive, 1):
        print(f"  {idx}. [{a['year']}] {a['title']}")
        print(f"     {a['venue']}")
    print()


def cmd_new_treatise() -> None:
    print("\n--- 新建随笔 / Working Note ---")
    title = input("标题 (英文或中文): ").strip()
    if not title:
        print("已取消：标题不能为空。")
        return

    default_date = datetime.date.today().strftime("%b %Y")
    date_str = input(f"日期 [默认: {default_date}]: ").strip() or default_date
    subtitle = input("副标题 / 一句话导语 (可选): ").strip()
    summary = input("首页列表简介 (1-2句, 可选): ").strip() or subtitle

    existing = load_treatises()
    next_idx = len(existing) + 1
    default_num = f"Treatise {to_roman(next_idx)}"
    number = input(f"编号标签 [默认: {default_num}]: ").strip() or default_num

    default_slug = slugify(title)
    slug = input(f"URL 路径 slug [默认: {default_slug}]: ").strip() or default_slug
    slug = slugify(slug)

    target = TREATISES_DIR / f"{slug}.md"
    if target.exists():
        print(f"错误：文件已存在 -> {target}")
        return

    # Put newest treatise at order 0 so it appears at top, or let user reorder via frontmatter
    content = f"""---
slug: {slug}
number: {number}
date: {date_str}
order: {next_idx}
title: "{title.replace('"', '\\"')}"
subtitle: "{subtitle.replace('"', '\\"')}"
summary: "{summary.replace('"', '\\"')}"
---

Write your opening paragraph here. Inline math like $x \\in \\mathbb{{R}}^d$ and display equations work out of the box:

$$\\mathcal{{L}}(\\theta) = \\mathbb{{E}}[\\ell(f_\\theta(x), y)]$$

## I. First Section

Continue writing in Markdown.

> Key thesis or methodological blockquote.
"""
    TREATISES_DIR.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    build_site()
    print(f"\n已创建: {target}")
    print(f"文章链接: #/treatise/{slug}")

    open_choice = input("是否在 VS Code 中打开编辑? [Y/n]: ").strip().lower()
    if open_choice in ("", "y", "yes"):
        try:
            subprocess.Popen(["code", str(target)], shell=(os.name == "nt"))
        except OSError:
            print(f"请手动打开文件编辑: {target}")


def cmd_add_archive() -> None:
    print("\n--- 添加论文 / 手稿到 Formal Archive ---")
    title = input("论文标题: ").strip()
    if not title:
        print("已取消：标题不能为空。")
        return
    default_year = str(datetime.date.today().year)
    year = input(f"年份 [默认: {default_year}]: ").strip() or default_year
    venue = input("会议/期刊/状态 (例如 Manuscript, 2026 或 IEEE BIBM, 2024): ").strip()
    authors = input("作者 [默认: Zixuan Liang et al.]: ").strip() or "Zixuan Liang et al."
    note = input("简短摘要说明 (在 Archive 页面展示, 可选): ").strip()
    url = input("论文链接 URL (arXiv/DOI, 可选，直接回车留空): ").strip()

    archive = json.loads(ARCHIVE_FILE.read_text(encoding="utf-8"))
    archive.insert(
        0,
        {
            "year": year,
            "title": title,
            "venue": venue or f"Manuscript, {year}",
            "authors": authors,
            "note": note,
            "url": url,
        },
    )
    archive.sort(key=lambda x: str(x.get("year", "")), reverse=True)
    ARCHIVE_FILE.write_text(
        json.dumps(archive, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    build_site()
    print("\n已添加到 Formal Archive 并重新生成 data.js。")


def cmd_preview() -> None:
    build_site()
    port = 8765

    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, directory=str(ROOT), **kwargs)

    url = f"http://127.0.0.1:{port}/"
    print(f"\n本地预览已启动: {url}")
    print("按 Ctrl+C 停止预览服务器。\n")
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
    default_msg = f"Update site content ({datetime.date.today().isoformat()})"
    msg = input(f"Commit 说明 [默认: {default_msg}]: ").strip() or default_msg

    subprocess.run(["git", "-C", str(ROOT), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(ROOT), "commit", "-m", msg], check=True)
    subprocess.run(["git", "-C", str(ROOT), "push", "origin", "main"], check=True)
    print("\n已推送到 GitHub main 分支，约 15~30 秒后线上自动更新。")


def interactive_menu() -> None:
    while True:
        print(
            "\n========================================\n"
            " Zixuan Liang 网站内容管理工具\n"
            "========================================\n"
            "  1. 新建随笔 / Treatise (.md)\n"
            "  2. 添加论文 / 手稿到 Formal Archive\n"
            "  3. 查看当前所有文章与论文列表\n"
            "  4. 仅构建 (根据 content/ 重新生成 data.js)\n"
            "  5. 本地浏览器预览 (build + 启动本地服务)\n"
            "  6. 一键发布到线上 (build + git commit + push)\n"
            "  0. 退出\n"
        )
        choice = input("请选择操作 [0-6]: ").strip()
        if choice == "1":
            cmd_new_treatise()
        elif choice == "2":
            cmd_add_archive()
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
        cmd_new_treatise()
    elif cmd == "archive":
        cmd_add_archive()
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
