"""Step 10: the repository guide for the grader -> report/ (companion tables) and results/guide/ (page source).

Run after `make presentation`.  It reads result files and the deck in report/ only, so it also
runs on the submission copy without the licensed data.

Usage:  uv run scripts/10_guide.py                          companion tables and page source
        uv run --with pypdf scripts/10_guide.py --pdf       also print report/TSMOM_Repository_Guide.pdf (six pages)
                                                            and report/TSMOM_Repository_Guide_Appendix.pdf

`--pdf` needs Google Chrome or Chromium (version 131 or later) on the PATH, or its path in the
environment variable CHROME.  The appendix is printed first; the guide's index then shows on
which page of the appendix each section starts.  Set TSMOM_GUIDE_FONTS to
a folder with the IBM Plex Sans and Merriweather .woff2 files to print in the guide's fonts;
without it the printer falls back to installed fonts.
"""
import os
import shutil
import subprocess
import sys

from tsmom import guide, guide_html

CHROMES = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome",
           "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")


def chrome() -> str:
    for name in (os.environ.get("CHROME"), *CHROMES):
        if name and (shutil.which(name) or os.path.exists(name)):
            return shutil.which(name) or name
    raise SystemExit("guide: no Chrome or Chromium found; set CHROME to its path")


def print_pdf(page, pdf) -> None:
    subprocess.run([chrome(), "--headless=new", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={pdf}", page.resolve().as_uri()],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def section_pages(pdf) -> dict:
    """First page of each section, found by its running head."""
    from pypdf import PdfReader
    heads = {sid: " ".join(head.split()) for sid, head, _ in guide_html.SECTIONS}
    pages = {}
    for number, page in enumerate(PdfReader(str(pdf)).pages, 1):
        text = " ".join(page.extract_text().split())
        for sid, head in heads.items():
            if sid not in pages and head in text:
                pages[sid] = number
    return pages


def pages_of(pdf) -> int:
    from pypdf import PdfReader
    return len(PdfReader(str(pdf)).pages)


def main() -> None:
    tables = guide.run_guide()
    if "--pdf" not in sys.argv:
        return
    sheet = "print.html"                                                   # may name font files of this machine; deleted below
    print_pdf(guide_html.build(tables, name=sheet, fonts=True, part="appendix"), guide.APPENDIX_PDF)
    pages = section_pages(guide.APPENDIX_PDF)
    missing = [sid for sid, _, _ in guide_html.SECTIONS[6:] if sid not in pages]
    if missing:
        raise SystemExit(f"guide: sections not found in the printed appendix: {missing}")
    print_pdf(guide_html.build(tables, pages, name=sheet, fonts=True), guide.GUIDE_PDF)
    main_pages = section_pages(guide.GUIDE_PDF)
    if [main_pages.get(sid) for sid in guide_html.MAIN] != list(range(1, 7)) or pages_of(guide.GUIDE_PDF) != 6:
        raise SystemExit(f"guide: a page of the guide runs over; its sections start on pages {main_pages} of {pages_of(guide.GUIDE_PDF)}, expected one page each")
    (guide.BUILD / sheet).unlink()
    guide_html.build(tables, pages)                                        # the saved page sources, with the appendix's page numbers
    guide_html.build(tables, pages, part="appendix")
    print(f"--- printed {guide.GUIDE_PDF.relative_to(guide.ROOT)} (6 pages) and {guide.APPENDIX_PDF.name} ({pages_of(guide.APPENDIX_PDF)} pages; sections start on {pages})")


if __name__ == "__main__":
    main()
