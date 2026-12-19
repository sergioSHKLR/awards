#!/usr/bin/env python3
"""Build a source registry keyed by MIL-DTL-11589 slash-sheet number."""

import argparse
import hashlib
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
TITLE_RE = re.compile(r"\bRIBBON\s*,\s*(?P<title>.+?)\s*$", re.IGNORECASE)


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


def extract_pdf_text(pdf_path: Path) -> str:
    if not shutil.which("pdftotext"):
        raise RegistryError("pdftotext is required; install Poppler to index source PDFs")

    result = subprocess.run(
        ["pdftotext", "-layout", "-enc", "UTF-8", str(pdf_path), "-"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    if result.returncode:
        detail = result.stderr.strip() or f"pdftotext exited with status {result.returncode}"
        raise RegistryError(f"{pdf_path.name}: {detail}")
    return result.stdout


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
