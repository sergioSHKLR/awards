import unittest

from build_haskins_page_map import build_page_map, extract_page_headings


class HaskinsPageMapTests(unittest.TestCase):
    def test_extracts_only_numbered_guide_headings(self):
        text = (
            "A prose reference to MIL-DTL-11589/7 is not a heading.\n"
            "\f"
            "  MIL-DTL-11589/7 AIR MEDAL\n"
            "  MIL-DTL-11589-695 SPECIAL AWARD\n"
        )

        headings = extract_page_headings(text)

        self.assertEqual(headings[7], [{"page": 2, "title": "AIR MEDAL"}])
        self.assertEqual(headings[695], [{"page": 2, "title": "SPECIAL AWARD"}])

    def test_skips_general_spec_and_maps_award_by_slash_number(self):
        text = (
            "MIL-DTL-11589/1G revision note\n"
            "MIL-DTL-11589/2 GENERIC RIBBON REFERENCE\n"
            "\f"
            "MIL-DTL-11589/1 COMMENDATION MEDAL, U.S. AIR FORCE\n"
            "MIL-DTL-11589/2 AIR FORCE CROSS\n"
        )
        records = [
            {
                "document_id": "MIL-DTL-11589/1",
                "document_type": "general_specification",
                "official_title": "RIBBON, AWARDS, GENERAL SPECIFICATION FOR",
            },
            {
                "document_id": "MIL-DTL-11589/2",
                "document_type": "award",
                "official_title": "RIBBON, AIR FORCE CROSS",
            },
        ]

        result = build_page_map(text, records, 2)

        self.assertNotIn("MIL-DTL-11589/1", result["document_pages"])
        self.assertEqual(result["document_pages"]["MIL-DTL-11589/2"]["page"], 2)
        self.assertEqual(
            result["unresolved_documents"][0]["document_id"], "MIL-DTL-11589/1"
        )


if __name__ == "__main__":
    unittest.main()
