#!/usr/bin/env python3
"""Build "Kurs Notları.pdf" from the Markdown chapters in notes/chapters.

Pipeline: pandoc (Markdown -> HTML fragment) -> HTML template + style.css
-> headless Chrome (HTML -> PDF). If pdftotext is available, a second pass
fills page numbers into the table of contents.

Requirements: pandoc, Google Chrome (or Chromium); optional: pdftotext.
Usage: python3 notes/build.py [--out PATH] [--html-only]
"""
import argparse
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
CHAPTERS = HERE / "chapters"
DEFAULT_OUT = REPO / "Kurs Notları.pdf"
TITLE = "Ağları Katman Katman Anlamak"
SUBTITLE = "CCNA 200-301 kurs notları · Ethernet'ten kablosuz ağlara"

CHROME_CANDIDATES = [
    os.environ.get("CHROME", ""),
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    shutil.which("google-chrome") or "",
    shutil.which("chromium") or "",
    shutil.which("chromium-browser") or "",
]

TR_MONTHS = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz",
             "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]


def find_chrome():
    for c in CHROME_CANDIDATES:
        if c and Path(c).exists():
            return c
    sys.exit("Chrome/Chromium bulunamadı. CHROME ortam değişkeniyle yolunu ver.")


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, **kw)


def pandoc_fragment(md_files):
    out = subprocess.run(
        ["pandoc", "-f", "markdown+smart+fenced_divs+pipe_tables",
         "-t", "html5", "--wrap=none", "--number-sections",
         "--resource-path", str(HERE), *map(str, md_files)],
        check=True, capture_output=True, text=True)
    return out.stdout


def strip_tags(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def collect_headings(body):
    heads = []
    for m in re.finditer(r'<(h[12])\b[^>]*?\bid="([^"]+)"[^>]*>(.*?)</\1>', body, re.S):
        text = strip_tags(m.group(3))
        if m.group(1) == "h2" and text.endswith("Kendini sına"):
            continue
        heads.append((m.group(1), m.group(2), text))
    return heads


def toc_html(heads, pages):
    rows = []
    for level, hid, text in heads:
        pg = pages.get(hid, "")
        cls = "toc-1" if level == "h1" else "toc-2"
        rows.append(
            f'<li class="{cls}"><a href="#{hid}"><span class="t">{html.escape(text)}</span>'
            f'<span class="dots"></span><span class="p">{pg}</span></a></li>')
    return '<nav class="toc"><h1 class="toc-title">İçindekiler</h1><ol>' + "".join(rows) + "</ol></nav>"


def page(body, heads, pages):
    css = (HERE / "style.css").read_text(encoding="utf-8")
    d = date.today()
    built = f"{d.day} {TR_MONTHS[d.month - 1]} {d.year}"
    cover = f"""
<section class="cover">
  <p class="kicker">CCNA 200-301 · Jeremy's IT Lab kursuyla</p>
  <h1 class="cover-title">{TITLE}</h1>
  <p class="cover-sub">{SUBTITLE}</p>
  <p class="cover-topics">Fiziksel katman · Ethernet · IPv4/IPv6 · VLAN · STP · Routing · OSPF ·
  HSRP · ACL · NAT · Ağ servisleri · QoS · Layer 2 güvenliği · VPN · Cloud · Wireless</p>
  <div class="cover-box">Bu kitap, kurs boyunca sorduğum “neden?” sorularından ve Packet Tracer
  lablarımdan derlendi. Her bölüm bir kavramı temelden kurar, sık yapılan hataları gösterir ve
  ilgili labların raporlarına bağlanır.</div>
  <p class="cover-meta">Derleme tarihi: {built}<br>Kaynak: <code>notes/chapters/*.md</code> ·
  üretim: <code>python3 notes/build.py</code></p>
</section>"""
    return f"""<!DOCTYPE html>
<html lang="tr"><head><meta charset="utf-8"><title>{TITLE}</title>
<style>{css}</style></head>
<body>{cover}{toc_html(heads, pages)}<main>{body}</main></body></html>"""


def chrome_pdf(chrome, html_path, pdf_path):
    run([chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
         "--generate-pdf-document-outline", "--virtual-time-budget=10000",
         f"--print-to-pdf={pdf_path}", html_path.as_uri()],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def norm(s):
    s = unicodedata.normalize("NFKC", s).casefold()
    return re.sub(r"\W+", "", s)


def find_pages(pdf_path, heads):
    if not shutil.which("pdftotext"):
        print("pdftotext yok: içindekiler sayfa numarasız üretildi.")
        return {}
    txt = subprocess.run(["pdftotext", "-layout", str(pdf_path), "-"],
                         check=True, capture_output=True, text=True).stdout
    pages = [norm(p) for p in txt.split("\f")]
    # Skip cover + table of contents: start after the last page that contains the TOC title.
    start = max(i for i, p in enumerate(pages) if norm("İçindekiler") in p) + 1
    found, cur = {}, start
    for level, hid, text in heads:
        key = norm(text)[:40]
        for i in range(cur, len(pages)):
            if key and key in pages[i]:
                found[hid] = i + 1
                cur = i
                break
    return found


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--html-only", action="store_true")
    a = ap.parse_args()

    md_files = sorted(CHAPTERS.glob("*.md"))
    if not md_files:
        sys.exit("notes/chapters altında Markdown bulunamadı.")
    body = pandoc_fragment(md_files)
    heads = collect_headings(body)

    with tempfile.TemporaryDirectory() as tmp:
        # The HTML lives next to the chapters so relative image paths resolve.
        html_path = HERE / ".build.html"
        try:
            html_path.write_text(page(body, heads, {}), encoding="utf-8")
            if a.html_only:
                print(html_path)
                return
            chrome = find_chrome()
            pass1 = Path(tmp) / "pass1.pdf"
            chrome_pdf(chrome, html_path, pass1)
            pages = find_pages(pass1, heads)
            html_path.write_text(page(body, heads, pages), encoding="utf-8")
            chrome_pdf(chrome, html_path, a.out)
        finally:
            if not a.html_only and html_path.exists():
                html_path.unlink()
    missing = [t for _, h, t in heads if h not in pages]
    print(f"{a.out} · {len(heads)} başlık · sayfası bulunamayan: {len(missing)}")
    for t in missing[:10]:
        print("  -", t)


if __name__ == "__main__":
    main()
