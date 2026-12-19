import unittest

from extract_pdf_recipe_drafts import PATTERN_CATEGORIES, extract_recipe_sections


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


if __name__ == "__main__":
    unittest.main()
