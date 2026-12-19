import unittest

from build_source_registry import RegistryError, extract_metadata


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


if __name__ == "__main__":
    unittest.main()
