import unittest

from barcode_service import build_label_ids


class LabelPrintingTests(unittest.TestCase):
    def test_builds_one_sequential_label_id_per_unit(self):
        self.assertEqual(
            build_label_ids("GO-Neckless0001", 5),
            [
                "GO-Neckless0001-001",
                "GO-Neckless0001-002",
                "GO-Neckless0001-003",
                "GO-Neckless0001-004",
                "GO-Neckless0001-005",
            ],
        )


if __name__ == "__main__":
    unittest.main()
