import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from analytics import diagnose_performance


class DiagnosePerformanceTests(unittest.TestCase):
    def test_identifies_low_ctr_and_retention(self):
        result = diagnose_performance([{
            "video": "Test documentary",
            "views": "80",
            "impressions": "1200",
            "impressionsClickThroughRate": "0.02",
            "averageViewPercentage": "22",
        }])

        diagnosis = result["diagnoses"][0]
        self.assertEqual(diagnosis["ctr_percent"], 2)
        self.assertTrue(any("click-through" in issue for issue in diagnosis["concerns"]))
        self.assertTrue(any("viewed percentage" in issue for issue in diagnosis["concerns"]))

    def test_does_not_claim_a_diagnosis_without_data(self):
        result = diagnose_performance([])
        self.assertEqual(result["status"], "insufficient_data")
        self.assertEqual(result["diagnoses"], [])


if __name__ == "__main__":
    unittest.main()
