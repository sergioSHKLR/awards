#!/usr/bin/env python3
"""Extract ordered recipe rows from the indexed MIL-DTL-11589 PDFs."""

import argparse
import html
import json
import re
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "05-slash-sheets-organized"))
from build_source_registry import (  # noqa: E402
    BBOX_PAGE_RE,
    BBOX_WORD_RE,
    RegistryError,
    extract_pdf_text,
    run_pdftotext,
    sha256_file,
)


DEFAULT_REGISTRY = ROOT / "05-slash-sheets-organized" / "source-registry.json"
DEFAULT_SOURCE_DIR = ROOT / "02-raw-slash-sheets"
DEFAULT_OUTPUT = ROOT / "06-recipes-draft" / "pdf-recipe-drafts.json"
SUPPLEMENT_PDF = ROOT / "05-slash-sheets-organized" / "MIL-DTL-11589F-Supplement1F.pdf"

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
    rf"(?P<width>{WIDTH_TOKEN})\s+(?P<metric>\d+(?:[.,]\d+)?)\s*mm\b",
    re.IGNORECASE,
)
WIDTH_RE = re.compile(
    rf"(?<![\w./])(?P<width>{WIDTH_TOKEN})(?:\s*[\"”])?(?![\w./])"
)
COLOR_CODE_RE = re.compile(r"\s+[A-Z]{1,5}\s*$")
# Longer service phrases have to win. "Marine" alone is not Marine Corps
# (Navy Fleet Marine Force is a Navy ribbon). The DoD approval sentence is
# not part of the title and must not mark a sheet as joint.
BRANCH_CODES = (
    "usa",
    "usar",
    "arng",
    "usn",
    "usnr",
    "usaf",
    "usafr",
    "ussf",
    "usmc",
    "usmcr",
    "uscg",
    "uscgr",
    "dod",
    "all",
)
BRANCH_RULES = (
    (re.compile(r"\bCOAST GUARD RESERVE\b"), ("uscgr",)),
    (re.compile(r"\b(?:SELECTED )?MARINE CORPS RESERVE\b"), ("usmcr",)),
    (re.compile(r"\bARMY RESERVE COMPONENTS?\b"), ("usar", "arng")),
    (re.compile(r"\bNATIONAL GUARD\b"), ("arng",)),
    (re.compile(r"\b(?:NAVAL|NAVY) RESERVE\b"), ("usnr",)),
    (re.compile(r"\bAIR RESERVE\b"), ("usafr",)),
    (re.compile(r"\bNAVY AND (?:US )?MARINE CORPS\b"), ("usn", "usmc")),
    (re.compile(r"\bDEPARTMENT OF THE NAVY\b"), ("usn", "usmc")),
    (re.compile(r"\bDEPART?MENT OF THE AIR FORCE\b"), ("usaf", "ussf")),
    (re.compile(r"\bSPACE FORCE\b|\bUSSF\b"), ("ussf",)),
    (re.compile(r"\bAIR FORCE\b|\bUSAF\b|\bAIRMAN\b"), ("usaf",)),
    (re.compile(r"\bCOAST GUARD\b"), ("uscg",)),
    (re.compile(r"\bMARINE CORPS\b|\bUSMC\b"), ("usmc",)),
    (re.compile(r"\bARMY\b"), ("usa",)),
    (re.compile(r"\bNAVY\b|\bUSN\b"), ("usn",)),
    (re.compile(r"\bDEPARTMENT OF DEFENSE\b|\bJOINT\b|\bDOD\b"), ("dod",)),
    (re.compile(r"\bINFANTRY\b|\bSOLDIER\b"), ("usa",)),
)
SUPPLEMENT_RE = re.compile(
    r"11589/?\s*(?P<number>\d+)\s+(?P<title>Ribbon,.+)$",
    re.IGNORECASE,
)
TITLE_STOP_RE = re.compile(
    r"this specification is approved|the requirements for acquiring|"
    r"color pattern|superseding|this supplement forms",
    re.IGNORECASE,
)
NOTE_LINE_RE = re.compile(r"^\s*\*|^\s*NOTE\b", re.IGNORECASE)
STARRED_WIDTH_RE = re.compile(rf"(?:^|\s)(?P<width>{WIDTH_TOKEN})\s*\*")
TOTAL_WIDTH_RE = re.compile(rf"(?P<width>{WIDTH_TOKEN})[\"”″]")
ALTERNATING_NOTE_RE = re.compile(
    r"(?:[A-Za-z]+|\d+)\s+\((?P<first_count>\d+)\)\s+(?P<first_color>.+?)\s+"
    r"(?P<first_cable>\d{5})\s+stripes\s+alternating\s+with\s+(?:[A-Za-z]+|\d+)\s+"
    r"\((?P<second_count>\d+)\)\s+(?P<second_color>.+?)\s+(?P<second_cable>\d{5})\s+"
    r"stripes,\s+all\s+of\s+equal\s+width,\s+beginning\s+and\s+ending\s+with\s+"
    r".+?\s+(?P<start_cable>\d{5})",
    re.IGNORECASE,
)
RAINBOW_LINE_RE = re.compile(
    rf"(?P<width>{WIDTH_TOKEN})(?:\s+(?P<metric>\d+(?:\.\d+)?))?\s*mm\b"
    rf".*?\b(?P<reverse>reverse\s+)?rainbow\b",
    re.IGNORECASE,
)
REGULAR_STAR_RE = re.compile(
    r"regular bar ribbon shall be woven with (?P<count>\d+) stars in a group"
    r".{0,500}?measure (?P<diameter>\d+/\d+) inch"
    r".{0,400}?letter\s+[\"“”]?M"
    r".{0,250}?2 rays of each star point downward"
    r".{0,250}?center star shall be centered on the ribbon width",
    re.IGNORECASE | re.DOTALL,
)
DIAGONAL_LAYOUT_RE = re.compile(
    rf"(?P<variant>regular|miniature)\s+size\s+ribbon\s*:(?P<body>.{{0,900}}?)"
    rf"(?=(?:regular|miniature)\s+size\s+ribbon\s*:|changes\s+from|\Z)",
    re.IGNORECASE | re.DOTALL,
)
DIAGONAL_BODY_RE = re.compile(
    rf"woven at a (?P<angle>\d+)\s*degree(?:\s+angle)?\s+from horizon"
    rf"(?:\s+from)?\s+(?P<start>upper\s+[a-z]+)\s+to\s+(?P<end>(?:bottom|lower)\s+[a-z]+)"
    rf".{{0,300}}?with\s+(?P<field_width>{WIDTH_TOKEN})\s+inch\s+diagonal\s+(?P<field_color>[a-z]+)\s+stripes"
    rf".{{0,200}}?alternating\s+(?P<band_width>{WIDTH_TOKEN})\s+inch\s+diagonal\s+(?P<band_color>[a-z]+)\s+stripes"
    rf".{{0,240}}?\b(?P=band_color)\b\s+diagonal\s+stripes\s+(?:shall\s+)?end\s+"
    rf"(?P<inset>{WIDTH_TOKEN})\s+inch\s+from\s+each\s+out(?:er)?\s+edge",
    re.IGNORECASE | re.DOTALL,
)
HORIZONTAL_MOUNT_RE = re.compile(
    r"mounted on the\s*ribbon bar with the (?P<named>[a-z]+) stripe\s*in the horizontal position",
    re.IGNORECASE,
)
SKIP_END_NOTE_RE = re.compile(
    r"(?P<count>one|two|three|four|five|six|\d+)\s+extra\s+"
    r"[A-Za-z]+\s+(?:[A-Z]{1,4}\s+)?(?P<cable>\d{5})\s+skip ends?"
    r".{0,160}?weaving over\s+(?P<over>\d+)\s+picks and under\s*(?P<under>\d+)\s+picks",
    re.IGNORECASE | re.DOTALL,
)
_SKIP_LAYOUT_RE = re.compile(
    rf"(?:(?P<band>{WIDTH_TOKEN})\s+inch\b|(?P<skip>1)\s+skip\s+end\b)",
    re.IGNORECASE,
)
_COUNT_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6}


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


def width_match_is_total_column(text: str, match: re.Match) -> bool:
    """The total-width column is marked with an inch sign and is not followed by millimeters."""
    width_end = match.end("width") if "width" in match.groupdict() else match.end()
    rest = text[width_end:]
    if re.match(r"\s*[\"”″]\s*\d+(?:\.\d+)?\s*mm\b", rest, re.IGNORECASE):
        return False
    if any(mark in text[width_end:match.end()] for mark in "\"”″"):
        return True
    end = match.end()
    return end < len(text) and text[end] in "\"”″"


def usable_width_matches(pattern: re.Pattern, text: str) -> list[re.Match]:
    return [match for match in pattern.finditer(text) if not width_match_is_total_column(text, match)]


def parse_width_fraction(raw: str | None) -> Fraction | None:
    if not raw:
        return None
    match = re.fullmatch(rf"({WIDTH_TOKEN})", raw)
    if not match:
        return None
    whole, mixed_num, mixed_den, slash_den = re.match(
        r"(\d+)(?:-(\d+)/(\d+)|/(\d+))?",
        raw,
    ).groups()
    value = Fraction(int(whole))
    if mixed_num:
        value += Fraction(int(mixed_num), int(mixed_den))
    elif slash_den:
        value = Fraction(int(whole), int(slash_den))
    return value


def format_width(value: Fraction) -> str:
    if value.denominator == 1:
        return str(value.numerator)
    if value.numerator > value.denominator:
        whole = value.numerator // value.denominator
        remainder = value - whole
        return f"{whole}-{remainder.numerator}/{remainder.denominator}"
    return f"{value.numerator}/{value.denominator}"


def row_is_starred(row: dict) -> bool:
    return STARRED_WIDTH_RE.search(row.get("source_text") or "") is not None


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
        width_metrics = usable_width_matches(WIDTH_METRIC_RE, prefix)
        if width_metrics:
            width_match = width_metrics[-1]
            width_raw = width_match.group("width")
            width_mm = width_match.group("metric").replace(",", ".")
        else:
            width_matches = usable_width_matches(WIDTH_RE, prefix)
            if width_matches:
                width_raw = width_matches[-1].group("width")

    color_text = line[function_match.end() : cable_match.start()].strip()
    color_text = COLOR_CODE_RE.sub("", color_text).strip()
    trailing_text = line[cable_match.end() :].strip()
    function = re.sub(r"\s+", " ", function_match.group("function")).title()
    if width_raw and re.fullmatch(r"\d{4,}", width_raw):
        width_raw = None
        width_mm = None
    # Notes say "center stripe" and name a cable. That is not a stripe row.
    if function == "Stripe" and not color_text:
        return None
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


def parse_provisional_color_row(line: str, page: int, line_number: int, measurement_type: str) -> dict | None:
    """A color and cable with no function word. Kept only when a note or the total assigns its width."""
    if re.search(r"\bstripe\b", line, re.IGNORECASE):
        return None
    if FUNCTION_RE.search(line):
        return None
    cable_matches = list(CABLE_RE.finditer(line))
    if not cable_matches:
        return None
    prefix = line[: cable_matches[0].start()]
    prefix = re.sub(r"\([^)]*\)", " ", prefix)
    prefix = re.sub(rf"\b{WIDTH_TOKEN}(?:\s*[\"”″])?", " ", prefix)
    prefix = re.sub(r"\b\d+(?:\.\d+)?\s*mm\b", " ", prefix, flags=re.IGNORECASE)
    prefix = re.sub(r"\b[A-Z]{1,4}\b", " ", prefix)
    words = re.findall(r"[A-Za-z][A-Za-z'#.-]*", prefix)
    if not words or len(words) > 4:
        return None
    color_text = " ".join(words)
    if len(color_text) < 3:
        return None
    return {
        "type": "stripe",
        "width_raw": None,
        "width_mm": None,
        "measurement_type": measurement_type,
        "measurements_raw": None,
        "function": "Ground",
        "color_name": color_text,
        "cable_number": cable_matches[0].group("cable"),
        "trailing_text": line[cable_matches[0].end() :].strip() or None,
        "source_page": page,
        "source_line": line_number,
        "source_text": re.sub(r"\s+", " ", line).strip(),
        "provisional": True,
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

            if NOTE_LINE_RE.search(line):
                active_section.setdefault("_notes", []).append(line.strip())
                active_section["_note_open"] = True
                continue
            if active_section.get("_note_open"):
                if line.strip() and not FUNCTION_RE.search(line):
                    active_section["_notes"].append(line.strip())
                    continue
                active_section["_note_open"] = False

            rainbow_match = RAINBOW_LINE_RE.search(line)
            if rainbow_match:
                active_section["rows"].append(
                    {
                        "type": "stripe",
                        "width_raw": rainbow_match.group("width"),
                        "width_mm": rainbow_match.group("metric"),
                        "measurement_type": active_section["measurement_type"],
                        "measurements_raw": None,
                        "function": "Rainbow",
                        "color_name": (
                            "Reverse Rainbow Pattern"
                            if rainbow_match.group("reverse")
                            else "Rainbow Pattern"
                        ),
                        "cable_number": None,
                        "trailing_text": None,
                        "source_page": page_number,
                        "source_line": line_number,
                        "source_text": re.sub(r"\s+", " ", line).strip(),
                        "rainbow_band": "reverse" if rainbow_match.group("reverse") else "forward",
                    }
                )
                continue

            row = parse_recipe_row(
                line,
                page_number,
                line_number,
                active_section["measurement_type"],
            )
            if row is None and active_section["measurement_type"] != "warp_ends":
                row = parse_provisional_color_row(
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
                if row is None and active_section["measurement_type"] != "warp_ends":
                    row = parse_provisional_color_row(
                        line,
                        page_number,
                        line_number,
                        active_section["measurement_type"],
                    )

            if row:
                active_section["rows"].append(row)

    for section in sections:
        apply_noted_stripe_groups(section)
        section.pop("_notes", None)
        section.pop("_note_open", None)
    return [section for section in sections if section["rows"]]


def apply_noted_stripe_groups(section: dict) -> None:
    """Split a starred group width that the sheet's note assigns to several stripes."""
    if section.get("measurement_type") == "warp_ends":
        return
    notes = " ".join(section.get("_notes") or [])
    notes = re.sub(r"\s+", " ", notes)
    expand_alternating_group(section, notes)
    split_triparted_groups(section, notes)
    fill_mirrored_width(section)
    fill_provisional_gap(section)
    drop_unassigned_provisionals(section)
    correct_misprinted_closing_edge(section)
    if section.get("measurement_type") == "unknown" and stripe_widths_match_total(section):
        section["measurement_type"] = "stripe_width"


def expand_alternating_group(section: dict, notes: str) -> None:
    match = ALTERNATING_NOTE_RE.search(notes)
    if not match:
        return
    first_count = int(match.group("first_count"))
    second_count = int(match.group("second_count"))
    total_count = first_count + second_count
    if first_count < 1 or second_count < 1 or total_count < 2:
        return
    start_cable = match.group("start_cable")
    first_cable = match.group("first_cable")
    second_cable = match.group("second_cable")
    if start_cable not in {first_cable, second_cable}:
        return
    for start, end in starred_width_runs(section["rows"]):
        run = section["rows"][start:end]
        if len(run) != 2:
            continue
        starred = [row for row in run if row_is_starred(row) and row.get("width_raw")]
        blank = [row for row in run if not row.get("width_raw")]
        if len(starred) != 1 or len(blank) != 1:
            continue
        cables = {row["cable_number"] for row in run}
        if cables != {first_cable, second_cable}:
            continue
        group_width = parse_width_fraction(starred[0]["width_raw"])
        if group_width is None or group_width <= 0:
            continue
        by_cable = {row["cable_number"]: row for row in run}
        counts = {first_cable: first_count, second_cable: second_count}
        stripe_width = group_width / total_count
        lead = first_cable if start_cable == first_cable else second_cable
        follow = second_cable if lead == first_cable else first_cable
        lead_left = counts[lead]
        follow_left = counts[follow]
        sequence = []
        while lead_left or follow_left:
            if lead_left:
                sequence.append(lead)
                lead_left -= 1
            if follow_left:
                sequence.append(follow)
                follow_left -= 1
        expanded = []
        for cable in sequence:
            template = by_cable[cable]
            row = dict(template)
            row["width_raw"] = format_width(stripe_width)
            row["width_mm"] = None
            row["source_text"] = (
                f"{row['width_raw']} {row['function']} {row['color_name']} {row['cable_number']} "
                "(equal stripe from the alternating-width note)"
            )
            expanded.append(row)
        section["rows"][start:end] = expanded
        return


def split_triparted_groups(section: dict, notes: str) -> None:
    if not re.search(r"\btriparted\b", notes, re.IGNORECASE):
        return
    for start, end in reversed(starred_width_runs(section["rows"])):
        run = section["rows"][start:end]
        starred = [row for row in run if row_is_starred(row) and row.get("width_raw")]
        if len(run) != 3 or len(starred) != 1 or any(row.get("width_raw") and not row_is_starred(row) for row in run):
            continue
        group_width = parse_width_fraction(starred[0]["width_raw"])
        if group_width is None or group_width <= 0:
            continue
        part = group_width / 3
        for row in run:
            row["width_raw"] = format_width(part)
            row["width_mm"] = None


def stripe_widths_match_total(section: dict) -> bool:
    totals = []
    for row in section["rows"]:
        for match in TOTAL_WIDTH_RE.finditer(row.get("source_text") or ""):
            parsed = parse_width_fraction(match.group("width"))
            if parsed is not None:
                totals.append(parsed)
    if not totals:
        return False
    total = Counter(totals).most_common(1)[0][0]
    stripes = [row for row in section["rows"] if row.get("type") == "stripe" and row.get("width_raw")]
    if not stripes:
        return False
    parsed = [parse_width_fraction(row["width_raw"]) for row in stripes]
    if any(value is None for value in parsed):
        return False
    return sum(parsed) == total


def fill_mirrored_width(section: dict) -> None:
    """Fill one blank stripe when the printed total and the opposite stripe agree."""
    stripes = [index for index, row in enumerate(section["rows"]) if row.get("type") == "stripe"]
    missing = [index for index in stripes if not section["rows"][index].get("width_raw")]
    if len(missing) != 1:
        return
    totals = []
    for row in section["rows"]:
        for match in TOTAL_WIDTH_RE.finditer(row.get("source_text") or ""):
            parsed = parse_width_fraction(match.group("width"))
            if parsed is not None:
                totals.append(parsed)
    if not totals:
        return
    total = Counter(totals).most_common(1)[0][0]
    known = sum(
        (parse_width_fraction(section["rows"][index]["width_raw"]) or Fraction(0))
        for index in stripes
        if index not in missing
    )
    gap = total - known
    if gap <= 0:
        return
    position = stripes.index(missing[0])
    mirror_position = len(stripes) - 1 - position
    if mirror_position == position or mirror_position < 0 or mirror_position >= len(stripes):
        return
    mirror = section["rows"][stripes[mirror_position]]
    if parse_width_fraction(mirror.get("width_raw")) != gap:
        return
    blank = section["rows"][missing[0]]
    if str(blank.get("cable_number")) != str(mirror.get("cable_number")):
        return
    if re.sub(r"\s+", " ", str(blank.get("color_name") or "")).casefold() != re.sub(
        r"\s+", " ", str(mirror.get("color_name") or "")
    ).casefold():
        return
    blank["width_raw"] = mirror["width_raw"]
    blank["width_mm"] = mirror.get("width_mm")


def fill_provisional_gap(section: dict) -> None:
    """Give one functionless row the missing width when that gap equals a neighboring stripe."""
    if section.get("measurement_type") == "warp_ends":
        return
    stripes = [index for index, row in enumerate(section["rows"]) if row.get("type") == "stripe"]
    missing = [
        index
        for index in stripes
        if section["rows"][index].get("provisional") and not section["rows"][index].get("width_raw")
    ]
    if len(missing) != 1:
        return
    totals = []
    for row in section["rows"]:
        for match in TOTAL_WIDTH_RE.finditer(row.get("source_text") or ""):
            parsed = parse_width_fraction(match.group("width"))
            if parsed is not None:
                totals.append(parsed)
    if not totals:
        return
    total = Counter(totals).most_common(1)[0][0]
    known = sum(
        (parse_width_fraction(section["rows"][index]["width_raw"]) or Fraction(0))
        for index in stripes
        if index not in missing
    )
    gap = total - known
    if gap <= 0:
        return
    position = stripes.index(missing[0])
    neighbor_widths = []
    for offset in (-1, 1):
        neighbor = position + offset
        if 0 <= neighbor < len(stripes):
            neighbor_widths.append(parse_width_fraction(section["rows"][stripes[neighbor]].get("width_raw")))
    if gap not in neighbor_widths:
        return
    blank = section["rows"][missing[0]]
    blank["width_raw"] = format_width(gap)
    blank["width_mm"] = None


def drop_unassigned_provisionals(section: dict) -> None:
    kept = []
    for row in section["rows"]:
        if row.get("provisional") and not row.get("width_raw"):
            continue
        row.pop("provisional", None)
        kept.append(row)
    section["rows"] = kept


def _color_key(row: dict) -> str:
    return re.sub(r"\s+", " ", str(row.get("color_name") or "")).casefold()


def correct_misprinted_closing_edge(section: dict) -> None:
    """Copy the opening edge when a wider closing edge is the only break in a mirrored total.

    A sheet can print the last Edge & Binder wider than the first even though both
    edges name the same cable and the stated total closes only when they match.
    The printed fraction stays in source_text. Other widths are left alone, and a
    bar that would still not be a mirror keeps the printed closing width.
    """
    if section.get("measurement_type") == "warp_ends":
        return
    stripes = [row for row in section["rows"] if row.get("type") == "stripe"]
    if len(stripes) < 3 or any(not row.get("width_raw") for row in stripes):
        return
    opening = stripes[0]
    closing = stripes[-1]
    if opening.get("function") != "Edge & Binder" or closing.get("function") != "Edge & Binder":
        return
    if str(opening.get("cable_number") or "") != str(closing.get("cable_number") or ""):
        return
    if not _color_key(opening) or _color_key(opening) != _color_key(closing):
        return
    opening_width = parse_width_fraction(opening.get("width_raw"))
    closing_width = parse_width_fraction(closing.get("width_raw"))
    if (
        opening_width is None
        or closing_width is None
        or opening_width <= 0
        or closing_width == opening_width
    ):
        return
    total = _printed_inch_total("\n".join(row.get("source_text") or "" for row in section["rows"]))
    if total is None:
        return
    parsed = [parse_width_fraction(row["width_raw"]) for row in stripes]
    if any(value is None for value in parsed) or sum(parsed) == total:
        return
    corrected = parsed[:-1] + [opening_width]
    if sum(corrected) != total:
        return
    signature = [
        (row.get("function"), str(row.get("cable_number") or ""), _color_key(row), width)
        for row, width in zip(stripes, corrected)
    ]
    if signature != list(reversed(signature)):
        return
    printed = closing["width_raw"]
    closing["width_raw"] = opening["width_raw"]
    closing["width_mm"] = opening.get("width_mm")
    note = (
        f"(printed {printed} replaced with the opening edge; "
        "the stated total closes only when the two edges match)"
    )
    source = closing.get("source_text") or ""
    if note not in source:
        closing["source_text"] = f"{source} {note}".strip()


def starred_width_runs(rows: list[dict]) -> list[tuple[int, int]]:
    runs = []
    index = 0
    while index < len(rows):
        row = rows[index]
        if row.get("type") == "stripe" and (row_is_starred(row) or not row.get("width_raw")):
            end = index
            while end < len(rows) and rows[end].get("type") == "stripe" and (
                row_is_starred(rows[end]) or not rows[end].get("width_raw")
            ):
                end += 1
            run = rows[index:end]
            if any(row_is_starred(item) and item.get("width_raw") for item in run) and any(
                not item.get("width_raw") for item in run
            ):
                runs.append((index, end))
            index = end
        else:
            index += 1
    return runs


def normalize_branch_text(value: str) -> str:
    text = value.upper().replace("’", "'").replace("“", " ").replace("”", " ")
    text = text.replace("U. S.", "US").replace("U.S.", "US")
    text = re.sub(r"[^A-Z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def match_branches(title: str) -> tuple[str, ...] | None:
    """Return the service codes named by a title, or None when it names none."""
    text = normalize_branch_text(title)
    for pattern, branches in BRANCH_RULES:
        if pattern.search(text):
            return branches
    return None


def sheet_title(text: str) -> str:
    """Title lines at the top of the sheet, including a wrapped second line."""
    first_page = text.split("\f", 1)[0]
    lines = first_page.splitlines()
    start = next(
        (index for index, line in enumerate(lines) if re.search(r"\bRIBBON\b", line, re.IGNORECASE)),
        None,
    )
    if start is None:
        return ""
    parts = []
    for line in lines[start : start + 8]:
        stripped = line.strip()
        if not stripped:
            if parts:
                break
            continue
        if TITLE_STOP_RE.search(stripped):
            break
        parts.append(re.sub(r"\s+", " ", stripped))
    return " ".join(parts)


def supplement_titles(text: str) -> dict[str, str]:
    """Slash-sheet titles from the general-specification index."""
    found = {}
    for line in text.splitlines():
        match = SUPPLEMENT_RE.search(line.strip())
        if not match:
            continue
        number = str(int(match.group("number")))
        if number in found:
            continue
        found[number] = re.sub(r"\s+", " ", match.group("title")).strip()
    return found


def resolve_branches(sheet_title_text: str, supplement_title: str | None = None) -> tuple[list[str], str]:
    """Prefer the sheet title. Use the supplement index only when that title names no service."""
    named = match_branches(sheet_title_text)
    if named is not None:
        return list(named), "title"
    if supplement_title:
        named = match_branches(supplement_title)
        if named is not None:
            return list(named), "supplement"
    return ["all"], "none"


def attach_star_layout(sections: list[dict], text: str) -> None:
    """Record the regular-bar star group from the sheet note. Do not invent a stripe width."""
    flat = re.sub(r"\s+", " ", text)
    match = REGULAR_STAR_RE.search(flat)
    if not match:
        return
    layout = {
        "kind": "star",
        "count": int(match.group("count")),
        "arrangement": "m",
        "diameter_raw": match.group("diameter"),
        "point": "up",
    }
    for section in sections:
        if section.get("variant") != "regular":
            continue
        for row in section["rows"]:
            if row.get("type") == "device" and str(row.get("function") or "").casefold() == "stars":
                if row.get("width_raw"):
                    continue
                row["device_layout"] = dict(layout)


def _row_names_color(row: dict, color: str) -> bool:
    return re.search(rf"\b{re.escape(color)}\b", row.get("color_name") or "", re.IGNORECASE) is not None


def attach_diagonal_layout(sections: list[dict], text: str) -> None:
    """Repeating diagonal stripes are a weave, not a left-to-right stack of those two widths."""
    flat = re.sub(r"\s+", " ", text)
    for paragraph in DIAGONAL_LAYOUT_RE.finditer(flat):
        body = DIAGONAL_BODY_RE.search(paragraph.group("body"))
        if not body:
            continue
        variant = paragraph.group("variant").lower()
        field_width = parse_width_fraction(body.group("field_width"))
        band_width = parse_width_fraction(body.group("band_width"))
        if field_width is None or band_width is None:
            continue
        for section in sections:
            if section.get("variant") != variant:
                continue
            field_row = None
            band_row = None
            for row in section["rows"]:
                if row.get("type") != "stripe":
                    continue
                width = parse_width_fraction(row.get("width_raw"))
                if width == field_width and _row_names_color(row, body.group("field_color")):
                    field_row = row
                if width == band_width and _row_names_color(row, body.group("band_color")):
                    band_row = row
            if field_row is None or band_row is None or field_row is band_row:
                continue
            section["stripe_layout"] = {
                "kind": "diagonal",
                "angle_degrees": int(body.group("angle")),
                "from": re.sub(r"\s+", " ", body.group("start")).strip().lower(),
                "to": re.sub(r"\s+", " ", body.group("end")).strip().lower(),
                "edge_inset_raw": body.group("inset"),
                "band_cable": band_row["cable_number"],
            }


def _collapse_letterspaced(text: str) -> str:
    """Join runs of spaced single letters. Layout extraction writes 't h e r i b b o n'."""
    flat = re.sub(r"\s+", " ", text)
    return re.sub(
        r"\b(?:[A-Za-z]\s+){2,}[A-Za-z]\b",
        lambda match: match.group(0).replace(" ", ""),
        flat,
    )


def attach_horizontal_layout(sections: list[dict], text: str) -> None:
    """The mount note turns the width stack into horizontal bands. Widths stay the band heights."""
    match = HORIZONTAL_MOUNT_RE.search(_collapse_letterspaced(text))
    if not match:
        return
    named = match.group("named").lower()
    for section in sections:
        if section.get("stripe_layout"):
            continue
        named_row = next(
            (
                row for row in section["rows"]
                if row.get("type") == "stripe" and _row_names_color(row, named)
            ),
            None,
        )
        if named_row is None:
            continue
        section["stripe_layout"] = {
            "kind": "horizontal",
            "named_stripe": named,
        }


def _count_word(value: str) -> int | None:
    token = value.strip().lower()
    if token.isdigit():
        return int(token)
    return _COUNT_WORDS.get(token)


def _skip_end_layout(text: str) -> dict | None:
    """Three skip ends between equal bands. The bar shows the same count in centered floats."""
    note = SKIP_END_NOTE_RE.search(text)
    if not note:
        return None
    skip_count = _count_word(note.group("count"))
    if not skip_count:
        return None
    items = []
    for match in _SKIP_LAYOUT_RE.finditer(text):
        window = text[match.end():match.end() + 80]
        cable = CABLE_RE.search(window)
        if not cable:
            continue
        if match.group("band"):
            items.append(("band", match.group("band"), cable.group("cable")))
        else:
            items.append(("skip", None, cable.group("cable")))
    for start in range(len(items)):
        if items[start][0] != "band":
            continue
        sequence = [items[start]]
        for item in items[start + 1:]:
            expect = "skip" if len(sequence) % 2 else "band"
            if item[0] != expect:
                break
            sequence.append(item)
        if len(sequence) < 3 or sequence[-1][0] != "band":
            continue
        bands = [item for item in sequence if item[0] == "band"]
        skips = [item for item in sequence if item[0] == "skip"]
        if len(skips) != skip_count or len(bands) != skip_count + 1:
            continue
        band_width = bands[0][1]
        band_cable = bands[0][2]
        skip_cable = skips[0][2]
        if any(item[1] != band_width or item[2] != band_cable for item in bands):
            continue
        if any(item[2] != skip_cable for item in skips) or skip_cable != note.group("cable"):
            continue
        width = parse_width_fraction(band_width)
        if width is None:
            continue
        return {
            "count": skip_count,
            "cable_number": skip_cable,
            "over_picks": int(note.group("over")),
            "under_picks": int(note.group("under")),
            "band_width_raw": band_width,
            "host_width": width * len(bands),
            "host_cable": band_cable,
            "bar_rows": skip_count,
        }
    return None


def attach_skip_end_layout(sections: list[dict], text: str) -> None:
    """Keep the skip ends inside the center stripe and record the centered dot grid."""
    layout = _skip_end_layout(re.sub(r"\s+", " ", text))
    if not layout:
        return
    stored = {
        "count": layout["count"],
        "cable_number": layout["cable_number"],
        "over_picks": layout["over_picks"],
        "under_picks": layout["under_picks"],
        "band_width_raw": layout["band_width_raw"],
        "bar_rows": layout["bar_rows"],
    }
    for section in sections:
        for row in section["rows"]:
            if row.get("type") != "stripe" or row.get("skip_ends"):
                continue
            if row.get("cable_number") != layout["host_cable"]:
                continue
            if parse_width_fraction(row.get("width_raw")) != layout["host_width"]:
                continue
            row["skip_ends"] = dict(stored)


def pdf_word_lines(pdf_path: Path, y_tolerance: float = 1.6) -> list[list[tuple[float, list[tuple[float, str]]]]]:
    """Words grouped into visual lines. Each line is (y, (x, text) pairs) in reading order."""
    markup = run_pdftotext(pdf_path, ["-bbox", "-enc", "UTF-8"])
    pages = []
    for page in BBOX_PAGE_RE.findall(markup):
        words = []
        for x0, y0, x1, raw in BBOX_WORD_RE.findall(page):
            text = html.unescape(raw).strip()
            if text:
                words.append((float(y0), float(x0), float(x1), text))
        words.sort()
        lines: list[tuple[float, list[tuple[float, str]]]] = []
        for y0, x0, _x1, text in words:
            if lines and abs(y0 - lines[-1][0]) <= y_tolerance:
                lines[-1][1].append((x0, text))
            else:
                lines.append((y0, [(x0, text)]))
        page_lines = []
        for y, tokens in lines:
            tokens.sort()
            page_lines.append((y, tokens))
        pages.append(page_lines)
    return pages


_COLOR_STOP_WORDS = {"Edge", "Binder", "Ground", "&", "White", "HA"}
_CONTINUATION_REJECT_RE = re.compile(
    r"FSC|AMSC|Source|http|Custodian|NOTE|CHANGES|Preparing|Review|"
    r"^(?:COLOR|CABLE|NUMBER|WIDTH|STRIPES|FUNCTION|ENDS|TOTAL|SIZES|INCHES|FILLING|YARN|PATTERN|FINISH|OF)$",
    re.IGNORECASE,
)


def _color_words_on_row(tokens: list[tuple[float, str]], cable_x: float) -> list[str]:
    words = []
    for x, text in tokens:
        if not (300 < x < cable_x - 8):
            continue
        if text in _COLOR_STOP_WORDS or text in {"Edge", "Binder", "Ground", "&"}:
            continue
        if re.fullmatch(r"[A-Z]{1,4}", text):
            continue
        words.append(text)
    return words


def _color_continuation(tokens: list[tuple[float, str]]) -> list[str] | None:
    """Wrapped color words, or None when the line is a footer or another row."""
    extra = []
    for x, text in tokens:
        if not (300 <= x <= 420):
            continue
        if text in _COLOR_STOP_WORDS:
            continue
        if re.fullmatch(r"67\d{3}", text) or _CONTINUATION_REJECT_RE.search(text):
            return None
        if text == "#" or re.fullmatch(r"[A-Za-z][A-Za-z#]*", text) or re.fullmatch(r"\d{1,2}", text):
            extra.append(text)
            continue
        return None
    return extra


def _end_count_rows(pdf_path: Path) -> list[dict]:
    """Warp-end rows whose count columns sit to the left of the color name."""
    rows = []
    pending_color = None
    pending_y = None
    for lines in pdf_word_lines(pdf_path):
        for y, tokens in lines:
            cable = next((text for _x, text in tokens if re.fullmatch(r"67\d{3}", text)), None)
            counts = [
                (x, 0 if text == "-" else int(text))
                for x, text in tokens
                if 90 <= x <= 230 and (text == "-" or re.fullmatch(r"\d{1,3}", text))
            ]
            if cable and counts and any(text in {"Ground", "Edge", "Binder"} for _x, text in tokens):
                cable_x = next(x for x, text in tokens if text == cable)
                function = (
                    "Edge & Binder"
                    if any(text == "Edge" for _x, text in tokens)
                    else "Ground"
                )
                row = {
                    "counts": counts,
                    "function": function,
                    "color_name": " ".join(_color_words_on_row(tokens, cable_x)).strip() or None,
                    "cable_number": cable,
                }
                rows.append(row)
                pending_color = row
                pending_y = y
                continue
            if pending_color is None or cable or counts or pending_y is None or abs(y - pending_y) > 20:
                pending_color = None
                pending_y = None
                continue
            extra = _color_continuation(tokens)
            if extra:
                pending_color["color_name"] = " ".join(
                    part for part in [pending_color["color_name"], *extra] if part
                )
                pending_y = y
            else:
                pending_color = None
                pending_y = None
    return rows


def _column_centers(count_rows: list[list[tuple[float, int]]], width: int) -> list[float] | None:
    complete = [counts for counts in count_rows if len(counts) == width]
    if len(complete) < 5:
        return None
    centers = []
    for index in range(width):
        xs = sorted(counts[index][0] for counts in complete)
        centers.append(xs[len(xs) // 2])
    if any(right - left < 12 for left, right in zip(centers, centers[1:])):
        return None
    return centers


def _align_counts(counts: list[tuple[float, int]], centers: list[float]) -> list[int] | None:
    aligned = [0] * len(centers)
    used = set()
    for x, value in counts:
        index = min(range(len(centers)), key=lambda item: abs(centers[item] - x))
        if index in used or abs(centers[index] - x) > 18:
            return None
        used.add(index)
        aligned[index] = value
    if len(used) != len(counts):
        return None
    return aligned


def read_rainbow_end_table(pdf_path: Path) -> dict | None:
    """The WWII victory end table: three size columns that sum to the printed totals."""
    parsed = _end_count_rows(pdf_path)
    centers = _column_centers([row["counts"] for row in parsed], 3)
    if not centers:
        return None
    rows = []
    for row in parsed:
        aligned = _align_counts(row["counts"], centers)
        if aligned is None or len(row["counts"]) != 3 or not row["color_name"]:
            return None
        if re.search(r"\b(?:Ground|Binder|Edge|FSC|AMSC)\b", row["color_name"]):
            return None
        rows.append(
            {
                "counts": {"regular": aligned[0], "miniature": aligned[1], "streamer": aligned[2]},
                "function": row["function"],
                "color_name": row["color_name"],
                "cable_number": row["cable_number"],
            }
        )
    if len(rows) < 20:
        return None
    totals = {
        key: sum(row["counts"][key] for row in rows) for key in ("regular", "miniature", "streamer")
    }
    if any(value <= 0 for value in totals.values()):
        return None
    return {"rows": rows, "totals": totals}


def read_two_column_end_table(pdf_path: Path) -> dict | None:
    """A regular / miniature end table with no printed stripe widths."""
    parsed = _end_count_rows(pdf_path)
    centers = _column_centers([row["counts"] for row in parsed], 2)
    if not centers:
        return None
    rows = []
    for row in parsed:
        if len(row["counts"]) != 2 or not row["color_name"]:
            return None
        aligned = _align_counts(row["counts"], centers)
        if aligned is None:
            return None
        rows.append(
            {
                "counts": aligned,
                "function": row["function"],
                "color_name": row["color_name"],
                "cable_number": row["cable_number"],
            }
        )
    if len(rows) < 8:
        return None
    return {"rows": rows}


def _stripe_from_end(item: dict, key: str, width: Fraction, total: int, band: str, source: dict) -> dict:
    count = item["counts"][key]
    piece = width * Fraction(count, total)
    return {
        "type": "stripe",
        "width_raw": format_width(piece),
        "width_mm": None,
        "measurement_type": "stripe_width",
        "measurements_raw": None,
        "function": item["function"],
        "color_name": item["color_name"],
        "cable_number": item["cable_number"],
        "trailing_text": None,
        "source_page": source.get("source_page"),
        "source_line": source.get("source_line"),
        "source_text": (
            f"{format_width(piece)} {item['function']} {item['color_name']} {item['cable_number']} "
            f"({count} ends of the {band} rainbow)"
        ),
    }


# One named cable from the Victory Medal sheet for each word of the simplified rainbow.
# The end-count table is not the drawing: its printed totals and counted cells disagree.
RAINBOW_SEQUENCE = (
    ("Purple", "67115"),
    ("Imperial Blue", "67175"),
    ("Emerald", "67128"),
    ("Yellow", "67108"),
    ("Old Glory Red", "67156"),
    ("Yellow", "67108"),
    ("Emerald", "67128"),
    ("Imperial Blue", "67175"),
    ("Purple", "67115"),
)


def _simplified_rainbow_stripe(source: dict, index: int, piece: Fraction, band: str) -> dict:
    color_name, cable = RAINBOW_SEQUENCE[index]
    outer_edge = (band == "forward" and index == 0) or (
        band == "reverse" and index == len(RAINBOW_SEQUENCE) - 1
    )
    function = "Edge & Binder" if outer_edge else "Ground"
    note = ""
    if index == 0:
        note = (
            " (purple, blue, green, yellow, red, and reverse up to the white stripe; "
            "Purple 67115, Imperial Blue 67175, Emerald 67128, Yellow 67108, Old Glory Red 67156)"
        )
    return {
        "type": "stripe",
        "width_raw": format_width(piece),
        "width_mm": None,
        "measurement_type": "stripe_width",
        "measurements_raw": None,
        "function": function,
        "color_name": color_name,
        "cable_number": cable,
        "trailing_text": None,
        "source_page": source.get("source_page"),
        "source_line": source.get("source_line"),
        "source_text": f"{format_width(piece)} {function} {color_name} {cable}{note}",
    }


def expand_rainbow_bands(sections: list[dict], table: dict | None = None) -> bool:
    """Replace each rainbow band with nine equal stripes: five colors and their reverse.

    The end-count table is ignored. A later rebuild must not put that table back.
    """
    del table
    expanded = False
    for section in sections:
        rebuilt = []
        for row in section["rows"]:
            band = row.get("rainbow_band")
            if not band:
                rebuilt.append(row)
                continue
            band_width = parse_width_fraction(row.get("width_raw"))
            if band_width is None or band_width <= 0:
                return False
            piece = band_width / len(RAINBOW_SEQUENCE)
            for index in range(len(RAINBOW_SEQUENCE)):
                rebuilt.append(_simplified_rainbow_stripe(row, index, piece, band))
            expanded = True
        section["rows"] = rebuilt
        if any(row.get("width_raw") for row in rebuilt):
            section["measurement_type"] = "stripe_width"
    if not expanded:
        return False
    sections[:] = [section for section in sections if section.get("measurement_type") != "warp_ends"]
    return True


def strip_rainbow_placeholders(sections: list[dict]) -> list[dict]:
    for section in sections:
        section["rows"] = [row for row in section["rows"] if not row.get("rainbow_band")]
    return [section for section in sections if section["rows"]]


def _insert_function_after_width(text: str, function: str) -> str:
    """Put a wrapped function word after the width so the stripe parser can see both."""
    metric = None
    for match in WIDTH_METRIC_RE.finditer(text):
        if not width_match_is_total_column(text, match):
            metric = match
    if metric is not None:
        return f"{text[:metric.end()]} {function} {text[metric.end():].lstrip()}"
    widths = usable_width_matches(WIDTH_RE, text)
    if widths:
        match = widths[-1]
        return f"{text[:match.end()]} {function} {text[match.end():].lstrip()}"
    return f"{function} {text}"


def _function_fragment(tokens: list[tuple[float, str]]) -> str | None:
    """A wrapped function word left on its own line, with only cable-code fragments beside it."""
    texts = [text for _x, text in tokens]
    if not any(text in {"Ground", "Edge"} for text in texts):
        return None
    for text in texts:
        if text in {"Ground", "Edge", "Binder", "&"}:
            continue
        if re.fullmatch(r"[A-Z]{1,4}", text) or re.fullmatch(r"\d{1,4}", text):
            continue
        return None
    return "Edge & Binder" if any(text == "Edge" for text in texts) else "Ground"


def _bbox_stripe_rows(pdf_path: Path) -> list[dict]:
    """Stripe rows from positioned text, ignoring cable fragments that wrap between lines."""
    rows = []
    line_number = 0
    pending_function = None
    for page_number, lines in enumerate(pdf_word_lines(pdf_path, y_tolerance=1.0), start=1):
        for _y, tokens in lines:
            line_number += 1
            text = " ".join(token for _x, token in tokens)
            if text.lstrip().startswith("*") or re.search(r"\bNOTE\b|\bskip ends?\b", text, re.IGNORECASE):
                pending_function = None
                continue
            fragment = _function_fragment(tokens)
            if fragment:
                pending_function = fragment
                continue
            row_text = text
            has_width = bool(usable_width_matches(WIDTH_METRIC_RE, text) or usable_width_matches(WIDTH_RE, text))
            if (
                pending_function
                and not FUNCTION_RE.search(text)
                and CABLE_RE.search(text)
                and has_width
            ):
                row_text = _insert_function_after_width(text, pending_function)
            pending_function = None
            row = parse_recipe_row(row_text, page_number, line_number, "stripe_width")
            if row and row["type"] == "stripe" and row.get("width_raw") and row.get("cable_number"):
                if row["function"] not in {"Ground", "Edge & Binder"}:
                    continue
                rows.append(row)
    return rows


def _printed_inch_total(text: str) -> Fraction | None:
    totals = []
    for match in TOTAL_WIDTH_RE.finditer(text):
        parsed = parse_width_fraction(match.group("width"))
        if parsed is not None:
            totals.append(parsed)
    if not totals:
        return None
    return Counter(totals).most_common(1)[0][0]


def recover_wrapped_stripe_section(pdf_path: Path, text: str, sections: list[dict]) -> bool:
    """Replace one unreadable stripe section when positioned rows sum to the printed total."""
    if len(sections) != 1:
        return False
    section = sections[0]
    total = _printed_inch_total(text)
    if total is None:
        return False
    current = [
        parse_width_fraction(row.get("width_raw"))
        for row in section["rows"]
        if row.get("type") == "stripe" and row.get("width_raw")
    ]
    if current and not any(value is None for value in current) and sum(current) == total:
        return False
    rows = _bbox_stripe_rows(pdf_path)
    parsed = [parse_width_fraction(row.get("width_raw")) for row in rows]
    if not rows or any(value is None for value in parsed) or sum(parsed) != total:
        return False
    if len(rows) <= len(section["rows"]):
        return False
    if re.search(r"three extra White HA 67101 skip ends", text, re.IGNORECASE):
        for row in rows:
            if row.get("cable_number") == "67118" and row.get("width_raw") == "7/16":
                row["source_text"] += " (three White 67101 skip ends stay inside this stripe)"
    section["rows"] = rows
    section["measurement_type"] = "stripe_width"
    return True


def _warp_section(variant: str, finish: str | None, rows: list[dict]) -> dict:
    return {
        "variant": variant,
        "variant_label": variant,
        "finish": finish,
        "measurement_type": "warp_ends",
        "source_page": rows[0]["source_page"] if rows else None,
        "source_line": rows[0]["source_line"] if rows else None,
        "rows": rows,
    }


def _end_count_stripe(item: dict, count: int) -> dict:
    return {
        "type": "stripe",
        "width_raw": None,
        "width_mm": None,
        "measurement_type": "warp_ends",
        "measurements_raw": f"{count} ends",
        "function": item["function"],
        "color_name": item["color_name"],
        "cable_number": item["cable_number"],
        "trailing_text": None,
        "source_page": None,
        "source_line": None,
        "source_text": f"{count} ends {item['function']} {item['color_name']} {item['cable_number']}",
    }


def replace_split_warp_table(pdf_path: Path, sections: list[dict]) -> bool:
    """Rebuild a two-column end table that the line parser split on the size legend."""
    if not sections or any(section.get("measurement_type") != "warp_ends" for section in sections):
        return False
    garbled = any(section.get("variant") == "unspecified" for section in sections) or any(
        re.search(r"[A-Za-z]", str(row.get("measurements_raw") or ""))
        for section in sections
        for row in section["rows"]
    )
    if not garbled:
        return False
    table = read_two_column_end_table(pdf_path)
    if table is None:
        return False
    finish = sections[0].get("finish")
    regular = [
        _end_count_stripe(item, item["counts"][0])
        for item in table["rows"]
        if item["counts"][0] > 0
    ]
    miniature = [
        _end_count_stripe(item, item["counts"][1])
        for item in table["rows"]
        if item["counts"][1] > 0
    ]
    if not regular or not miniature:
        return False
    sections[:] = [
        _warp_section("regular", finish, regular),
        _warp_section("miniature", finish, miniature),
    ]
    return True


# uscg-antarctic.svg band widths, in 128ths of an inch, normalized onto 1-3/8.
# Fills are the SVG paints; cables are the nearest palette entries.
# A 6px #bcccd4 overlap inside the center band is not a stripe.
ANTARCTICA_SVG_BANDS = (
    (20, "Edge & Binder", "Black", "67138", "#2b2b2b"),
    (19, "Ground", "Blue Turquoise", "67162", "#87c8e8"),
    (18, "Ground", "Brittany Blue", "67119", "#a0d1e1"),
    (12, "Ground", "Forget-me-not", "67168", "#b5d5cf"),
    (12, "Ground", "River Blue", "67164", "#bcccd4"),
    (14, "Ground", "White", "67101", "#eeedef"),
    (12, "Ground", "River Blue", "67164", "#bcccd4"),
    (12, "Ground", "Forget-me-not", "67168", "#b5d5cf"),
    (18, "Ground", "Brittany Blue", "67119", "#a0d1e1"),
    (19, "Ground", "Blue Turquoise", "67162", "#87c8e8"),
    (20, "Edge & Binder", "Black", "67138", "#2b2b2b"),
)


def _antarctica_stripe(numer: int, den: int, function: str, color_name: str, cable: str, fill: str, center: bool) -> dict:
    width = format_width(Fraction(numer, den))
    note = f" ({fill} in 01-raw-svgs/uscg-antarctic.svg)"
    if center:
        note += "; a 6px overlap of the neighboring fill inside this band is not a separate stripe"
    return {
        "type": "stripe",
        "width_raw": width,
        "width_mm": None,
        "measurement_type": "stripe_width",
        "measurements_raw": None,
        "function": function,
        "color_name": color_name,
        "cable_number": cable,
        "trailing_text": None,
        "source_page": 1,
        "source_line": None,
        "source_text": f"{width} {function} {color_name} {cable}{note}",
    }


def antarctica_svg_sections(finish: str | None) -> list[dict]:
    """The regular bar follows uscg-antarctic.svg. Miniature is the same bar at half scale."""
    sections = []
    for variant, label, den in (("regular", "REGULAR", 128), ("miniature", "MINIATURE", 256)):
        rows = []
        for index, band in enumerate(ANTARCTICA_SVG_BANDS):
            numer, function, color_name, cable, fill = band
            rows.append(
                _antarctica_stripe(numer, den, function, color_name, cable, fill, center=index == 5)
            )
        sections.append(
            {
                "variant": variant,
                "variant_label": label,
                "finish": finish,
                "measurement_type": "stripe_width",
                "source_page": 1,
                "source_line": None,
                "rows": rows,
            }
        )
    return sections


# Regular POW cables are split across lines. Layout text prints the first blue
# cable as 16717 by placing the previous row's trailing 1 beside 6717.
POW_REGULAR_BANDS = (
    ("1/32", "0.8", "Edge & Binder", "Old Glory Red", "67156", "6715", "6", ""),
    ("1/32", "0.8", "Ground", "Old Glory Red", "67156", "6715", "6", ""),
    ("3/32", "2.4", "Ground", "White", "67101", "6710", "1", ""),
    ("1/16", "1.6", "Ground", "Old Glory Blue", "67178", "6717", "8", "16717"),
    ("1/8", "3.2", "Ground", "White", "67101", "6710", "1", "filling White"),
    ("11/16", "17.4", "Ground", "Black", "67138", "6713", "8", "filling HA 67101"),
    ("1/8", "3.2", "Ground", "White", "67101", "6710", "1", ""),
    ("1/16", "1.6", "Ground", "Old Glory Blue", "67178", "6717", "8", ""),
    ("3/32", "2.4", "Ground", "White", "67101", "6710", "1", ""),
    ("1/32", "0.8", "Ground", "Old Glory Red", "67156", "6715", "6", ""),
    ("1/32", "0.8", "Edge & Binder", "Old Glory Red", "67156", "6715", "6", ""),
)


def _pow_regular_stripe(band: tuple) -> dict:
    width, mm, function, color_name, cable, left, right, extra = band
    note = f" (cable digits {left} and {right} were on separate lines)"
    if extra == "16717":
        note += "; a layout reading of 16717 is the previous row's trailing 1 beside 6717"
    elif extra:
        note += f"; {extra}"
    return {
        "type": "stripe",
        "width_raw": width,
        "width_mm": mm,
        "measurement_type": "stripe_width",
        "measurements_raw": None,
        "function": function,
        "color_name": color_name,
        "cable_number": cable,
        "trailing_text": None,
        "source_page": 1,
        "source_line": None,
        "source_text": f"{width} {mm} mm {function} {color_name} {cable}{note}",
    }


def apply_pow_regular(sections: list[dict]) -> list[dict]:
    """The regular table's wrapped cables otherwise collapse to one blue row."""
    for section in sections:
        if section.get("variant") != "regular":
            continue
        section["measurement_type"] = "stripe_width"
        section["rows"] = [_pow_regular_stripe(band) for band in POW_REGULAR_BANDS]
    return sections


# U.S._Coast_Guard_Good_Conduct_Medal_ribbon.svg on a 1024-wide, 1-3/8 in bar.
# White runs x=444.70857..585.14286 (0.1886 in, nearest 3/16). Field #6f263d
# is nearest cable 67157 (#762A40). Equal sides of the remainder are 19/32.
# The drawing's center sits about 3px right of 512. It has no separate edge color.
# MIL-DTL-11589/91 prints the Reserve ribbon, which is a different award.
CG_GOOD_CONDUCT_BANDS = (
    (Fraction(19, 32), "Ground", "Soldier Red", "67157", "#6f263d"),
    (Fraction(3, 16), "Ground", "White", "67101", "#ffffff"),
    (Fraction(19, 32), "Ground", "Soldier Red", "67157", "#6f263d"),
)


def _cg_good_conduct_stripe(width: Fraction, function: str, color_name: str, cable: str, fill: str) -> dict:
    label = format_width(width)
    return {
        "type": "stripe",
        "width_raw": label,
        "width_mm": None,
        "measurement_type": "stripe_width",
        "measurements_raw": None,
        "function": function,
        "color_name": color_name,
        "cable_number": cable,
        "trailing_text": None,
        "source_page": 1,
        "source_line": None,
        "source_text": (
            f"{label} {function} {color_name} {cable} ({fill} in "
            "U.S._Coast_Guard_Good_Conduct_Medal_ribbon.svg); "
            "MIL-DTL-11589/91 prints the Reserve ribbon"
        ),
    }


def coast_guard_good_conduct_sections(finish: str | None) -> list[dict]:
    """Regular medal from the SVG. Miniature is the same bar at half scale."""
    sections = []
    for variant, label, scale in (("regular", "REGULAR", 1), ("miniature", "MINIATURE", 2)):
        rows = [
            _cg_good_conduct_stripe(width / scale, function, color_name, cable, fill)
            for width, function, color_name, cable, fill in CG_GOOD_CONDUCT_BANDS
        ]
        sections.append(
            {
                "variant": variant,
                "variant_label": label,
                "finish": finish,
                "measurement_type": "stripe_width",
                "source_page": 1,
                "source_line": None,
                "rows": rows,
            }
        )
    return sections


def apply_drawing_overrides(document_id: str, sections: list[dict]) -> None:
    """Drawings that the printed period does not reproduce by itself."""
    if document_id == "MIL-DTL-11589/278":
        for section in sections:
            for row in section.get("rows") or []:
                skip = row.get("skip_ends")
                if skip and skip.get("count") == 3 and skip.get("cable_number") == "67101":
                    # Air_and_Space_OS_Short_Tour_Ribbon.svg stacks four white floats on each skip.
                    skip["bar_rows"] = 4
    if document_id == "MIL-DTL-11589/617":
        for section in sections:
            layout = section.get("stripe_layout")
            if layout and layout.get("kind") == "diagonal":
                # Air_Force_Combat_Action_ribbon.svg shows five yellow bands.
                # The 1/8 + 1/16 period at 50° also paints corner stubs.
                layout["band_count"] = 5


def apply_sheet_interpretations(document_id: str, sections: list[dict]) -> list[dict]:
    """Keep adopted ribbon readings across a later rebuild."""
    if document_id == "MIL-DTL-11589/11":
        finish = next((section.get("finish") for section in sections if section.get("finish")), "Plain")
        return antarctica_svg_sections(finish)
    if document_id == "MIL-DTL-11589/91":
        finish = next((section.get("finish") for section in sections if section.get("finish")), "PLAIN")
        return coast_guard_good_conduct_sections(finish)
    if document_id == "MIL-DTL-11589/319":
        return apply_pow_regular(sections)
    return sections


def apply_pdf_geometry(pdf_path: Path, text: str, sections: list[dict]) -> list[dict]:
    """Use positioned text where wrapped columns hid a stripe or rainbow table."""
    has_rainbow = any(row.get("rainbow_band") for section in sections for row in section.get("rows", []))
    if has_rainbow:
        if expand_rainbow_bands(sections):
            return sections
        sections = strip_rainbow_placeholders(sections)
    else:
        sections = strip_rainbow_placeholders(sections)
    if recover_wrapped_stripe_section(pdf_path, text, sections):
        return sections
    replace_split_warp_table(pdf_path, sections)
    return sections


def verified_pdf_text(source_record: dict, source_dir: Path) -> str:
    pdf_path = source_dir / source_record["source_pdf"]
    if not pdf_path.is_file():
        raise RecipeExtractionError(f"Source PDF is missing: {pdf_path}")
    if sha256_file(pdf_path) != source_record["sha256"]:
        raise RecipeExtractionError(
            f"Source PDF changed since registry generation: {pdf_path.name}; "
            "rebuild source-registry.json first"
        )
    try:
        return extract_pdf_text(pdf_path)
    except RegistryError as exc:
        raise RecipeExtractionError(str(exc)) from exc


def build_recipe_drafts(registry_path: Path, source_dir: Path) -> dict:
    try:
        registry = json.loads(registry_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RecipeExtractionError(f"Cannot read source registry {registry_path}: {exc}") from exc

    supplement = {}
    for source_record in registry.get("records", []):
        if source_record.get("document_type") == "general_specification":
            supplement = supplement_titles(verified_pdf_text(source_record, source_dir))
            break
    if not supplement and SUPPLEMENT_PDF.is_file():
        try:
            supplement = supplement_titles(extract_pdf_text(SUPPLEMENT_PDF))
        except RegistryError as exc:
            raise RecipeExtractionError(str(exc)) from exc

    records = []
    for source_record in registry.get("records", []):
        text = verified_pdf_text(source_record, source_dir)
        if source_record["document_type"] == "general_specification":
            records.append(
                {
                    "branches": [],
                    "branch_source": "not_applicable",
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

        sections = extract_recipe_sections(text)
        pdf_path = source_dir / source_record["source_pdf"]
        sections = apply_pdf_geometry(pdf_path, text, sections)
        sections = apply_sheet_interpretations(source_record["document_id"], sections)
        attach_star_layout(sections, text)
        attach_diagonal_layout(sections, text)
        attach_horizontal_layout(sections, text)
        attach_skip_end_layout(sections, text)
        apply_drawing_overrides(source_record["document_id"], sections)
        title = sheet_title(text) or source_record["official_title"]
        branches, branch_source = resolve_branches(
            title,
            supplement.get(str(source_record.get("slash_sheet_number", ""))),
        )

        issues = []
        if not sections:
            issues.append("no_recipe_table_rows_found")
        for section in sections:
            issues.extend(section.pop("parser_issues", []))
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
                "branches": branches,
                "branch_source": branch_source,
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
        "schema_version": 2,
        "branch_codes": list(BRANCH_CODES),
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
    counts = Counter(code for record in drafts["records"] for code in record["branches"])
    supplement_count = sum(record["branch_source"] == "supplement" for record in drafts["records"])
    unnamed_count = sum(record["branch_source"] == "none" for record in drafts["records"])
    tally = ", ".join(f"{code} {counts[code]}" for code in BRANCH_CODES if counts[code])
    print(
        f"Extracted drafts for {len(drafts['records'])} slash sheets "
        f"({pending} need manual review) into {args.output}"
    )
    print(f"Branches: {tally}")
    print(f"{supplement_count} branches came from the supplement index; {unnamed_count} titles name no service")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
