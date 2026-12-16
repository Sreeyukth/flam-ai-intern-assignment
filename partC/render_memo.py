"""Render memo.md to PDF under several page settings and report page count and fill.

Checks the assignment's one-page requirement by rendering, not by word count. Converts the memo's
Markdown subset (one heading, bold, inline code, bullets, paragraphs) to HTML, prints it with WeasyPrint
and, if available, LibreOffice, and reads page counts and text extents with poppler (pdfinfo, pdftotext).
These are system tools (Homebrew), not in requirements.txt.

The submission renderer is WeasyPrint at SUBMISSION (US Letter, 11 pt, 1-inch margins); `--pdf` copies that
rendering to the given path (the hand-in `memo.pdf`). Other settings and LibreOffice are reported for
comparison only: the page count depends on the renderer (VER-011 D14).

    python submission/partC/render_memo.py --memo submission/partC/memo.md --out <new dir> [--pdf <path>]
"""
from __future__ import annotations

import argparse
import html
import json
import logging
import re
import shutil
import subprocess
import sys
from pathlib import Path

PT_PER = {"in": 72.0, "cm": 72.0 / 2.54}
PAGE_PT = {"letter": (612.0, 792.0), "A4": (595.28, 841.89)}
SETTINGS = [("letter", "11pt", "1in"), ("letter", "12pt", "1in"), ("A4", "11pt", "2cm"),
            ("A4", "12pt", "2.5cm")]
SUBMISSION = ("letter", "11pt", "1in")
TOOLS = ("weasyprint", "pdfinfo", "pdftotext")


def inline(s: str) -> str:
    """Escape text, then apply inline code and bold."""
    s = html.escape(s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    return re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)


def md_to_html_body(md: str) -> str:
    """Convert the memo's Markdown subset to HTML; continuation lines of a bullet start with two spaces."""
    out: list[str] = []
    para: list[str] = []
    items: list[str] = []

    def flush() -> None:
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
            para.clear()
        if items:
            out.append("<ul>" + "".join(f"<li>{inline(i)}</li>" for i in items) + "</ul>")
            items.clear()

    for line in md.splitlines():
        if not line.strip():
            flush()
        elif line.startswith("# "):
            flush()
            out.append(f"<h1>{inline(line[2:])}</h1>")
        elif line.startswith("- "):
            if para:
                flush()
            items.append(line[2:])
        elif line.startswith("  ") and items:
            items[-1] += " " + line.strip()
        else:
            if items:
                flush()
            para.append(line.strip())
    flush()
    return "\n".join(out)


def html_doc(body: str, page: str, font: str, margin: str) -> str:
    """Wrap the body in a print stylesheet: serif body text, 1.2 line height, small block gaps."""
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@page {{ size: {page}; margin: {margin}; }}
body {{ font-family: 'Times New Roman', Times, serif; font-size: {font}; line-height: 1.2; }}
h1 {{ font-size: 1.3em; margin: 0 0 0.4em 0; }}
p, ul {{ margin: 0 0 0.45em 0; }} ul {{ padding-left: 1.2em; }} li {{ margin: 0; }}
code {{ font-family: Menlo, monospace; font-size: 0.85em; }}
</style></head><body>{body}</body></html>"""


def to_pt(length: str) -> float:
    """'1in' or '2.5cm' -> points."""
    m = re.fullmatch(r"([\d.]+)(in|cm)", length)
    if not m:
        raise ValueError(f"unsupported length {length!r}")
    return float(m.group(1)) * PT_PER[m.group(2)]


def pdf_pages_and_bottoms(pdf: Path) -> tuple[int, list[float]]:
    """Page count (pdfinfo) and the lowest text baseline box on each page in points (pdftotext -bbox)."""
    info = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, check=True).stdout
    pages = int(re.search(r"Pages:\s+(\d+)", info).group(1))
    bbox = subprocess.run(["pdftotext", "-bbox", str(pdf), "-"], capture_output=True, text=True,
                          check=True).stdout
    bottoms = []
    for chunk in bbox.split("<page ")[1:]:
        ys = [float(y) for y in re.findall(r'yMax="([\d.]+)"', chunk)]
        bottoms.append(max(ys) if ys else 0.0)
    return pages, bottoms


def render_weasyprint(body: str, page: str, font: str, margin: str, out_dir: Path) -> dict:
    """Write <setting>.html and .pdf into out_dir; return the PDF path, page count and last-page fill."""
    name = f"{page}_{font}_{margin}"
    htm, pdf = out_dir / f"{name}.html", out_dir / f"{name}.pdf"
    htm.write_text(html_doc(body, page, font, margin), encoding="utf-8")
    subprocess.run(["weasyprint", str(htm), str(pdf)], capture_output=True, check=True)
    pages, bottoms = pdf_pages_and_bottoms(pdf)
    m, h = to_pt(margin), PAGE_PT[page][1]
    return {"setting": name, "pdf": pdf, "pages": pages,
            "last_page_body_fill": round((bottoms[-1] - m) / (h - 2 * m), 3)}


def pdf_text(pdf: Path) -> str:
    """Plain text of a PDF (pdftotext), whitespace collapsed: compares a stored PDF with a fresh render."""
    raw = subprocess.run(["pdftotext", str(pdf), "-"], capture_output=True, text=True, check=True).stdout
    return " ".join(raw.split())


def main() -> int:
    """Render every setting with WeasyPrint (and LibreOffice once), write report.json."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--memo", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--pdf", type=Path, help="copy the submission rendering here (replaces an existing file)")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if args.out.exists():
        logging.error("refusing to overwrite %s", args.out)
        return 2
    for tool in TOOLS:
        if shutil.which(tool) is None:
            logging.error("missing system tool: %s", tool)
            return 2
    args.out.mkdir(parents=True)
    body = md_to_html_body(args.memo.read_text(encoding="utf-8"))
    rows = []
    for page, font, margin in SETTINGS:
        res = render_weasyprint(body, page, font, margin, args.out)
        rows.append({"renderer": "weasyprint", "setting": res["setting"], "pages": res["pages"],
                     "last_page_body_fill": res["last_page_body_fill"],
                     "submission_setting": (page, font, margin) == SUBMISSION})
        if (page, font, margin) == SUBMISSION and args.pdf:
            shutil.copyfile(res["pdf"], args.pdf)
            logging.info("wrote %s (%d page(s))", args.pdf, res["pages"])
    soffice = shutil.which("soffice")
    if soffice:
        lo = (args.out / "libreoffice").resolve()  # soffice needs an absolute file:// URL
        lo.mkdir()
        src = args.out / "letter_12pt_1in.html"
        subprocess.run([soffice, f"-env:UserInstallation=file://{lo / 'profile'}", "--headless",
                        "--convert-to", "pdf", "--outdir", str(lo), str(src.resolve())],
                       capture_output=True, check=True, timeout=180)
        pages, bottoms = pdf_pages_and_bottoms(lo / "letter_12pt_1in.pdf")
        rows.append({"renderer": "libreoffice (ignores @page: A4, 1in margins, own block spacing)",
                     "setting": "letter_12pt_1in.html", "pages": pages,
                     "last_page_bottom_pt": [round(b, 1) for b in bottoms]})
        shutil.rmtree(lo / "profile", ignore_errors=True)
    text = args.memo.read_text(encoding="utf-8")
    summary = {"memo_lines": len(text.splitlines()), "memo_bytes": len(text.encode("utf-8")),
               "results": rows}
    (args.out / "report.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    for r in rows:
        print(json.dumps(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
