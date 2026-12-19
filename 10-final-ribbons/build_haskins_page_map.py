#!/usr/bin/env python3
"""Build a page index for a user-supplied Haskins guide PDF."""

import argparse
import difflib
import json
import re
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REGISTRY = ROOT / "05-slash-sheets-organized" / "source-registry.json"
DEFAULT_OUTPUT = Path(__file__).with_name("haskins-page-map.json")
HEADING_RE = re.compile(
    r"^[ \t]*MIL[ \t]*-[ \t]*DTL[ \t]*-[ \t]*11589[ \t]*[/\-][ \t]*(\d+)\b[ \t]*(.*?)\s*$",
    re.IGNORECASE | re.MULTILINE,
)
DOCUMENT_ID_RE = re.compile(r"MIL-DTL-11589/(\d+)$", re.IGNORECASE)


def normalize_title(value):
    value = re.sub(r"\bRIBBON\b", " ", value, flags=re.IGNORECASE)
    return " ".join(re.findall(r"[a-z0-9]+", value.lower()))


def extract_page_headings(text):
    headings = {}
    for page_number, page_text in enumerate(text.split("\f"), start=1):
        for match in HEADING_RE.finditer(page_text):
            number = int(match.group(1))
            title = match.group(2).strip()
            headings.setdefault(number, []).append(
                {"page": page_number, "title": title}
            )
    return headings


def build_page_map(text, registry_records, page_count):
    headings = extract_page_headings(text)
    document_pages = {}
    unresolved = []

    for record in registry_records:
        document_id = record["document_id"]
        number_match = DOCUMENT_ID_RE.fullmatch(document_id)
        if not number_match:
            unresolved.append(
                {
                    "document_id": document_id,
                    "reason": "The source record has no supported slash-sheet identifier.",
                }
            )
            continue

        if record.get("document_type") == "general_specification":
            unresolved.append(
                {
                    "document_id": document_id,
                    "source_title": record.get("official_title"),
                    "reason": (
                        "This is the general specification, not an award ribbon. "
                        "The guide's printed /1 heading is a U.S. Air Force "
                        "Commendation Medal and must not be linked to it."
                    ),
                }
            )
            continue

        number = int(number_match.group(1))
        candidates = headings.get(number, [])
        if not candidates:
            unresolved.append(
                {
                    "document_id": document_id,
                    "source_title": record.get("official_title"),
                    "reason": "No matching slash-sheet heading was found in the guide.",
                }
            )
            continue

        source_title = normalize_title(record.get("official_title", ""))
        ranked = sorted(
            candidates,
            key=lambda item: difflib.SequenceMatcher(
                None, source_title, normalize_title(item["title"])
            ).ratio(),
            reverse=True,
        )
        selected = ranked[0]
        title_similarity = difflib.SequenceMatcher(
            None, source_title, normalize_title(selected["title"])
        ).ratio()
        document_pages[document_id] = {
            "page": selected["page"],
            "guide_title": selected["title"],
            "title_similarity": round(title_similarity, 3),
            "mapping_basis": "matching printed MIL-DTL-11589 slash-sheet number",
            "review_status": "page_link_candidate",
        }

    return {
        "schema_version": 1,
        "guide_title": (
            "Illustrated Guide – United States Military Specification "
            "MIL-DTL-11589 Ribbons, August 2024"
        ),
        "guide_page_count": page_count,
        "guide_pdf_included": False,
        "runtime_note": (
            "Load the user-provided guide PDF in the QC page to view these pages. "
            "The PDF is intentionally not copied into this repository."
        ),
        "mapping_note": (
            "Page links are matched by printed slash-sheet number. Title similarity "
            "is shown for review; candidates still need visual confirmation."
        ),
        "document_pages": document_pages,
        "unresolved_documents": unresolved,
    }


def read_pdf_text(pdf_path):
    result = subprocess.run(
        ["pdftotext", "-layout", str(pdf_path), "-"],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return result.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", required=True, type=Path, help="Haskins guide PDF")
    parser.add_argument(
        "--registry", type=Path, default=DEFAULT_REGISTRY, help="Source registry JSON"
    )
    parser.add_argument(
        "--output", type=Path, default=DEFAULT_OUTPUT, help="Output page-map JSON"
    )
    args = parser.parse_args()

    registry = json.loads(args.registry.read_text(encoding="utf-8"))
    page_count = int(
        subprocess.run(
            ["pdfinfo", str(args.pdf)],
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        .stdout.split("Pages:", 1)[1]
        .splitlines()[0]
        .strip()
    )
    result = build_page_map(
        read_pdf_text(args.pdf), registry["records"], page_count
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(
        f"Wrote {len(result['document_pages'])} page candidates; "
        f"{len(result['unresolved_documents'])} source records need another path."
    )


if __name__ == "__main__":
    main()
