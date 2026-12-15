#!/usr/bin/env python3
"""
Minimalist Content & Codex Manager for Zixuan Liang's Academic Website.

Edit Markdown notes in `content/treatises/*.md`, metadata in `content/site.json`,
lexicon entries in `content/lexicon.json`, and publications in `content/archive.json`,
then run:

    python manage.py            # Interactive Chinese menu
    python manage.py new        # Create a new REF / EPI / ACU / TECH entry
    python manage.py archive    # Add a manuscript/publication to Archive
    python manage.py list       # List all codex entries, treatises, and archive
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
LEXICON_FILE = CONTENT_DIR / "lexicon.json"
SITE_FILE = CONTENT_DIR / "site.json"
OUTPUT_DATA_FILE = ROOT / "data.js"

SERIES_META = {
    "REF": "思想录 (Reflections & Axioms)",
    "EPI": "读书录 (Epistemology & Reading)",
    "ACU": "音乐录 (Acoustics & Listening)",
    "TECH": "科研随笔 (Treatises & Working Notes)",
}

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


def extract_footnotes(md_text: str) -> tuple[str, dict[str, str]]:
    """Extract [^id]: footnote definitions from Markdown body."""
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
    """Convert inline Markdown while preserving $...$ and $$...$$ KaTeX verbatim."""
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

    # Stash footnote markers [^id] before HTML escaping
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
    """Convert structured academic Markdown + LaTeX + sidenotes into clean HTML."""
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
            out.append(
                f"<h3>{render_inline_markdown(stripped[4:].strip(), footnotes, sidenote_state)}</h3>"
            )
            i += 1
            continue
        if stripped.startswith("## "):
            out.append(
                f"<h2>{render_inline_markdown(stripped[3:].strip(), footnotes, sidenote_state)}</h2>"
            )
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
                items.append(
                    f"  <li>{render_inline_markdown(item_text, footnotes, sidenote_state)}</li>"
                )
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
                items.append(
                    f"  <li>{render_inline_markdown(item_text, footnotes, sidenote_state)}</li>"
                )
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

        # Tractatus-style decimal proposition numbering: e.g. "1.0 ", "1.12 "
        axiom_m = re.match(r"^(\d+(?:\.\d+)+)\s+(.+)$", para_raw)
        if axiom_m:
            ax_num, ax_body = axiom_m.group(1), axiom_m.group(2)
            rendered_body = render_inline_markdown(ax_body, footnotes, sidenote_state)
            out.append(
                f'<p class="axiom-para"><span class="axiom-num">{ax_num}</span>{rendered_body}</p>'
            )
        else:
            out.append(
                f"<p>{render_inline_markdown(para_raw, footnotes, sidenote_state)}</p>"
            )

    return "\n\n".join(out)


def load_treatises() -> list[dict[str, Any]]:
    if not TREATISES_DIR.exists():
        return []
    records = []
    for md_path in sorted(TREATISES_DIR.glob("*.md")):
        meta, body_md = parse_frontmatter(md_path.read_text(encoding="utf-8"), md_path)
        slug = meta.get("slug") or md_path.stem
        series = str(meta.get("series", "TECH")).upper()
        code = str(meta.get("code", "")).strip()
        records.append(
            {
                "slug": slug,
                "series": series,
                "code": code,
                "number": meta.get("number", f"Codex {series}"),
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
    archive = json.loads(ARCHIVE_FILE.read_text(encoding="utf-8"))
    lexicon = (
        json.loads(LEXICON_FILE.read_text(encoding="utf-8"))
        if LEXICON_FILE.exists()
        else []
    )
    treatises = load_treatises()

    payload = {
        "site": site,
        "treatises": treatises,
        "lexicon": lexicon,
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
        f"[build] Generated data.js ({len(treatises)} entries, {len(lexicon)} lexicon terms, {len(archive)} archive)."
    )
    return payload


def next_code_for_series(series: str, existing: list[dict[str, Any]]) -> tuple[str, int]:
    max_num = -1 if series == "REF" else 0
    for item in existing:
        if item.get("series") == series:
            m = re.search(r"-(\d+)$", item.get("code", ""))
            if m:
                max_num = max(max_num, int(m.group(1)))
    next_num = max_num + 1
    return f"{series}-{next_num:03d}", next_num


def cmd_list() -> None:
    treatises = load_treatises()
    archive = json.loads(ARCHIVE_FILE.read_text(encoding="utf-8"))
    lexicon = (
        json.loads(LEXICON_FILE.read_text(encoding="utf-8"))
        if LEXICON_FILE.exists()
        else []
    )

    print("\n=== Treatises & Codex Entries ===")
    for idx, t in enumerate(treatises, 1):
        code_tag = t.get("code") or t.get("series")
        print(f"  {idx}. [{code_tag} | {t['date']}] {t['title']}")
        print(f"     slug: {t['slug']}  |  file: content/treatises/{t['slug']}.md")

    print(f"\n=== Shibboleth Lexicon ({len(lexicon)} terms) ===")
    for item in lexicon:
        print(f"  - [{item.get('code', '')}] {item['term']} ({item.get('alias', '')})")

    print("\n=== Formal Archive ===")
    for idx, a in enumerate(archive, 1):
        print(f"  {idx}. [{a['year']}] {a['title']}")
        print(f"     {a['venue']}")
    print()


def cmd_new_treatise() -> None:
    print("\n--- 新建档案条目 (Codex / Treatise) ---")
    print("  1. REF  — 思想录 (Reflections & Axioms)")
    print("  2. EPI  — 读书录 (Epistemology & Reading)")
    print("  3. ACU  — 音乐录 (Acoustics & Listening)")
    print("  4. TECH — 科研随笔 (Treatises & Working Notes)")
    s_pick = input("选择所属序列 [1-4, 默认 1]: ").strip() or "1"
    series_map = {"1": "REF", "2": "EPI", "3": "ACU", "4": "TECH"}
    series = series_map.get(s_pick, "REF")

    existing = load_treatises()
    default_code, _ = next_code_for_series(series, existing)
    code = input(f"典籍编号 [默认: {default_code}]: ").strip().upper() or default_code

    title = input("标题 (可加编号前缀，如 REF-001：...): ").strip()
    if not title:
        print("已取消：标题不能为空。")
        return

    default_date = (
        datetime.date.today().strftime("%b %Y")
        if series == "TECH"
        else f"Index {code.split('-')[-1]}"
    )
    date_str = input(f"索引标记/日期 [默认: {default_date}]: ").strip() or default_date
    subtitle = input("副标题 / 一句话命题 (可选): ").strip()
    summary = input("列表简介 (1-2句, 可选): ").strip() or subtitle
    listening = input("推荐声学环境 Recommended Listening (曲目名，可选回车跳过): ").strip()

    slug_base = slugify(f"{code}-{title}")
    if slug_base == slugify(code):
        slug_base = f"{code.lower()}-note"
    slug = input(f"URL 路径 slug [默认: {slug_base}]: ").strip() or slug_base
    slug = slugify(slug)

    target = TREATISES_DIR / f"{slug}.md"
    if target.exists():
        print(f"错误：文件已存在 -> {target}")
        return

    number_label = (
        f"Treatise {to_roman(len([t for t in existing if t['series'] == 'TECH']) + 1)} · {code}"
        if series == "TECH"
        else f"Codex {series} · {code}"
    )

    listening_line = (
        f'listening: "{listening.replace(chr(34), chr(92) + chr(34))}"\n'
        if listening
        else ""
    )

    content = f"""---
slug: {slug}
series: {series}
code: {code}
number: {number_label}
date: {date_str}
order: {len(existing) + 20}
title: "{title.replace('"', '\\"')}"
subtitle: "{subtitle.replace('"', '\\"')}"
summary: "{summary.replace('"', '\\"')}"
{listening_line}---

开篇直接提出反直觉论断，不写客套寒暄。可用 `[^1]` 插入右侧边栏脚注。[^1]

## 1.0 第一性推导

1.0 以 `1.0`、`1.1`、`1.12` 开头即可自动渲染为公理式编号段落。

1.1 支持行内公式 $x \\in \\mathbb{{R}}^d$ 与行间公式：

$$\\mathcal{{L}}(\\theta) = \\mathbb{{E}}[\\ell(f_\\theta(x), y)].$$

> 核心警句或方法论断言。

## 2.0 终局推论

2.0 克制收束，给出边界条件下的冷峻分岔。

[^1]: 这是侧边栏脚注示例（在宽屏自动浮现于右侧留白处，在窄屏点击编号展开）。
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
    default_msg = f"Update codex & site ({datetime.date.today().isoformat()})"
    msg = input(f"Commit 说明 [默认: {default_msg}]: ").strip() or default_msg

    subprocess.run(["git", "-C", str(ROOT), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(ROOT), "commit", "-m", msg], check=True)
    subprocess.run(["git", "-C", str(ROOT), "push", "origin", "main"], check=True)
    print("\n已推送到 GitHub main 分支，约 15~30 秒后 https://zixuanliang.com 自动更新。")


def interactive_menu() -> None:
    while True:
        print(
            "\n========================================\n"
            " Zixuan Liang 典籍与网站管理工具\n"
            "========================================\n"
            "  1. 新建档案条目 (REF思想录 / EPI读书录 / ACU音乐录 / TECH随笔)\n"
            "  2. 添加论文 / 手稿到 Formal Archive\n"
            "  3. 查看当前所有条目与词典列表\n"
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
