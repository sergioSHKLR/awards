import unittest

from build_source_registry import RegistryError, extract_metadata, reflow_tracked_words


class ExtractMetadataTests(unittest.TestCase):
    def test_extracts_identity_revision_superseding_revision_and_title(self):
        text = """
            MIL-DTL-11589/196F
            SUPERSEDING
            MIL-DTL-11589/196E
            RIBBON, U.S. ARMY RESERVE COMPONENTS ACHIEVEMENT MEDAL
        """

        record = extract_metadata(text, "Achievement Medal.pdf")

        self.assertEqual(record["document_id"], "MIL-DTL-11589/196")
        self.assertEqual(record["document_type"], "award_specification")
        self.assertEqual(record["slash_sheet_number"], "196")
        self.assertEqual(record["designation"], "MIL-DTL-11589/196F")
        self.assertEqual(record["revision"], "F")
        self.assertEqual(record["supersedes"], "MIL-DTL-11589/196E")
        self.assertEqual(
            record["official_title"],
            "RIBBON, U.S. ARMY RESERVE COMPONENTS ACHIEVEMENT MEDAL",
        )

    def test_marks_general_specification_separately_from_awards(self):
        text = """
            MIL-DTL-11589/1
            RIBBON, AWARDS, GENERAL SPECIFICATION FOR
        """

        record = extract_metadata(text, "general.pdf")

        self.assertEqual(record["document_type"], "general_specification")

    def test_accepts_line_wrapped_designation_and_missing_revision(self):
        text = """
            MIL-DTL-11589/
            2
            RIBBON, AIR FORCE CROSS
        """

        record = extract_metadata(text, "Air Force Cross.pdf")

        self.assertEqual(record["document_id"], "MIL-DTL-11589/2")
        self.assertEqual(record["designation"], "MIL-DTL-11589/2")
        self.assertIsNone(record["revision"])

    def test_rejects_missing_designation(self):
        with self.assertRaisesRegex(RegistryError, "no MIL-DTL-11589"):
            extract_metadata("RIBBON, AIR FORCE CROSS", "bad.pdf")

    def test_rejects_missing_title(self):
        with self.assertRaisesRegex(RegistryError, "no ribbon title"):
            extract_metadata("MIL-DTL-11589/2H", "bad.pdf")

    def test_accepts_a_title_line_without_a_comma(self):
        text = """
            MIL-DTL-11589/125H
            SUPERSEDING
            MIL-DTL-11589/125G
            RIBBON PRESIDENTIAL UNIT CITATION U.S. NAVY
        """

        record = extract_metadata(text, "Presidential Unit Citation U.S. Navy.pdf")

        self.assertEqual(record["document_id"], "MIL-DTL-11589/125")
        self.assertEqual(record["revision"], "H")
        self.assertEqual(record["supersedes"], "MIL-DTL-11589/125G")
        self.assertEqual(
            record["official_title"],
            "RIBBON, PRESIDENTIAL UNIT CITATION U.S. NAVY",
        )

    def test_reflow_joins_tracked_fragments_and_keeps_word_spaces(self):
        words = [
            (0.0, 10.0, 8.0, "RI"),
            (10.5, 10.0, 30.0, "BBON"),
            (38.9, 10.0, 70.0, "PRESI"),
            (73.0, 10.0, 90.0, "DEN"),
            (92.7, 10.0, 100.0, "TI"),
            (102.0, 10.0, 112.0, "AL"),
            (116.4, 10.0, 124.0, "UNIT"),
            (127.8, 10.0, 140.0, "CI"),
            (200.0, 40.0, 214.0, "671"),
            (217.1, 40.0, 228.0, "22"),
            (248.0, 40.0, 270.0, "Old"),
            (274.8, 40.0, 296.0, "Gold"),
        ]

        text = reflow_tracked_words(words)

        self.assertEqual(
            text,
            "RIBBON PRESIDENTIAL UNIT CI\n67122 Old Gold",
        )


if __name__ == "__main__":
    unittest.main()
