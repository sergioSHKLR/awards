#!/usr/bin/env python3
"""Build a source registry keyed by MIL-DTL-11589 slash-sheet number."""

import argparse
import hashlib
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE_DIR = ROOT / "02-raw-slash-sheets"
DEFAULT_OUTPUT = ROOT / "05-slash-sheets-organized" / "source-registry.json"

DESIGNATION_RE = re.compile(
    r"\bMIL\s*[-–—]\s*DTL\s*[-–—]\s*11589\s*/\s*"
    r"(?P<number>\d+)\s*(?P<revision>[A-Z])?\b",
    re.IGNORECASE,
)
SUPERSEDING_RE = re.compile(
    r"\bSUPERSEDING\s+"
    r"MIL\s*[-–—]\s*DTL\s*[-–—]\s*11589\s*/\s*"
    r"(?P<number>\d+)\s*(?P<revision>[A-Z])?\b",
    re.IGNORECASE,
)
TITLE_RE = re.compile(r"\bRIBBON\s*,?\s*(?P<title>.+?)\s*$", re.IGNORECASE)
BBOX_WORD_RE = re.compile(
    r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="[\d.]+">(.*?)</word>',
    re.DOTALL,
)
BBOX_PAGE_RE = re.compile(r"<page\b[^>]*>(.*?)</page>", re.DOTALL)


class RegistryError(Exception):
    """Raised when a source PDF cannot be indexed without guessing."""


def extract_metadata(text: str, source_pdf: str) -> dict:
    designations = list(DESIGNATION_RE.finditer(text))
    if not designations:
        raise RegistryError(f"{source_pdf}: no MIL-DTL-11589 slash-sheet designation found")

    current = designations[0]
    number = current.group("number")
    revision = current.group("revision")
    designation = f"MIL-DTL-11589/{number}{revision or ''}"

    superseding = SUPERSEDING_RE.search(text)
    supersedes = None
    if superseding:
        old_number = superseding.group("number")
        old_revision = superseding.group("revision")
        supersedes = f"MIL-DTL-11589/{old_number}{old_revision or ''}"

    title = next(
        (
            re.sub(r"\s+", " ", match.group("title")).strip()
            for line in text.splitlines()
            if (match := TITLE_RE.search(line))
        ),
        None,
    )
    if not title:
        raise RegistryError(f"{source_pdf}: no ribbon title found")
    official_title = f"RIBBON, {title}"
    document_type = (
        "general_specification"
        if "GENERAL SPECIFICATION FOR" in official_title.upper()
        else "award_specification"
    )

    return {
        "document_id": f"MIL-DTL-11589/{number}",
        "document_type": document_type,
        "slash_sheet_number": number,
        "designation": designation,
        "revision": revision.upper() if revision else None,
        "supersedes": supersedes,
        "source_pdf": source_pdf,
        "official_title": official_title,
    }


def run_pdftotext(pdf_path: Path, extra_args: list[str]) -> str:
    if not shutil.which("pdftotext"):
        raise RegistryError("pdftotext is required; install Poppler to index source PDFs")

    result = subprocess.run(
        ["pdftotext", *extra_args, str(pdf_path), "-"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    if result.returncode:
        detail = result.stderr.strip() or f"pdftotext exited with status {result.returncode}"
        raise RegistryError(f"{pdf_path.name}: {detail}")
    return result.stdout


def should_join_tracked(left: str, right: str, gap: float) -> bool:
    """Join glyphs that Word drew as separate positioned runs.

    Real word spaces on these sheets are wider than the tracking gaps inside
    a word. Digit pieces such as "671" and "22" sit slightly farther apart
    than letters, and a short fragment may finish a longer piece ("PERSEDI"
    plus "N"). UNIT must not swallow the next word.
    """
    if gap <= 3.2:
        return True
    if re.fullmatch(r"[\d./-]+", left) and re.fullmatch(r"[\d./-]+", right) and gap <= 4.2:
        return True
    if gap <= 3.6 and re.fullmatch(r"[A-Za-z]{1,12}", left) and re.fullmatch(r"[A-Za-z]{1,2}", right):
        return True
    return False


def reflow_tracked_words(words: list[tuple[float, float, float, str]]) -> str:
    lines: list[tuple[float, list[tuple[float, float, str]]]] = []
    for x0, y0, x1, text in sorted(words, key=lambda item: (item[1], item[0])):
        if lines and abs(y0 - lines[-1][0]) <= 0.8:
            lines[-1][1].append((x0, x1, text))
        else:
            lines.append((y0, [(x0, x1, text)]))
    rendered = []
    for _, tokens in lines:
        tokens.sort()
        parts = [tokens[0][2]]
        previous_end = tokens[0][1]
        for x0, x1, text in tokens[1:]:
            if should_join_tracked(parts[-1], text, x0 - previous_end):
                parts[-1] += text
            else:
                parts.append(text)
            previous_end = x1
        rendered.append(" ".join(parts))
    return "\n".join(rendered)


def reflow_tracked_pdf(pdf_path: Path) -> str:
    """Rebuild words when a sheet stores each glyph in its own text run."""
    markup = run_pdftotext(pdf_path, ["-bbox", "-enc", "UTF-8"])
    pages = []
    for page in BBOX_PAGE_RE.findall(markup):
        words = []
        for x0, y0, x1, raw in BBOX_WORD_RE.findall(page):
            text = html.unescape(raw).strip()
            if text:
                words.append((float(x0), float(y0), float(x1), text))
        if words:
            pages.append(reflow_tracked_words(words))
    return "\f".join(pages)


def extract_pdf_text(pdf_path: Path) -> str:
    text = run_pdftotext(pdf_path, ["-layout", "-enc", "UTF-8"])
    if DESIGNATION_RE.search(text):
        return text
    reflowed = reflow_tracked_pdf(pdf_path)
    if DESIGNATION_RE.search(reflowed):
        return reflowed
    return text


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_registry(source_dir: Path) -> dict:
    pdfs = sorted(source_dir.glob("*.pdf"), key=lambda path: path.name.casefold())
    if not pdfs:
        raise RegistryError(f"No PDF source files found in {source_dir}")

    records = []
    seen = {}
    for pdf_path in pdfs:
        record = extract_metadata(extract_pdf_text(pdf_path), pdf_path.name)
        document_id = record["document_id"]
        if document_id in seen:
            raise RegistryError(
                f"Duplicate document number {document_id}: "
                f"{seen[document_id]} and {pdf_path.name}"
            )
        seen[document_id] = pdf_path.name
        record["sha256"] = sha256_file(pdf_path)
        records.append(record)

    records.sort(key=lambda record: int(record["slash_sheet_number"]))
    return {
        "schema_version": 1,
        "document_family": "MIL-DTL-11589",
        "identity_rule": "MIL-DTL-11589/<slash-sheet-number>; revision is separate",
        "records": records,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, default=DEFAULT_SOURCE_DIR)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args(argv)

    try:
        registry = build_registry(args.source_dir)
    except RegistryError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(registry, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"Indexed {len(registry['records'])} slash sheets into {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
