import tempfile
import unittest
from pathlib import Path
from campaign_monitor import read_and_validate, calculate_metrics


class CampaignMonitorTests(unittest.TestCase):
    def test_sample_data_flags_invalid_and_duplicate_rows(self):
        sample = Path(__file__).parent / "data" / "sample_calls.csv"
        accepted, issues = read_and_validate(sample)
        self.assertEqual(len(accepted), 13)
        self.assertEqual(len(issues), 3)
        self.assertTrue(any("duplicate_call_id" in issue["issues"] for issue in issues))
        self.assertTrue(any("invalid_call_date" in issue["issues"] for issue in issues))
        self.assertTrue(any("invalid_status" in issue["issues"] for issue in issues))
        self.assertTrue(any("negative_duration" in issue["issues"] for issue in issues))

    def test_threshold_alerts_are_generated(self):
        rows = [
            {"call_id": "1", "campaign_id": "X", "call_date": "2026-12-15",
             "phone": "9000000001", "status": "failed", "duration_sec": 0},
            {"call_id": "2", "campaign_id": "X", "call_date": "2026-12-15",
             "phone": "9000000002", "status": "no_answer", "duration_sec": 0},
        ]
        metrics = calculate_metrics(rows, connectivity_min=50, failure_max=20)
        self.assertEqual(metrics[0]["total_calls"], 2)
        self.assertEqual(metrics[0]["connectivity_pct"], 0.0)
        self.assertIn("connectivity_below_50_percent", metrics[0]["alert"])
        self.assertIn("failure_rate_above_20_percent", metrics[0]["alert"])


if __name__ == "__main__":
    unittest.main()
