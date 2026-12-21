#!/usr/bin/env python3
"""Create permission-authorized, local-only full-size Haskins ribbon crops."""

import argparse
import html
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REGISTRY = ROOT / "05-slash-sheets-organized" / "source-registry.json"
DEFAULT_PAGE_MAP = Path(__file__).with_name("haskins-page-map.json")
DEFAULT_OUTPUT = Path(__file__).with_name("haskins-local-crops")
DPI = 144
X_PT = 87.5
WIDTH_PT = 99
HEIGHT_PT = 27
Y_OFFSET_PT = 0.4
PAGE_RE = re.compile(r"<page\b([^>]*)>(.*?)</page>", re.IGNORECASE | re.DOTALL)
WORD_RE = re.compile(r"<word\b([^>]*)>(.*?)</word>", re.IGNORECASE | re.DOTALL)
ATTRIBUTE_RE = re.compile(r'\b([a-zA-Z]+)="([\d.]+)"')


def parse_bbox_pages(bbox_text):
    pages = []
    for attributes, body in PAGE_RE.findall(bbox_text):
        page_attributes = dict(ATTRIBUTE_RE.findall(attributes))
        page_words = []
        for word_attributes, content in WORD_RE.findall(body):
            word_attributes = dict(ATTRIBUTE_RE.findall(word_attributes))
            text = html.unescape(re.sub(r"<[^>]+>", "", content)).strip()
            y_max = word_attributes.get("yMax")
            if text and y_max:
                page_words.append((text, float(y_max)))
        pages.append(
            {
                "width": float(page_attributes["width"]),
                "height": float(page_attributes["height"]),
                "words": page_words,
            }
        )
    return pages


def crop_rectangle(y_max, dpi=DPI):
    scale = dpi / 72
    return (
        round(X_PT * scale),
        round((y_max + Y_OFFSET_PT) * scale),
        round(WIDTH_PT * scale),
        round(HEIGHT_PT * scale),
    )


def normalized_text(value):
    return " ".join(re.findall(r"[a-z0-9]+", value.lower()))


def build_crop_jobs(registry_records, page_map, bbox_pages):
    jobs = []
    seen_numbers = set()
    for record in registry_records:
        if record.get("document_type") == "general_specification":
            continue
        document_id = record["document_id"]
        page_info = page_map.get(document_id)
        if not page_info:
            raise ValueError(f"No Haskins page mapping exists for {document_id}.")
        page_number = int(page_info["page"])
        if page_number < 1 or page_number > len(bbox_pages):
            raise ValueError(f"Invalid PDF page {page_number} for {document_id}.")
        page = bbox_pages[page_number - 1]
        if abs(page["width"] - 612) > 1 or abs(page["height"] - 792) > 1:
            raise ValueError(
                f"Expected a letter-size guide page for {document_id}, "
                f"found {page['width']} x {page['height']} points."
            )
        # Later guide pages sometimes print the slash id with a hyphen
        # (MIL-DTL-11589-723) instead of a slash (MIL-DTL-11589/723).
        heading_forms = {document_id, document_id.replace("/", "-", 1)}
        matches = [y_max for text, y_max in page["words"] if text in heading_forms]
        if len(matches) > 1:
            title = normalized_text(page_info.get("guide_title", ""))
            matches = [
                y_max
                for y_max in matches
                if title
                in normalized_text(
                    " ".join(
                        text
                        for text, word_y_max in page["words"]
                        if word_y_max == y_max
                    )
                )
            ]
        if len(matches) != 1:
            raise ValueError(
                f"Expected one printed heading for {document_id} on page "
                f"{page_number}; found {len(matches)}."
            )
        number = int(record["slash_sheet_number"])
        if number in seen_numbers:
            raise ValueError(f"Duplicate slash-sheet number /{number}.")
        seen_numbers.add(number)
        jobs.append(
            {
                "document_id": document_id,
                "number": number,
                "page": page_number,
                "rectangle": crop_rectangle(matches[0]),
            }
        )
    return jobs


def render_crop(pdf_path, output_path, job, temp_dir):
    x, y, width, height = job["rectangle"]
    prefix = temp_dir / f"crop-{job['number']}"
    subprocess.run(
        [
            "pdftoppm",
            "-f",
            str(job["page"]),
            "-l",
            str(job["page"]),
            "-r",
            str(DPI),
            "-x",
            str(x),
            "-y",
            str(y),
            "-W",
            str(width),
            "-H",
            str(height),
            "-png",
            str(pdf_path),
            str(prefix),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    rendered = list(temp_dir.glob(f"crop-{job['number']}-*.png"))
    if len(rendered) != 1:
        raise RuntimeError(
            f"Expected one rendered crop for {job['document_id']}; found {len(rendered)}."
        )
    output_path.write_bytes(rendered[0].read_bytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", required=True, type=Path, help="User-provided Haskins PDF")
    parser.add_argument(
        "--registry", type=Path, default=DEFAULT_REGISTRY, help="Source registry JSON"
    )
    parser.add_argument(
        "--page-map", type=Path, default=DEFAULT_PAGE_MAP, help="Haskins page map JSON"
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Local-only crop output directory",
    )
    args = parser.parse_args()

    registry = json.loads(args.registry.read_text(encoding="utf-8"))
    page_map = json.loads(args.page_map.read_text(encoding="utf-8"))["document_pages"]
    bbox = subprocess.run(
        ["pdftotext", "-bbox", str(args.pdf), "-"],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    ).stdout
    jobs = build_crop_jobs(registry["records"], page_map, parse_bbox_pages(bbox))
    args.output_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="haskins-crop-") as temp_name:
        temp_dir = Path(temp_name)
        for job in jobs:
            output_path = args.output_dir / f"{job['number']}.png"
            render_crop(args.pdf, output_path, job, temp_dir)

    print(
        f"Created {len(jobs)} local-only full-size ribbon crops in "
        f"{args.output_dir}. Do not commit or redistribute these images."
    )


if __name__ == "__main__":
    main()
