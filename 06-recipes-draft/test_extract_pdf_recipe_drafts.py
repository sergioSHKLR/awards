import unittest
from fractions import Fraction

from extract_pdf_recipe_drafts import (
    PATTERN_CATEGORIES,
    apply_drawing_overrides,
    apply_sheet_interpretations,
    attach_diagonal_layout,
    attach_horizontal_layout,
    attach_skip_end_layout,
    attach_star_layout,
    expand_rainbow_bands,
    extract_recipe_sections,
    parse_width_fraction,
    resolve_branches,
    sheet_title,
)


class ExtractRecipeSectionsTests(unittest.TestCase):
    def test_pattern_categories_are_multilabel_taxonomy(self):
        self.assertEqual(
            PATTERN_CATEGORIES,
            (
                "vertical_stripes",
                "horizontal_stripes",
                "diagonals",
                "symmetric",
                "asymmetric",
                "other",
            ),
        )

    def test_extracts_streamer_and_guidon_streamer_variants(self):
        text = """
COLOR PATTERN: STREAMER SIZE FINISH: MOIRÉ
TOTAL WIDTH WIDTH OF STRIPES FUNCTION COLOR & CABLE NUMBER
2-3/4” 1/32 0.8mm Edge & Binder White HA 67101
COLOR PATTERN: GUIDON STREAMER SIZE FINISH: MOIRÉ
TOTAL WIDTH WIDTH OF STRIPES FUNCTION COLOR & CABLE NUMBER
4” 1/32 0.8mm Edge & Binder White HA 67101
"""

        sections = extract_recipe_sections(text)

        self.assertEqual(
            [section["variant"] for section in sections],
            ["streamer", "guidon_streamer"],
        )

    def test_extracts_regular_and_miniature_stripes(self):
        text = """
COLOR PATTERN: REGULAR SIZE FINISH: MOIRÉ
TOTAL WIDTH WIDTH OF STRIPES FUNCTION COLOR & CABLE NUMBER
1-3/8” 1/32 0.8mm Edge & Binder Old Gold HE 67105
9/32 7.1mm Ground Old Gold HE 67105
COLOR PATTERN: MINIATURE SIZE FINISH: MOIRÉ
TOTAL WIDTH WIDTH OF STRIPES FUNCTION COLOR & CABLE NUMBER
11/16” 1/32 0.8mm Edge & Binder Old Gold HE 67105
"""

        sections = extract_recipe_sections(text)

        self.assertEqual([section["variant"] for section in sections], ["regular", "miniature"])
        self.assertEqual(sections[0]["finish"], "MOIRÉ")
        self.assertEqual(sections[0]["rows"][0]["width_raw"], "1/32")
        self.assertEqual(sections[0]["rows"][0]["width_mm"], "0.8")
        self.assertEqual(sections[0]["rows"][0]["function"], "Edge & Binder")
        self.assertEqual(sections[0]["rows"][0]["color_name"], "Old Gold")
        self.assertEqual(sections[0]["rows"][0]["cable_number"], "67105")

    def test_preserves_stars_as_device_rows_without_inventing_width(self):
        text = """
COLOR PATTERN SIZE: Regular (1/) FINISH: Moiré
1-3/8” 1-5/16 33.4 mm Ground Bluebird HR 67117
Stars White HA 67101
"""

        sections = extract_recipe_sections(text)

        self.assertEqual(sections[0]["rows"][0]["width_raw"], "1-5/16")
        self.assertEqual(sections[0]["rows"][1]["type"], "device")
        self.assertIsNone(sections[0]["rows"][1]["width_raw"])
        self.assertEqual(sections[0]["rows"][1]["color_name"], "White")

    def test_keeps_warp_end_measurements_out_of_stripe_width_field(self):
        text = """
COLOR PATTERN FINISH: Plain
TOTAL NUMBER OF ENDS FUNCTION COLOR & CABLE NUMBER
Regular 3 1 Ground Grotto Blue HBP 67165
Miniature 2 2 Ground Grotto Blue HBP 67165
"""

        sections = extract_recipe_sections(text)

        self.assertEqual([section["variant"] for section in sections], ["regular", "miniature"])
        self.assertEqual(sections[0]["measurement_type"], "warp_ends")
        self.assertIsNone(sections[0]["rows"][0]["width_raw"])
        self.assertEqual(sections[0]["rows"][0]["measurements_raw"], "Regular 3 1")
        self.assertEqual(sections[1]["rows"][0]["measurements_raw"], "Miniature 2 2")

    def test_returns_no_sections_when_pdf_has_no_recipe_table(self):
        self.assertEqual(extract_recipe_sections("No ribbon recipe here."), [])


class BranchIdentificationTests(unittest.TestCase):
    def test_specific_service_beats_a_shorter_one(self):
        cases = {
            "RIBBON, GOOD CONDUCT MEDAL, U.S. COAST GUARD RESERVE": (["uscgr"], "title"),
            "RIBBON, U.S. COAST GUARD SEA SERVICE": (["uscg"], "title"),
            "RIBBON, SELECTED MARINE CORPS RESERVE MEDAL": (["usmcr"], "title"),
            "RIBBON, U.S. MARINE CORPS RESERVE": (["usmcr"], "title"),
            "RIBBON, U.S. ARMY RESERVE COMPONENTS ACHIEVEMENT MEDAL": (["usar", "arng"], "title"),
            "RIBBON, ARMY RESERVE COMPONENT, OVERSEAS TRAINING": (["usar", "arng"], "title"),
            "RIBBON, NAVAL RESERVE SEA SERVICE": (["usnr"], "title"),
            "RIBBON, AIR RESERVE FORCES MERITORIOUS SERVICE MEDAL": (["usafr"], "title"),
            "RIBBON, COMMENDATION MEDAL, U.S. NAVY AND U.S. MARINE CORPS": (["usn", "usmc"], "title"),
            "RIBBON, NAVY AND MARINE CORPS OVERSEAS SERVICE": (["usn", "usmc"], "title"),
            "RIBBON, NAVY FLEET MARINE FORCE SERVICE": (["usn"], "title"),
            "RIBBON, AIR AND SPACE ACHIEVEMENT MEDAL, DEPARTMENT OF THE AIR FORCE": (["usaf", "ussf"], "title"),
            "RIBBON, AIR AND SPACE COMMENDATION MEDAL, DEPARMENT OF THE AIR FORCE": (["usaf", "ussf"], "title"),
            "RIBBON, AIR AND SPACE CAMPAIGN MEDAL, U.S. AIR FORCE": (["usaf"], "title"),
            "RIBBON, COMBAT INSTRUCTOR, USMC": (["usmc"], "title"),
            "RIBBON, NAVY CROSS": (["usn"], "title"),
            "RIBBON, ARMY OF OCCUPATION MEDAL": (["usa"], "title"),
            "RIBBON, JOINT SERVICE COMMENDATION MEDAL": (["dod"], "title"),
            "RIBBON, COMBAT AND EXPERT INFANTRY": (["usa"], "title"),
            "RIBBON, SOLDIER'S MEDAL": (["usa"], "title"),
        }
        for title, expected in cases.items():
            with self.subTest(title=title):
                self.assertEqual(resolve_branches(title), expected)

    def test_approval_boilerplate_and_color_names_do_not_set_the_branch(self):
        text = """
DETAIL SPECIFICATION SHEET
RIBBON, AIR MEDAL
This specification is approved for use by all
Departments and Agencies of the Department of Defense
COLOR PATTERN: REGULAR SIZE FINISH: MOIRÉ
Ground Air Force Yellow HC 67103
Ground Navy Blue #1 HCD 67179
"""
        title = sheet_title(text)
        self.assertEqual(title, "RIBBON, AIR MEDAL")
        self.assertEqual(resolve_branches(title), (["all"], "none"))

    def test_wrapped_department_line_stays_with_the_title(self):
        text = """
DETAIL SPECIFICATION SHEET
RIBBON, JOINT MERITORIOUS UNIT AWARD,
DEPARTMENT OF DEFENSE
This specification is approved for use by all
Departments and Agencies of the Department of Defense.
"""
        self.assertEqual(
            sheet_title(text),
            "RIBBON, JOINT MERITORIOUS UNIT AWARD, DEPARTMENT OF DEFENSE",
        )
        self.assertEqual(resolve_branches(sheet_title(text)), (["dod"], "title"))

    def test_supplement_fills_only_a_title_that_names_no_service(self):
        self.assertEqual(
            resolve_branches("RIBBON, COMBAT ACTION", "Ribbon, Combat Action, Navy"),
            (["usn"], "supplement"),
        )
        self.assertEqual(
            resolve_branches(
                "RIBBON, COMMENDATION MEDAL, U.S. NAVY AND U.S. MARINE CORPS",
                "Ribbon, Commendation Medal, Navy",
            ),
            (["usn", "usmc"], "title"),
        )
        self.assertEqual(
            resolve_branches("RIBBON, BRONZE STAR", "Ribbon, Bronze Star"),
            (["all"], "none"),
        )

    def test_inch_marked_total_and_a_note_are_not_stripe_rows(self):
        text = """
COLOR PATTERN: REGULAR SIZE FINISH: MOIRÉ
TOTAL WIDTH WIDTH OF STRIPES FUNCTION COLOR & CABLE NUMBER
1/32 0.8mm Edge & Binder Navy Blue #1 HCD 67179
1-3/8” Ground Cardinal Red HBE 67155
*NOTE: 1/8 inch (3.2mm) White HA 67101 center stripe is triparted.
"""
        rows = extract_recipe_sections(text)[0]["rows"]
        self.assertEqual([row["color_name"] for row in rows], ["Navy Blue #1", "Cardinal Red"])
        self.assertIsNone(rows[1]["width_raw"])

    def test_a_comma_decimal_millimeter_stays_with_the_fraction_width(self):
        text = """
COLOR PATTERN: SIZE: Regular FINISH: Moiré
1-3/8 1/32 0.8 mm Edge & Binder Oriental Blue HBW 67172
(35.0mm) 1/16 1,6 mm Ground Navy Blue HCD 67179 67101
"""
        row = extract_recipe_sections(text)[0]["rows"][1]
        self.assertEqual(row["width_raw"], "1/16")
        self.assertEqual(row["width_mm"], "1.6")
        self.assertEqual(row["cable_number"], "67179")
        self.assertIn("1,6 mm", row["source_text"])

    def test_a_stripe_width_may_carry_an_inch_mark_when_millimeters_follow(self):
        text = """
COLOR PATTERN: MINIATURE FINISH: MOIRÉ
TOTAL WIDTH WIDTH OF STRIPES FUNCTION COLOR & CABLE NUMBER
11/16” 1/32” 0.8mm Edge & Binder Oriental Blue HBW 67172
1/8” 3.2mm Ground Oriental Blue HBW 67172
"""
        rows = extract_recipe_sections(text)[0]["rows"]
        self.assertEqual([row["width_raw"] for row in rows], ["1/32", "1/8"])

    def test_prose_that_mentions_a_stripe_is_not_a_recipe_row(self):
        text = """
COLOR PATTERN: REGULAR SIZE FINISH: MOIRÉ
1/32 0.8mm Edge & Binder Brittany Blue HT 67119
Blue HS 67118 stripe. Size of White HA 67101 skip end shall be 800denier.
"""
        rows = extract_recipe_sections(text)[0]["rows"]
        self.assertEqual([row["cable_number"] for row in rows], ["67119"])

    def test_triparted_center_splits_the_starred_width_into_three(self):
        text = """
COLOR PATTERN: REGULAR SIZE FINISH: MOIRÉ
TOTAL WIDTH WIDTH OF STRIPES FUNCTION COLOR & CABLE NUMBER
1/4 6.4mm Ground Yellow HH 67108
Ground Old Glory Blue HCC 67178
1-3/8” 1/8* 3.2mm Ground White HA 67101
Ground Scarlet HL 67111
1/4 6.4mm Ground Yellow HH 67108
* TRIPARTED
"""
        rows = extract_recipe_sections(text)[0]["rows"]
        self.assertEqual([row["width_raw"] for row in rows], ["1/4", "1/24", "1/24", "1/24", "1/4"])
        self.assertEqual(
            [row["cable_number"] for row in rows],
            ["67108", "67178", "67101", "67111", "67108"],
        )

    def test_alternating_note_expands_the_starred_group(self):
        text = """
COLOR PATTERN: REGULAR SIZE FINISH: MOIRÉ
TOTAL WIDTH WIDTH OF STRIPES FUNCTION COLOR & CABLE NUMBER
1/32 0.8mm Edge & Binder Ultramarine Blue HS 67118
1-3/8” 5/8* 16.0mm Ground White HA 67101
Ground Old Glory Red HBF 67156
1/32 0.8mm Edge & Binder Ultramarine Blue HS 67118
*NOTE: Seven (7) White HA 67101 stripes alternating with six (6) Old Glory Red HBF 67156 stripes, all of
equal width, beginning and ending with White HA 67101.
"""
        rows = extract_recipe_sections(text)[0]["rows"]
        center = rows[1:-1]
        self.assertEqual(len(center), 13)
        self.assertEqual(center[0]["width_raw"], "5/104")
        self.assertEqual([row["cable_number"] for row in center[:4]], ["67101", "67156", "67101", "67156"])
        self.assertEqual(center[-1]["cable_number"], "67101")

    def test_one_blank_stripe_copies_the_matching_stripe_on_the_other_side(self):
        text = """
COLOR PATTERN: REGULAR SIZE FINISH: MOIRÉ
TOTAL WIDTH WIDTH OF STRIPES FUNCTION COLOR & CABLE NUMBER
1/16 1.6mm Edge & Binder Navy Blue #1 HCD 67179
3/8 9.5mm Ground Navy Blue #1 HCD 67179
1-3/8” 1/2 12.7mm Ground Scarlet HL 67111
Ground Navy Blue #1 HCD 67179
1/16 1.6mm Edge & Binder Navy Blue #1 HCD 67179
"""
        rows = extract_recipe_sections(text)[0]["rows"]
        self.assertEqual([row["width_raw"] for row in rows], ["1/16", "3/8", "1/2", "3/8", "1/16"])

    def test_functionless_center_lines_split_the_starred_width(self):
        text = """
COLOR PATTERN: REGULAR SIZE FINISH: MOIRÉ
TOTAL WIDTH WIDTH OF STRIPES FUNCTION COLOR & CABLE NUMBER
1/4 6.4mm Ground Yellow HH 67108
1-3/8” Old Glory Blue HCC 67178
1/8* 3.2mm Ground White HA 67101
(35.0mm) Scarlet HL 67111
1/4 6.4mm Ground Yellow HH 67108
*NOTE: 1/8 inch (3.2mm) width Center Stripe shall be triparted.
"""
        rows = extract_recipe_sections(text)[0]["rows"]
        self.assertEqual([row["width_raw"] for row in rows], ["1/4", "1/24", "1/24", "1/24", "1/4"])
        self.assertEqual(
            [row["cable_number"] for row in rows],
            ["67108", "67178", "67101", "67111", "67108"],
        )
        self.assertTrue(all("provisional" not in row for row in rows))

    def test_one_functionless_row_takes_the_gap_when_it_matches_a_neighbor(self):
        text = """
COLOR PATTERN: REGULAR SIZE FINISH: MOIRÉ
TOTAL WIDTH WIDTH OF STRIPES FUNCTION COLOR & CABLE NUMBER
5/32 4.0mm Ground Green HAD 67129
7/16 11.1mm Ground Bluebird HR 67117
1-3/8” 1/16 1.6mm Ground Ultramarine HS 67118
White HA 67101
1/16 1.6mm Ground Scarlet HL 67111
7/16 11.1mm Ground Bluebird HR 67117
5/32 4.0mm Ground Green HAD 67129
"""
        rows = extract_recipe_sections(text)[0]["rows"]
        self.assertEqual(
            [row["width_raw"] for row in rows],
            ["5/32", "7/16", "1/16", "1/16", "1/16", "7/16", "5/32"],
        )
        self.assertEqual(rows[3]["cable_number"], "67101")
        self.assertEqual(rows[3]["color_name"], "White")

    def test_a_functionless_color_line_without_a_width_is_dropped(self):
        text = """
COLOR PATTERN: REGULAR SIZE FINISH: MOIRÉ
1/16 1.6mm Ground Green HAD 67129
Old Glory Blue HCC 67178
1/16 1.6mm Ground Green HAD 67129
"""
        rows = extract_recipe_sections(text)[0]["rows"]
        self.assertEqual([row["cable_number"] for row in rows], ["67129", "67129"])

    def test_star_note_records_layout_without_a_width(self):
        text = """
COLOR PATTERN: REGULAR SIZE FINISH: MOIRÉ
The 1-3/8 inch regular bar ribbon shall be woven with 5 stars in a group.
The groups shall be apart and the individual stars measure 7/64 inch in diameter.
The stars form a letter "M" and 2 rays of each star point downward.
The center star shall be centered on the ribbon width.
1-5/16 33.4mm Ground Bluebird HR 67117
Stars White HA 67101
"""
        sections = extract_recipe_sections(text)
        attach_star_layout(sections, text)
        device = sections[0]["rows"][1]
        self.assertEqual(device["type"], "device")
        self.assertIsNone(device["width_raw"])
        self.assertEqual(device["device_layout"]["count"], 5)
        self.assertEqual(device["device_layout"]["arrangement"], "m")
        self.assertEqual(device["device_layout"]["diameter_raw"], "7/64")
        self.assertEqual(device["device_layout"]["point"], "up")
        self.assertNotIn("width", device["device_layout"])

    def test_diagonal_weave_keeps_the_two_widths_and_records_the_angle(self):
        text = """
COLOR PATTERN, REGULAR SIZE FINISH: PLAIN
TOTAL WIDTH WIDTH OF STRIPES FUNCTION COLOR & CABLE NUMBER
1-3/8” 1/8 3.2mm Ground Scarlet HL 67111
1/16 1.6mm Ground Air Force Yellow HC 67103
1. REGULAR SIZE RIBBON: The 1-3/8 inch regular size ribbon shall be woven at a 50
degree angle from horizon from upper right to bottom left with 1/8 inch diagonal scarlet stripes
with alternating 1/16 inch diagonal yellow stripes as illustrated below. The yellow diagonal
stripes shall end 1/32 inch from each outer edge.
COLOR PATTERN, MINIATURE SIZE FINISH: PLAIN
TOTAL WIDTH WIDTH OF STRIPES FUNCTION COLOR & CABLE NUMBER
11/16 1/8 3.2mm Ground Scarlet HL 67111
1/32 0.8mm Ground Air Force Yellow HC 67103
2. MINIATURE SIZE RIBBON: The 11/16 inch miniature ribbon shall be woven at a 50
degree from horizon upper right to bottom left with 1/8 inch diagonal scarlet stripes with
alternating 1/32 inch diagonal yellow stripes as illustrated below. The yellow diagonal stripes
end 1/32 inch from each out edge.
"""
        sections = extract_recipe_sections(text)
        attach_diagonal_layout(sections, text)
        regular, miniature = sections
        self.assertEqual([row["width_raw"] for row in regular["rows"]], ["1/8", "1/16"])
        self.assertEqual(regular["stripe_layout"]["angle_degrees"], 50)
        self.assertEqual(regular["stripe_layout"]["from"], "upper right")
        self.assertEqual(regular["stripe_layout"]["to"], "bottom left")
        self.assertEqual(regular["stripe_layout"]["edge_inset_raw"], "1/32")
        self.assertEqual(regular["stripe_layout"]["band_cable"], "67103")
        self.assertEqual(miniature["stripe_layout"]["band_cable"], "67103")
        self.assertEqual([row["width_raw"] for row in miniature["rows"]], ["1/8", "1/32"])

    def test_a_vertical_recipe_does_not_become_diagonal(self):
        text = """
COLOR PATTERN: REGULAR SIZE FINISH: MOIRÉ
1/16 1.6mm Edge & Binder Green HAD 67129
1/8 3.2mm Ground Scarlet HL 67111
"""
        sections = extract_recipe_sections(text)
        attach_diagonal_layout(sections, text)
        self.assertNotIn("stripe_layout", sections[0])

    def test_horizontal_mount_keeps_the_widths_and_names_the_gold_stripe(self):
        text = """
COLOR PATTERN: REGULAR SIZE FINISH: MOIRE
TOTAL WIDTH WIDTH OF STRIPES FUNCTION COLOR & CABLE NUMBER
1-1/4" 1/32 0.8 mm Edge & Binder Cobalt Blue HW 67122
1/2 12.7 mm Ground Cobalt Blue HW 67122 Old Gold
3/16 4.8 mm Ground Old Gold HE 67105
1/2 12.7 mm Ground Apple Red HBC 67153
1/32 0.8 mm Edge & Binder Apple Red HBC 67153
COLOR PATTERN: STREAMER SIZE FINISH: MOIRE
2-3/4" 1/32 0.8 mm Edge & Binder Cobalt Blue HW 67122
21/32 16.7 mm Ground Cobalt Blue HW 67122 Old Gold
1-3/8 35.0 mm Ground Old Gold HE 67105
21/32 16.7 mm Ground Apple Red HBC 67153
1/32 0.8 mm Edge & Binder Apple Red HBC 67153
2: Ribbon tobe mounted on the ribbon bar with the gold stripein the horizontal position.
"""
        sections = extract_recipe_sections(text)
        attach_horizontal_layout(sections, text)
        regular, streamer = sections
        self.assertEqual(
            [row["width_raw"] for row in regular["rows"]],
            ["1/32", "1/2", "3/16", "1/2", "1/32"],
        )
        self.assertEqual(regular["rows"][1]["trailing_text"], "Old Gold")
        self.assertEqual(regular["rows"][2]["color_name"], "Old Gold")
        self.assertEqual(regular["stripe_layout"], {"kind": "horizontal", "named_stripe": "gold"})
        self.assertEqual(
            [row["width_raw"] for row in streamer["rows"]],
            ["1/32", "21/32", "1-3/8", "21/32", "1/32"],
        )
        self.assertEqual(streamer["stripe_layout"]["kind"], "horizontal")
        letterspaced = text.replace(
            "2: Ribbon tobe mounted on the ribbon bar with the gold stripein the horizontal position.",
            "2: Ribbon to be mounted on t h e r i b b o n bar with the gold stripe in the horizontal position.",
        )
        again = extract_recipe_sections(letterspaced)
        attach_horizontal_layout(again, letterspaced)
        self.assertEqual(again[0]["stripe_layout"]["named_stripe"], "gold")

    def test_a_vertical_recipe_does_not_become_horizontal(self):
        text = """
COLOR PATTERN: REGULAR SIZE FINISH: MOIRE
1/16 1.6mm Edge & Binder Green HAD 67129
1/8 3.2mm Ground Scarlet HL 67111
Ribbon shall be cut in 1-3/8 inch strips and mounted horizontally on the ribbon bar.
The Old Glory Red stripe shall be centered and aligned straight in the horizontal position.
"""
        sections = extract_recipe_sections(text)
        attach_horizontal_layout(sections, text)
        self.assertNotIn("stripe_layout", sections[0])

    def test_three_skip_ends_record_nine_centered_dots(self):
        text = """
The 7/16 inch Ultramarine Blue HS 67118 center stripe contains three extra White HA 67101 skip ends
weaving over 4 picks and under4 picks, all starting on the same pick and all within the center Ultramarine
Blue HS 67118 stripe.
7/64 inch (2.8 mm) Ultramarine Blue HS 67118
1 Skip end White HA 67101
7/64 inch (2.8 mm) Ultramarine Blue HS 67118
1 Skip end White HA 67101
7/64 inch (2.8 mm) Ultramarine Blue HS 67118
1 Skip end White HA 67101
7/64 inch (2.8 mm) Ultramarine Blue HS 67118
"""
        sections = [{
            "rows": [
                {"type": "stripe", "width_raw": "1/16", "cable_number": "67101", "color_name": "White"},
                {"type": "stripe", "width_raw": "7/16", "cable_number": "67118", "color_name": "Ultramarine Blue"},
                {"type": "stripe", "width_raw": "1/8", "cable_number": "67118", "color_name": "Ultramarine Blue"},
            ]
        }]
        attach_skip_end_layout(sections, text)
        self.assertNotIn("skip_ends", sections[0]["rows"][0])
        self.assertNotIn("skip_ends", sections[0]["rows"][2])
        self.assertEqual(sections[0]["rows"][1]["skip_ends"], {
            "count": 3,
            "cable_number": "67101",
            "over_picks": 4,
            "under_picks": 4,
            "band_width_raw": "7/64",
            "bar_rows": 3,
        })
        self.assertEqual(sections[0]["rows"][1]["width_raw"], "7/16")

    def test_a_misprinted_closing_edge_copies_the_opening_edge_when_the_bar_becomes_a_mirror(self):
        text = """
COLOR PATTERN: SIZE: Regular FINISH: Moiré
1/32 0.8mm Edge & Binder Grotto Blue HBP 67165
3/32 2.4mm Ground Grotto Blue HBP 67165
1/16 1.6mm Ground Golden Yellow HD 67104
5/16 7.9mm Ground Navy Blue # 1 HCD 67179
1-3/8” 1/16 1.6mm Ground Golden Yellow HD 67104 White HA
(35.0mm) 1/4 6.4mm Ground Scarlet HL 67111 67101
1/16 1.6mm Ground Golden Yellow HD 67104
5/16 7.9mm Ground Navy Blue # 1 HCD 67179
1/16 1.6mm Ground Golden Yellow HD 67104
3/32 2.4mm Ground Grotto Blue HBP 67165
11/32 8.7mm Edge & Binder Grotto Blue HBP 67165
"""
        rows = extract_recipe_sections(text)[0]["rows"]
        self.assertEqual(
            [row["width_raw"] for row in rows],
            ["1/32", "3/32", "1/16", "5/16", "1/16", "1/4", "1/16", "5/16", "1/16", "3/32", "1/32"],
        )
        self.assertEqual(rows[-1]["width_mm"], "0.8")
        self.assertEqual(rows[0]["width_raw"], "1/32")
        self.assertEqual(rows[5]["width_raw"], "1/4")
        self.assertIn("11/32", rows[-1]["source_text"])
        self.assertIn("opening edge", rows[-1]["source_text"])

    def test_a_wider_closing_edge_stays_when_the_corrected_bar_is_not_a_mirror(self):
        text = """
COLOR PATTERN: SIZE: Regular FINISH: Moiré
1/32 0.8mm Edge & Binder Grotto Blue HBP 67165
1 25.4mm Ground Scarlet HL 67111
1-3/8” 1/4 6.4mm Ground Golden Yellow HD 67104
1/16 1.6mm Ground Navy Blue # 1 HCD 67179
11/32 8.7mm Edge & Binder Grotto Blue HBP 67165
"""
        rows = extract_recipe_sections(text)[0]["rows"]
        self.assertEqual(rows[-1]["width_raw"], "11/32")
        self.assertEqual(rows[-1]["width_mm"], "8.7")

    def test_a_closing_edge_that_already_fits_the_total_keeps_its_printed_width(self):
        text = """
COLOR PATTERN: SIZE: Regular FINISH: Moiré
1/32 0.8mm Edge & Binder Grotto Blue HBP 67165
1/2 12.7mm Ground Scarlet HL 67111
1-3/8” 7/16 11.1mm Ground Golden Yellow HD 67104
1/4 6.4mm Ground Navy Blue # 1 HCD 67179
5/32 4.0mm Edge & Binder Grotto Blue HBP 67165
"""
        rows = extract_recipe_sections(text)[0]["rows"]
        self.assertEqual([row["width_raw"] for row in rows], ["1/32", "1/2", "7/16", "1/4", "5/32"])

    def test_rainbow_bands_use_five_colors_and_reverse_until_the_white_stripe(self):
        text = """
COLOR PATTERN: REGULAR SIZE FINISH: MOIRÉ
TOTAL WIDTH WIDTH OF STRIPES FUNCTION COLOR & CABLE NUMBER
3/8 9.5mm Rainbow Pattern
1/32 0.8mm Ground White HA 67101
9/16 14.3mm Ground Old Glory Red HBF 67156
1/32 0.8mm Ground White HA 67101
3/8 9.5mm reverse rainbow
"""
        sections = extract_recipe_sections(text)
        self.assertTrue(expand_rainbow_bands(sections))
        rows = sections[0]["rows"]
        sequence = [
            "Purple",
            "Imperial Blue",
            "Emerald",
            "Yellow",
            "Old Glory Red",
            "Yellow",
            "Emerald",
            "Imperial Blue",
            "Purple",
        ]
        self.assertEqual([row["color_name"] for row in rows[:9]], sequence)
        self.assertEqual([row["color_name"] for row in rows[-9:]], sequence)
        self.assertEqual(rows[0]["function"], "Edge & Binder")
        self.assertEqual(rows[8]["function"], "Ground")
        self.assertEqual(rows[9]["cable_number"], "67101")
        self.assertEqual(rows[10]["width_raw"], "9/16")
        self.assertEqual(rows[10]["cable_number"], "67156")
        self.assertEqual(rows[-1]["function"], "Edge & Binder")
        self.assertEqual(rows[0]["width_raw"], "1/24")
        self.assertEqual(
            sum(parse_width_fraction(row["width_raw"]) for row in rows),
            Fraction(11, 8),
        )
        self.assertFalse(any("ends of the" in (row.get("source_text") or "") for row in rows))

    def test_antarctica_svg_interpretation_replaces_warp_ends(self):
        sections = apply_sheet_interpretations(
            "MIL-DTL-11589/11",
            [{"variant": "regular", "finish": "Plain", "measurement_type": "warp_ends", "rows": []}],
        )
        self.assertEqual([section["variant"] for section in sections], ["regular", "miniature"])
        regular = sections[0]["rows"]
        cables = [row["cable_number"] for row in regular]
        self.assertEqual(
            cables,
            [
                "67138",
                "67162",
                "67119",
                "67168",
                "67164",
                "67101",
                "67164",
                "67168",
                "67119",
                "67162",
                "67138",
            ],
        )
        self.assertEqual(cables, list(reversed(cables)))
        self.assertEqual(sum(parse_width_fraction(row["width_raw"]) for row in regular), Fraction(11, 8))
        self.assertEqual(regular[0]["width_raw"], "5/32")
        self.assertEqual(regular[5]["color_name"], "White")
        miniature = sections[1]["rows"]
        self.assertEqual(sum(parse_width_fraction(row["width_raw"]) for row in miniature), Fraction(11, 16))
        self.assertEqual(miniature[0]["width_raw"], "5/64")
        other = [{"variant": "regular", "rows": [{"width_raw": "1/32"}]}]
        self.assertIs(apply_sheet_interpretations("MIL-DTL-11589/324", other), other)

    def test_pow_regular_joins_split_cables_and_keeps_the_miniature(self):
        sections = [
            {
                "variant": "regular",
                "measurement_type": "stripe_width",
                "rows": [{"cable_number": "16717", "width_raw": "1/16", "color_name": "Old Glory Blue"}],
            },
            {
                "variant": "miniature",
                "rows": [{"cable_number": "67178", "width_raw": "1/32"}],
            },
        ]
        result = apply_sheet_interpretations("MIL-DTL-11589/319", sections)
        regular = result[0]["rows"]
        self.assertEqual(
            [row["cable_number"] for row in regular],
            ["67156", "67156", "67101", "67178", "67101", "67138", "67101", "67178", "67101", "67156", "67156"],
        )
        self.assertEqual(
            [row["width_raw"] for row in regular],
            ["1/32", "1/32", "3/32", "1/16", "1/8", "11/16", "1/8", "1/16", "3/32", "1/32", "1/32"],
        )
        self.assertEqual(sum(parse_width_fraction(row["width_raw"]) for row in regular), Fraction(11, 8))
        self.assertEqual(regular[0]["function"], "Edge & Binder")
        self.assertEqual(regular[5]["color_name"], "Black")
        self.assertIn("16717", regular[3]["source_text"])
        self.assertNotIn("16717", regular[7]["source_text"])
        self.assertEqual(result[1]["rows"][0]["cable_number"], "67178")
        self.assertEqual(result[1]["rows"][0]["width_raw"], "1/32")

    def test_coast_guard_good_conduct_uses_the_regular_medal_svg(self):
        sections = apply_sheet_interpretations(
            "MIL-DTL-11589/91",
            [{
                "variant": "regular",
                "finish": "PLAIN",
                "rows": [{"cable_number": "67118", "width_raw": "15/32", "color_name": "Scarlet"}],
            }],
        )
        self.assertEqual([section["variant"] for section in sections], ["regular", "miniature"])
        regular = sections[0]["rows"]
        self.assertEqual([row["cable_number"] for row in regular], ["67157", "67101", "67157"])
        self.assertEqual([row["width_raw"] for row in regular], ["19/32", "3/16", "19/32"])
        self.assertEqual([row["color_name"] for row in regular], ["Soldier Red", "White", "Soldier Red"])
        self.assertEqual(sum(parse_width_fraction(row["width_raw"]) for row in regular), Fraction(11, 8))
        self.assertIn("#6f263d", regular[0]["source_text"])
        self.assertIn("Reserve", regular[0]["source_text"])
        self.assertEqual(sections[0]["finish"], "PLAIN")
        miniature = sections[1]["rows"]
        self.assertEqual([row["width_raw"] for row in miniature], ["19/64", "3/32", "19/64"])
        self.assertEqual(sum(parse_width_fraction(row["width_raw"]) for row in miniature), Fraction(11, 16))

    def test_short_tour_drawing_stacks_four_white_floats(self):
        sections = [{
            "rows": [{
                "type": "stripe",
                "width_raw": "7/16",
                "cable_number": "67118",
                "skip_ends": {
                    "count": 3,
                    "cable_number": "67101",
                    "over_picks": 4,
                    "under_picks": 4,
                    "band_width_raw": "7/64",
                    "bar_rows": 3,
                },
            }]
        }]
        apply_drawing_overrides("MIL-DTL-11589/278", sections)
        self.assertEqual(sections[0]["rows"][0]["skip_ends"]["bar_rows"], 4)
        self.assertEqual(sections[0]["rows"][0]["skip_ends"]["count"], 3)

    def test_air_force_combat_action_drawing_uses_five_bands(self):
        sections = [{
            "variant": "regular",
            "stripe_layout": {
                "kind": "diagonal",
                "angle_degrees": 50,
                "band_cable": "67103",
                "edge_inset_raw": "1/32",
            },
        }]
        apply_drawing_overrides("MIL-DTL-11589/617", sections)
        self.assertEqual(sections[0]["stripe_layout"]["band_count"], 5)
        self.assertEqual(sections[0]["stripe_layout"]["angle_degrees"], 50)


if __name__ == "__main__":
    unittest.main()
