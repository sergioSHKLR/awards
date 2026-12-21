import unittest

from build_haskins_local_crops import build_crop_jobs, crop_rectangle, parse_bbox_pages


class HaskinsLocalCropTests(unittest.TestCase):
    def test_crop_rectangle_uses_full_size_ribbon_dimensions(self):
        self.assertEqual(crop_rectangle(51.6), (175, 104, 198, 54))
        self.assertEqual(crop_rectangle(90.62), (175, 182, 198, 54))

    def test_build_jobs_uses_page_map_and_skips_general_specification(self):
        bbox = (
            '<html><body><page width="612.000000" height="792.000000">'
            '<word xMin="41" yMin="43" xMax="98" yMax="51.6">'
            "MIL-DTL-11589/2</word></page></body></html>"
        )
        records = [
            {
                "document_id": "MIL-DTL-11589/1",
                "document_type": "general_specification",
                "slash_sheet_number": "1",
            },
            {
                "document_id": "MIL-DTL-11589/2",
                "document_type": "award_specification",
                "slash_sheet_number": "2",
            },
        ]

        jobs = build_crop_jobs(
            records, {"MIL-DTL-11589/2": {"page": 1}}, parse_bbox_pages(bbox)
        )

        self.assertEqual(
            jobs,
            [
                {
                    "document_id": "MIL-DTL-11589/2",
                    "number": 2,
                    "page": 1,
                    "rectangle": (175, 104, 198, 54),
                }
            ],
        )

    def test_missing_heading_fails_instead_of_generating_misindexed_crop(self):
        bbox = (
            '<page width="612" height="792">'
            '<word xMin="1" yMin="1" xMax="2" yMax="2">OTHER TEXT</word>'
            "</page>"
        )
        records = [
            {
                "document_id": "MIL-DTL-11589/2",
                "document_type": "award_specification",
                "slash_sheet_number": "2",
            }
        ]

        with self.assertRaisesRegex(ValueError, "Expected one printed heading"):
            build_crop_jobs(
                records, {"MIL-DTL-11589/2": {"page": 1}}, parse_bbox_pages(bbox)
            )

    def test_hyphenated_printed_heading_matches_slash_document_id(self):
        bbox = (
            '<page width="612" height="792">'
            '<word yMax="51.6">MIL-DTL-11589-723</word>'
            "</page>"
        )
        records = [
            {
                "document_id": "MIL-DTL-11589/723",
                "document_type": "award_specification",
                "slash_sheet_number": "723",
            }
        ]

        jobs = build_crop_jobs(
            records, {"MIL-DTL-11589/723": {"page": 1}}, parse_bbox_pages(bbox)
        )

        self.assertEqual(
            jobs,
            [
                {
                    "document_id": "MIL-DTL-11589/723",
                    "number": 723,
                    "page": 1,
                    "rectangle": (175, 104, 198, 54),
                }
            ],
        )

    def test_duplicate_heading_uses_page_map_title_to_select_matching_row(self):
        bbox = (
            '<page width="612" height="792">'
            '<word yMax="10">MIL-DTL-11589/32</word>'
            '<word yMax="10">COAST</word><word yMax="10">GUARD</word>'
            '<word yMax="10">MEDAL</word><word yMax="10">(Prior</word>'
            '<word yMax="10">to</word><word yMax="10">1998</word>'
            '<word yMax="10">and</word><word yMax="10">after</word>'
            '<word yMax="10">2001)</word>'
            '<word yMax="20">MIL-DTL-11589/32</word>'
            '<word yMax="20">COAST</word><word yMax="20">GUARD</word>'
            '<word yMax="20">MEDAL</word><word yMax="20">(1998</word>'
            '<word yMax="20">to</word><word yMax="20">2001)</word>'
            "</page>"
        )
        records = [
            {
                "document_id": "MIL-DTL-11589/32",
                "document_type": "award_specification",
                "slash_sheet_number": "32",
            }
        ]

        jobs = build_crop_jobs(
            records,
            {
                "MIL-DTL-11589/32": {
                    "page": 1,
                    "guide_title": "COAST GUARD MEDAL (1998 to 2001)",
                }
            },
            parse_bbox_pages(bbox),
        )

        self.assertEqual(jobs[0]["rectangle"], (175, 41, 198, 54))


if __name__ == "__main__":
    unittest.main()
