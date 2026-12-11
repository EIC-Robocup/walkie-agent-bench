#!/usr/bin/env python3
"""Build the guide: chapters/*.md -> one PDF.

    python build.py                 # the whole guide, to the `output` named in guide.toml
    python build.py --only 4        # one chapter, to _build/ch4.pdf, to proof it
    python build.py --figures       # redraw fig/ first (runs figures/ch*.py)
    python build.py --no-flow       # skip the page-flow passes: a fast draft

Chapters are Markdown, in file-name order (NN_name.md); the first `# ` heading
of each is its title. Formulas are written $...$ inline and $$...$$ on lines
of their own and typeset by KaTeX (`npm install` here, once). Figures are
files under fig/, drawn by figures/ch*.py, and referenced as ordinary images:

    ![The caption, which may be long.](fig/ch4_cog_window.svg)

An image alone in a paragraph becomes a numbered figure. A block quote whose
first words are bold becomes a box, and the bold words pick its kind (BOXES
below):

    > **สรุป** ...         the thing to remember
    > **ระวัง** ...        a trap
    > **ลองทำ** ...        a command to run or a thing to try
    > **คำศัพท์** ...      a term being defined
    > **ในโปรเจกต์นี้** ... where this lives in the project

Title, cover and running head come from guide.toml beside this file.

The page is laid out and printed by headless Chrome, which also breaks Thai
lines at word boundaries. Fonts, which must be installed on the machine: IBM
Plex Sans Thai and IBM Plex Sans for text, IBM Plex Mono for code.

Needs: Python 3.11+ with markdown-it-py, mdit-py-plugins and pypdf; Node.js
with KaTeX; Google Chrome or Chromium.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unicodedata
from pathlib import Path

from markdown_it import MarkdownIt
from mdit_py_plugins.anchors import anchors_plugin
from mdit_py_plugins.dollarmath import dollarmath_plugin

HERE = Path(__file__).resolve().parent
# --lang en builds the edition described by guide.en.toml; read here, before
# argparse, because the settings below depend on it
EDITION = next((b for a, b in zip(sys.argv, sys.argv[1:]) if a == "--lang"), "")
CONF_FILE = HERE / (f"guide.{EDITION}.toml" if EDITION else "guide.toml")
if EDITION and not CONF_FILE.is_file():
    sys.exit(f"no {CONF_FILE.name} for --lang {EDITION}")
CONF = tomllib.loads(CONF_FILE.read_text()) if CONF_FILE.is_file() else {}
WORK = HERE / "_build" / EDITION
CHAPTERS = HERE / CONF.get("chapters", "chapters")
FIGURES = CONF.get("figures", "fig")          # where the chapters' fig/... images are read from
KATEX = HERE / "node_modules" / "katex"
OUT = HERE / CONF.get("output", "guide.pdf")

TITLE = CONF.get("title", "Untitled guide")
SUBTITLE = CONF.get("subtitle", "")
# the few words the build writes itself; override them in guide.toml [words]
WORDS = {"chapter": "บทที่", "intro": "ก่อนเริ่ม", "contents": "สารบัญ", "figure": "รูปที่",
         "edition": "ฉบับ"} | CONF.get("words", {})
TEXT_WIDTH_PT = 170 / 25.4 * 72

BOXES = {"สรุป": "sum", "ระวัง": "warn", "ลองทำ": "try", "คำศัพท์": "term",
         "ในโปรเจกต์นี้": "repo", "หมายเหตุ": "note", "ที่มา": "src",
         "Summary": "sum", "Watch out": "warn", "Try it": "try", "Term": "term",
         "In this project": "repo", "Note": "note", "Source": "src"}

MATH: dict[str, tuple[str, bool]] = {}


def slug(text: str) -> str:
    out = []
    for ch in text.strip().lower():
        if ch in "-_" or unicodedata.category(ch)[0] in "LMN":
            out.append(ch)
        elif ch == " ":
            out.append("-")
    return "".join(out)


def math_placeholder(tex: str, opts: dict) -> str:
    display = bool(opts.get("display_mode"))
    key = hashlib.sha1(f"{display}:{tex}".encode()).hexdigest()[:16]
    MATH[key] = (tex.strip(), display)
    return f'<span data-math="{key}"></span>'


def typeset(body: str) -> str:
    keys = sorted(set(re.findall(r'<span data-math="([0-9a-f]+)"></span>', body)))
    if not keys:
        return body
    if not (KATEX / "dist" / "katex.min.css").is_file():
        sys.exit(f"the formulas need KaTeX: run `npm install` in {HERE}")
    items = [{"tex": MATH[k][0], "display": MATH[k][1]} for k in keys]
    r = subprocess.run(["node", str(HERE / "katex_render.js")], input=json.dumps(items),
                       capture_output=True, text=True, cwd=HERE)
    if r.returncode:
        sys.exit("KaTeX could not typeset:\n" + r.stderr)
    done = dict(zip(keys, json.loads(r.stdout)))

    def one(m):
        k = m.group(1)
        h = done[k]
        return f'<div class="math block">{h}</div>' if MARK_DISPLAY and MATH[k][1] else h
    return re.sub(r'<span data-math="([0-9a-f]+)"></span>', one, body)


MARK_DISPLAY = False     # KaTeX's own .katex-display block is styled directly


def make_md() -> MarkdownIt:
    md = MarkdownIt("commonmark", {"html": True, "typographer": False})
    md.enable(["table", "strikethrough"])
    md.use(anchors_plugin, min_level=1, max_level=4, slug_func=slug)
    md.use(dollarmath_plugin, allow_labels=False, allow_space=False, allow_digits=False,
           allow_blank_lines=False, renderer=math_placeholder)
    return md


# ---- per-chapter HTML passes ------------------------------------------------

def image_size(f: Path) -> str:
    """width and height of an SVG as attributes. flow.js measures the page before
    the images have loaded; without these every figure counts as 0 px high."""
    m = re.search(r'<svg[^>]*?width="([\d.]+)pt" height="([\d.]+)pt"', f.read_text()) if f.suffix == ".svg" and f.exists() else None
    return f' width="{float(m[1]) / 0.75:.0f}" height="{float(m[2]) / 0.75:.0f}"' if m else ""


def figures(body: str, ch: int, src: Path) -> str:
    n = 0

    def one(m):
        nonlocal n
        n += 1
        alt, path = html.unescape(m.group(2)), m.group(1)
        f = (HERE / re.sub(r"^fig/", f"{FIGURES}/", path)).resolve()
        if not f.exists():
            print(f"  MISSING FIGURE in {src.name}: {path}")
        cls = "fig wide" if "#wide" in path else "fig"
        return (f'<figure class="{cls}"><img src="{f.as_uri()}"{image_size(f)} alt="">'
                f'<figcaption><b>{WORDS["figure"]} {ch}.{n}</b> {alt}</figcaption></figure>')
    return re.sub(r'<p><img src="([^"]+)" alt="([^"]*)"\s*/?></p>', one, body)


def boxes(body: str) -> str:
    def one(m):
        inner = m.group(1)
        k = re.match(r"\s*<p><strong>([^<]+)</strong>", inner)
        kind = BOXES.get(k.group(1).strip(" :"), "note") if k else "quote"
        # a box is narrower than the column: its code blocks shrink to match
        inner = re.sub(r'(<pre class="[a-z]+" style="font-size:)([\d.]+)pt',
                       lambda p: f"{p.group(1)}{max(6.0, float(p.group(2)) * 0.89):.2f}pt", inner)
        return f'<blockquote class="{kind}">{inner}</blockquote>'
    return re.sub(r"<blockquote>(.*?)</blockquote>", one, body, flags=re.S)


def tables(body: str, ch: int) -> str:
    def one(m):
        t = m.group(0)
        rows = t.count("<tr>")
        cls = "keep" if rows <= 7 else "long"
        return t.replace("<table>", f'<table class="{cls}">', 1)
    return re.sub(r"<table>.*?</table>", one, body, flags=re.S)


def pre_blocks(body: str) -> str:
    def one(m):
        code = m.group(2)
        lines = html.unescape(re.sub(r"<[^>]+>", "", code)).rstrip("\n").split("\n")
        longest = max((len(ln) for ln in lines), default=0)
        size = 8.6
        if longest:
            size = min(size, (TEXT_WIDTH_PT - 30) / (0.6 * longest))
        size = max(size, 6.2)
        cls = "keep" if len(lines) <= 38 else "long"
        return f'<pre class="{cls}" style="font-size:{size:.2f}pt">{m.group(1)}{code}</code></pre>'
    return re.sub(r"<pre>(<code[^>]*>)(.*?)</code></pre>", one, body, flags=re.S)


def soft_breaks(body: str) -> str:
    """A break opportunity after each / of inline code, so a path wraps
    between its parts and never inside one."""
    parts = re.split(r"(<pre.*?</pre>)", body, flags=re.S)
    for i in range(0, len(parts), 2):
        parts[i] = re.sub(r"<code>(.*?)</code>",
                          lambda m: "<code>" + re.sub(r"/(?=.)", "/<wbr>", m.group(1)) + "</code>",
                          parts[i], flags=re.S)
    return "".join(parts)


def chapter_title(body: str, ch: int) -> tuple[str, str]:
    m = re.search(r"<h1[^>]*>(.*?)</h1>", body, flags=re.S)
    title = re.sub(r"<[^>]+>", "", m.group(1)).strip() if m else f"{WORDS['chapter']} {ch}"
    if m:
        label = f"{WORDS['chapter']} {ch}" if ch else WORDS["intro"]
        head = (f'<header class="chap"><div class="chapno">{label}</div>'
                f'<h1 id="ch{ch}">{m.group(1)}</h1></header>')
        body = body[:m.start()] + head + body[m.end():]
    return body, title


def number_headings(body: str, ch: int) -> str:
    """2.3 on h2, nothing on h3: one level of numbers is enough to cite by."""
    n = 0

    def one(m):
        nonlocal n
        n += 1
        return f'{m.group(1)}<span class="secno">{ch}.{n}</span>{m.group(2)}</h2>'
    return re.sub(r"(<h2[^>]*>)(.*?)</h2>", one, body, flags=re.S) if ch else body


def render(path: Path, ch: int, md: MarkdownIt) -> tuple[str, str, list[tuple[str, str]]]:
    body = md.render(path.read_text())
    body, title = chapter_title(body, ch)
    body = number_headings(body, ch)
    body = figures(body, ch, path)
    body = pre_blocks(body)
    body = boxes(body)
    body = tables(body, ch)
    body = soft_breaks(body)
    # anchors must be unique across chapters
    # and short: Chrome makes a PDF named destination of every id, and a
    # long Thai slug overruns the length a PDF name may have
    k = 0

    def short_id(m):
        nonlocal k
        k += 1
        return f'{m.group(1)} id="c{ch}s{k}"'
    body = re.sub(r'(<h[2-4]) id="[^"]*"', short_id, body)
    secs = [(m.group(1), re.sub(r"<[^>]+>", " ", m.group(2)).strip())
            for m in re.finditer(r'<h2 id="([^"]+)"[^>]*>(.*?)</h2>', body, flags=re.S)]
    return body, title, secs


# ---- the page ---------------------------------------------------------------

def cover() -> str:
    """The cover: `mark`, the title, the subtitle and the `cover_lines` of
    guide.toml. {date} in a line becomes the date of the last commit, or
    today's outside a repository."""
    import datetime
    rev = subprocess.run(["git", "-C", str(HERE), "log", "-1", "--format=%cd", "--date=format:%Y-%m-%d"],
                         capture_output=True, text=True).stdout.strip() or datetime.date.today().isoformat()
    lines = CONF.get("cover_lines", [f"{WORDS['edition']} {{date}}"])
    foot = "\n".join(f"    <div>{html.escape(ln.replace('{date}', rev))}</div>" for ln in lines)
    art = CONF.get("cover_image")
    if art and not (HERE / art).is_file():
        sys.exit(f"cover_image not found: {art}")
    img = f'\n  <img class="cart" src="{(HERE / art).as_uri()}" alt="">' if art else ""
    return f"""<section class="cover">
  <div class="mark">{html.escape(CONF.get("mark", ""))}</div>{img}
  <h1 class="ctitle">{html.escape(TITLE)}</h1>
  <p class="csub">{html.escape(SUBTITLE)}</p>
  <div class="cfoot">
{foot}
  </div>
</section>"""


def toc(chapters: list[tuple[int, str, list[tuple[str, str]]]], pages: dict[str, int]) -> str:
    out = [f'<section class="toc"><h1 class="toch">{WORDS["contents"]}</h1>']
    for ch, title, secs in chapters:
        label = f"{WORDS['chapter']} {ch}" if ch else WORDS["intro"]
        pg = pages.get(f"ch{ch}", "")
        out.append(f'<div class="tch"><a href="#ch{ch}"><span class="tno">{label}</span>'
                   f'<span class="tt">{html.escape(title)}</span><span class="tp">{pg}</span></a></div>')
        for sid, st in secs:
            pg = pages.get(sid, "")
            out.append(f'<div class="tsec"><a href="#{sid}"><span class="tt">{html.escape(st)}</span>'
                       f'<span class="tp">{pg}</span></a></div>')
    out.append("</section>")
    return "\n".join(out)


def css_str(text: str) -> str:
    """Text for the inside of a CSS "..." string."""
    return text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ")


def page(parts: list[tuple[int, str, str]], front: str, flow: dict | None = None) -> str:
    css = (HERE / "style.css").read_text()
    named, secs = [], []
    for ch, title, body in parts:
        label = (f"{WORDS['chapter']} {ch} · " if ch else "") + title
        named.append(f'@page c{ch} {{ @top-right {{ content: "{css_str(label)}"; }} }}')
        secs.append(f'<section class="doc" style="page: c{ch}">{body}</section>')
    # the running head, top left of every page
    named.insert(0, f'@page {{ @top-left {{ content: "{css_str(CONF.get("running_head", TITLE))}"; }} }}')
    katex_css = (KATEX / "dist" / "katex.min.css").as_uri()
    return f"""<!doctype html>
<html lang="{CONF.get("lang", "th")}"><head><meta charset="utf-8"><title>{html.escape(TITLE)}</title>
<link rel="stylesheet" href="{katex_css}">
<style>{css}
{chr(10).join(named)}</style></head>
<body>
{front}
{chr(10).join(secs)}
<script>window.FLOW = {json.dumps(flow or {"actions": [], "probe": False})};
{(HERE / "flow.js").read_text()}</script>
</body></html>"""


def chrome() -> str:
    for c in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        if shutil.which(c):
            return c
    sys.exit("printing needs Google Chrome or Chromium")


def print_pdf(html_path: Path, pdf_path: Path) -> None:
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as prof:
        subprocess.run([chrome(), "--headless=new", "--disable-gpu", f"--user-data-dir={prof}",
                        "--no-pdf-header-footer", "--generate-pdf-document-outline",
                        "--no-first-run", "--no-default-browser-check", "--virtual-time-budget=20000",
                        f"--print-to-pdf={pdf_path}", html_path.as_uri()],
                       check=True, capture_output=True, timeout=600)


def heading_pages(pdf: Path) -> dict[str, int]:
    """Which page each link target landed on, read back from the printed PDF's
    named destinations, so the contents can carry page numbers."""
    try:
        from pypdf import PdfReader
    except ImportError:
        return {}
    r = PdfReader(str(pdf))
    index = {p.indirect_reference.idnum: i + 1 for i, p in enumerate(r.pages)}
    out = {}
    for name, dest in r.named_destinations.items():
        try:
            out[name.lstrip("/")] = index[dest.page.idnum]
        except Exception:
            pass
    return out


PAGE_H = (297 - 24 - 22) / 25.4 * 72        # the text block, points
FOOT = 22 / 25.4 * 72
PX = 0.75                                   # CSS px -> points


def block_info(html_path: Path) -> list[dict]:
    """Each top-level block's kind and height, measured by Chrome at the
    width of the text column."""
    probe = html_path.with_suffix(".flow.html")
    probe.write_text(html_path.read_text().replace("<body>", '<body style="width:170mm">', 1))
    with tempfile.TemporaryDirectory() as prof:
        r = subprocess.run([chrome(), "--headless=new", "--disable-gpu", f"--user-data-dir={prof}",
                            "--virtual-time-budget=10000", "--dump-dom", probe.as_uri()],
                           capture_output=True, text=True, timeout=300)
    probe.unlink()
    m = re.search(r'data-flow="([^"]*)"', r.stdout)
    return json.loads(html.unescape(m.group(1))) if m else []


def block_places(pdf: Path) -> dict[str, tuple[int, float]]:
    """Page and distance from the top of the text block, for every block."""
    from pypdf import PdfReader
    r = PdfReader(str(pdf))
    index = {p.indirect_reference.idnum: i + 1 for i, p in enumerate(r.pages)}
    out = {}
    for name, dest in r.named_destinations.items():
        try:
            out[name.lstrip("/")] = (index[dest.page.idnum], float(dest.get("/Top")))
        except Exception:
            pass
    return out


def flow_actions(info: list[dict], where: dict, done: list[dict]) -> list[dict]:
    """Where the pages should break differently. The aim is a page that is
    easy to read, not a full one: white space is welcome, a crowded page or a
    topic that starts in the last lines of a page is not.

    - A subsection heading that lands low on a page starts the next page
      instead, so a topic and its first paragraphs are read together.
    - A figure that misses fitting on its page by a few percent is drawn that
      much smaller, so it stays beside the text that introduces it."""
    order = [b for b in info if b["id"] in where]
    by_page: dict[int, list[dict]] = {}
    for b in order:
        by_page.setdefault(where[b["id"]][0], []).append(b)
    had = {(a["do"], a["id"]) for a in done}
    top = PAGE_H + FOOT
    out = []
    for i, b in enumerate(order):
        low = {"h3": 0.62, "h4": 0.76}.get(b["tag"])
        if low is None or ("break", b["id"]) in had:
            continue
        prev = order[i - 1] if i else None
        if prev is None or prev["tag"] in ("h2", "h3", "header"):
            continue                                    # it follows its parent heading
        if (top - where[b["id"]][1]) / PAGE_H > low:
            out.append({"do": "break", "id": b["id"]})
    for pg in sorted(by_page):
        nxt = by_page.get(pg + 1)
        last = by_page[pg][-1]
        if not nxt or last["sec"] != nxt[0]["sec"]:
            continue
        gap = where[last["id"]][1] - last["h"] * PX - FOOT
        head = nxt[:2]
        k = next((j for j, b in enumerate(head) if b["tag"] == "figure"), None)
        if gap < 0.2 * PAGE_H or k is None or any(b["tag"] != "p" for b in head[:k]):
            continue
        u = head[k]
        img, over = u["img"] * PX, sum(b["adv"] for b in head[:k]) * PX + u["h"] * PX - gap + 10
        if img and ("shrink", u["id"]) not in had and (img - over) / img >= 0.88:
            out.append({"do": "shrink", "id": u["id"], "mm": (img - over) / 72 * 25.4})
    # a section whose last page holds only a few lines: draw its last figure
    # smaller to take them back, or let the next section follow on that page
    starts = [i for i, b in enumerate(order) if b["tag"] in ("h2", "header")] + [len(order)]
    for a, z in zip(starts, starts[1:]):
        first, last = order[a], order[z - 1]
        bottom = where[last["id"]][1] - last["h"] * PX
        if bottom >= FOOT:
            used, runt = top - bottom, where[last["id"]][0] > where[first["id"]][0]
        else:
            used, runt = FOOT - bottom + 30, True       # its tail spilled onto one more page
        if not runt or used > 0.17 * PAGE_H:
            continue
        ids = {b["id"] for b in order[a:z]}
        tried = any(d.get("why") == "runt" and d["id"] in ids for d in done)
        figs = [] if tried else [b for b in order[a:z]
                                 if b["tag"] == "figure" and ("shrink", b["id"]) not in had]
        nxt = order[z] if z < len(order) else None
        if figs and figs[-1]["img"] * PX * 0.16 >= used + 14:
            f = figs[-1]
            out.append({"do": "shrink", "id": f["id"], "why": "runt",
                        "mm": (f["img"] * PX - used - 14) / 72 * 25.4})
        elif nxt and nxt["tag"] == "h2" and nxt["sec"] == last["sec"] and ("runon", nxt["id"]) not in had:
            out.append({"do": "runon", "id": nxt["id"]})
    return out


def settle(make, h: Path, pdf: Path, passes: int = 12) -> list[dict]:
    """Print, look at where the pages ended, adjust, and print again, until
    nothing more is worth changing."""
    done: list[dict] = []
    for n in range(passes):
        h.write_text(make({"actions": done, "probe": True}))
        info = block_info(h)
        print_pdf(h, pdf)
        new = flow_actions(info, block_places(pdf), done)
        new = [a for a in new if a not in done]
        if not new:
            break
        for a in new:
            done = [d for d in done if not (d["id"] == a["id"] and d["do"] == a["do"])] + [a]
        print(f"  page flow, pass {n + 1}: " + ", ".join(
            f"{sum(a['do'] == k for a in new)} {k}" for k in ("break", "shrink", "runon")))
    (WORK / "flow.json").write_text(json.dumps({"done": done, "info": info, "where": block_places(pdf)}))
    return done


def overflow_report(html_path: Path) -> None:
    js = """<script>addEventListener('load', () => document.fonts.ready.then(() => {
      const bad = [];
      for (const el of document.querySelectorAll('.katex-display, pre, table, figure img')) {
        const box = el.closest('section') || document.body;
        if (el.scrollWidth > el.clientWidth + 2 || el.getBoundingClientRect().right > box.getBoundingClientRect().right + 2)
          bad.push(el.tagName + ': ' + el.textContent.trim().slice(0, 70));
      }
      document.body.setAttribute('data-bad', JSON.stringify(bad));
    }));</script>"""
    probe = html_path.with_suffix(".probe.html")
    probe.write_text(html_path.read_text().replace("</body>", js + "</body>")
                     .replace("<body>", '<body style="width:170mm">', 1))
    with tempfile.TemporaryDirectory() as prof:
        r = subprocess.run([chrome(), "--headless=new", "--disable-gpu", f"--user-data-dir={prof}",
                            "--virtual-time-budget=10000", "--dump-dom", probe.as_uri()],
                           capture_output=True, text=True, timeout=300)
    probe.unlink()
    m = re.search(r'data-bad="([^"]*)"', r.stdout)
    for b in json.loads(html.unescape(m.group(1))) if m else []:
        print(f"  TOO WIDE: {b}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", type=int, help="build one chapter by number, to _build/chN.pdf")
    ap.add_argument("--figures", action="store_true", help="run figures/ch*.py first")
    ap.add_argument("--lang", default="", help="another edition: en reads guide.en.toml")
    ap.add_argument("--no-check", action="store_true")
    ap.add_argument("--no-flow", action="store_true", help="skip the page-flow passes (faster, for a draft)")
    a = ap.parse_args()

    if a.figures:
        for f in sorted((HERE / "figures").glob("ch*.py")):
            if a.only is not None and not f.stem.startswith(f"ch{a.only}"):
                continue
            print(f"figures: {f.name}")
            subprocess.run([sys.executable, str(f)], check=True, env=os.environ | {"GUIDE_LANG": EDITION})

    md = make_md()
    files = sorted(CHAPTERS.glob("[0-9]*.md"))
    parts, meta = [], []
    for f in files:
        ch = int(f.name.split("_")[0])
        if a.only is not None and ch != a.only:
            continue
        body, title, secs = render(f, ch, md)
        parts.append((ch, title, body))
        meta.append((ch, title, secs))
    if not parts:
        sys.exit("no chapters to build")

    WORK.mkdir(parents=True, exist_ok=True)
    if a.only is not None:
        h, pdf = WORK / f"ch{a.only}.html", WORK / f"ch{a.only}.pdf"
        make = lambda flow, pages=None: typeset(page(parts, "", flow))
    else:
        h, pdf = WORK / "guide.html", OUT
        make = lambda flow, pages=None: typeset(page(parts, cover() + toc(meta, pages or {}), flow))
    done = [] if a.no_flow else settle(make, h, pdf)
    # the print with the settled flow is where the contents get their page numbers
    h.write_text(make({"actions": done, "probe": True}))
    print_pdf(h, pdf)
    h.write_text(make({"actions": done, "probe": False}, heading_pages(pdf)))
    if not a.no_check:
        overflow_report(h)
    print_pdf(h, pdf)
    print(f"-> {pdf}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
