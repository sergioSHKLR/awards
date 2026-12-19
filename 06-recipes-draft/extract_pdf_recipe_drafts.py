#!/usr/bin/env python3
"""Extract ordered recipe rows from the indexed MIL-DTL-11589 PDFs."""

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "05-slash-sheets-organized"))
from build_source_registry import RegistryError, extract_pdf_text, sha256_file  # noqa: E402


DEFAULT_REGISTRY = ROOT / "05-slash-sheets-organized" / "source-registry.json"
DEFAULT_SOURCE_DIR = ROOT / "02-raw-slash-sheets"
DEFAULT_OUTPUT = ROOT / "06-recipes-draft" / "pdf-recipe-drafts.json"

VARIANT_RE = re.compile(
    r"\b(?P<label>guidon\s+streamer|regular|miniature|rosette|"
    r"shield(?:\s+ribbon)?|neck(?:\s+ribbon)?|streamers?)\b",
    re.IGNORECASE,
)
FUNCTION_RE = re.compile(
    r"\b(?P<function>edge\s*&\s*binder|ground|binder|stars|stripe|border|field)\b",
    re.IGNORECASE,
)
CABLE_RE = re.compile(r"\b(?P<cable>\d{5})\b")
PATTERN_CATEGORIES = (
    "vertical_stripes",
    "horizontal_stripes",
    "diagonals",
    "symmetric",
    "asymmetric",
    "other",
)
WIDTH_TOKEN = r"\d+(?:-\d+/\d+|/\d+)?"
WIDTH_METRIC_RE = re.compile(
    rf"(?P<width>{WIDTH_TOKEN})\s+(?P<metric>\d+(?:\.\d+)?)\s*mm\b",
    re.IGNORECASE,
)
WIDTH_RE = re.compile(
    rf"(?<![\w./])(?P<width>{WIDTH_TOKEN})(?:\s*[\"”])?(?![\w./])"
)
COLOR_CODE_RE = re.compile(r"\s+[A-Z]{1,5}\s*$")


class RecipeExtractionError(Exception):
    """Raised when source data is stale or cannot be extracted."""


def variant_name(label: str | None) -> str:
    if not label:
        return "unspecified"
    value = re.sub(r"\s+", " ", label).strip().lower()
    if value.startswith("guidon"):
        return "guidon_streamer"
    if value.startswith("streamer"):
        return "streamer"
    if value.startswith("shield"):
        return "shield"
    if value.startswith("neck"):
        return "neck"
    return value


def new_section(header: str, page: int, line_number: int) -> dict:
    match = VARIANT_RE.search(header)
    finish_match = re.search(r"\bFINISH\s*:?\s*(.+?)\s*$", header, re.IGNORECASE)
    if re.search(r"TOTAL\s+NUMBER\s+OF\s+ENDS", header, re.IGNORECASE):
        measurement_type = "warp_ends"
    elif re.search(r"WIDTH\s+OF\s+STRIPES|TOTAL\s+WIDTH", header, re.IGNORECASE):
        measurement_type = "stripe_width"
    else:
        measurement_type = "unknown"
    return {
        "variant": variant_name(match.group("label") if match else None),
        "variant_label": match.group("label") if match else None,
        "finish": re.sub(r"\s+", " ", finish_match.group(1)).strip() if finish_match else None,
        "measurement_type": measurement_type,
        "source_page": page,
        "source_line": line_number,
        "rows": [],
    }


def parse_recipe_row(line: str, page: int, line_number: int, measurement_type: str) -> dict | None:
    function_match = FUNCTION_RE.search(line)
    cable_matches = list(CABLE_RE.finditer(line))
    if not function_match or not cable_matches:
        return None

    cable_match = cable_matches[0]
    prefix = line[: function_match.start()]
    width_raw = None
    width_mm = None
    measurements_raw = None

    if measurement_type == "warp_ends":
        measurements_raw = re.sub(r"\s+", " ", prefix).strip()
    else:
        width_metrics = list(WIDTH_METRIC_RE.finditer(prefix))
        if width_metrics:
            width_match = width_metrics[-1]
            width_raw = width_match.group("width")
            width_mm = width_match.group("metric")
        else:
            width_matches = list(WIDTH_RE.finditer(prefix))
            if width_matches:
                width_raw = width_matches[-1].group("width")

    color_text = line[function_match.end() : cable_match.start()].strip()
    color_text = COLOR_CODE_RE.sub("", color_text).strip()
    trailing_text = line[cable_match.end() :].strip()
    function = re.sub(r"\s+", " ", function_match.group("function")).title()
    row_type = "device" if function.casefold() == "stars" else "stripe"

    return {
        "type": row_type,
        "width_raw": width_raw,
        "width_mm": width_mm,
        "measurement_type": measurement_type,
        "measurements_raw": measurements_raw,
        "function": function,
        "color_name": color_text or None,
        "cable_number": cable_match.group("cable"),
        "trailing_text": trailing_text or None,
        "source_page": page,
        "source_line": line_number,
        "source_text": re.sub(r"\s+", " ", line).strip(),
    }


def extract_recipe_sections(text: str) -> list[dict]:
    sections = []
    active_section = None
    size_variants_pending = False

    for page_number, page_text in enumerate(text.split("\f"), start=1):
        for line_number, line in enumerate(page_text.splitlines(), start=1):
            if re.search(r"\bCOLOR\s+PATTERN\b", line, re.IGNORECASE):
                active_section = new_section(line, page_number, line_number)
                sections.append(active_section)
                size_variants_pending = False
                continue

            if active_section is None:
                continue

            if re.search(r"\bTOTAL\s+NUMBER\s+OF\s+ENDS\b", line, re.IGNORECASE):
                active_section["measurement_type"] = "warp_ends"
            elif re.search(r"WIDTH\s+OF\s+STRIPES|TOTAL\s+WIDTH", line, re.IGNORECASE):
                active_section["measurement_type"] = "stripe_width"

            if re.search(r"\bSIZES?\s*:", line, re.IGNORECASE):
                size_variants_pending = True

            row = parse_recipe_row(
                line,
                page_number,
                line_number,
                active_section["measurement_type"],
            )
            variant_match = VARIANT_RE.match(line.strip())
            candidate_variant = (
                variant_name(variant_match.group("label")) if variant_match else None
            )
            if variant_match and row and (
                size_variants_pending
                or active_section["variant"] == "unspecified"
                or candidate_variant != active_section["variant"]
            ):
                active_section = new_section(variant_match.group("label"), page_number, line_number)
                active_section["measurement_type"] = sections[-1]["measurement_type"]
                active_section["finish"] = sections[-1]["finish"]
                sections.append(active_section)
                size_variants_pending = False
                row = parse_recipe_row(
                    line,
                    page_number,
                    line_number,
                    active_section["measurement_type"],
                )

            if row:
                active_section["rows"].append(row)

    return [section for section in sections if section["rows"]]


def build_recipe_drafts(registry_path: Path, source_dir: Path) -> dict:
    try:
        registry = json.loads(registry_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RecipeExtractionError(f"Cannot read source registry {registry_path}: {exc}") from exc

    records = []
    for source_record in registry.get("records", []):
        pdf_path = source_dir / source_record["source_pdf"]
        if not pdf_path.is_file():
            raise RecipeExtractionError(f"Source PDF is missing: {pdf_path}")
        if sha256_file(pdf_path) != source_record["sha256"]:
            raise RecipeExtractionError(
                f"Source PDF changed since registry generation: {pdf_path.name}; "
                "rebuild source-registry.json first"
            )

        if source_record["document_type"] == "general_specification":
            records.append(
                {
                    "document_id": source_record["document_id"],
                    "designation": source_record["designation"],
                    "source_pdf": source_record["source_pdf"],
                    "source_sha256": source_record["sha256"],
                    "official_title": source_record["official_title"],
                    "review_status": "not_applicable",
                    "parse_status": "not_applicable",
                    "issues": [],
                    "pattern_classification": {
                        "categories": [],
                        "status": "not_applicable",
                    },
                    "variants": [],
                }
            )
            continue

        try:
            sections = extract_recipe_sections(extract_pdf_text(pdf_path))
        except RegistryError as exc:
            raise RecipeExtractionError(str(exc)) from exc

        issues = []
        if not sections:
            issues.append("no_recipe_table_rows_found")
        for section in sections:
            if section["measurement_type"] == "warp_ends":
                issues.append("warp_end_counts_need_manual_interpretation")
            elif section["measurement_type"] == "unknown":
                issues.append(f"{section['variant']}_measurement_type_unknown")
            if section["variant"] == "unspecified":
                issues.append("recipe_variant_not_identified")
            if not any(row["type"] == "stripe" for row in section["rows"]):
                issues.append(f"{section['variant']}_has_no_parsed_stripe_rows")
            for row in section["rows"]:
                if row["type"] == "stripe" and not row["width_raw"]:
                    issues.append(f"{section['variant']}_stripe_width_not_parsed")
                if not row["color_name"]:
                    issues.append(f"{section['variant']}_color_name_not_parsed")

        records.append(
            {
                "document_id": source_record["document_id"],
                "designation": source_record["designation"],
                "source_pdf": source_record["source_pdf"],
                "source_sha256": source_record["sha256"],
                "official_title": source_record["official_title"],
                "review_status": "pending",
                "parse_status": "needs_review" if issues else "draft_extracted",
                "issues": sorted(set(issues)),
                "pattern_classification": {
                    "categories": [],
                    "status": "pending",
                },
                "variants": sections,
            }
        )

    try:
        registry_reference = str(registry_path.resolve().relative_to(ROOT))
    except ValueError:
        registry_reference = str(registry_path)

    return {
        "schema_version": 1,
        "source_registry": registry_reference,
        "pattern_categories": list(PATTERN_CATEGORIES),
        "records": records,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    parser.add_argument("--source-dir", type=Path, default=DEFAULT_SOURCE_DIR)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args(argv)

    try:
        drafts = build_recipe_drafts(args.registry, args.source_dir)
    except RecipeExtractionError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(drafts, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    pending = sum(record["parse_status"] == "needs_review" for record in drafts["records"])
    print(
        f"Extracted drafts for {len(drafts['records'])} slash sheets "
        f"({pending} need manual review) into {args.output}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
