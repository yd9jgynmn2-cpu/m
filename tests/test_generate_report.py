import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from scripts.generate_report import (
    build_report,
    load_opportunities,
    validate_opportunity,
)


class OpportunityTests(unittest.TestCase):
    def setUp(self):
        self.item = {
            "title": "مثال اختباري",
            "organization": "جهة اختبار",
            "description": "سجل للاختبار فقط",
            "category": "اختبار",
            "source_url": "https://example.com/opportunity",
            "verified_at": "2026-12-31",
        }

    def test_valid_record(self):
        self.assertEqual(validate_opportunity(self.item), [])

    def test_reject_http_url(self):
        item = dict(self.item, source_url="http://example.com")
        self.assertTrue(validate_opportunity(item))

    def test_reject_missing_field(self):
        item = dict(self.item)
        del item["organization"]
        self.assertTrue(validate_opportunity(item))

    def test_reject_invalid_or_future_date(self):
        future_date = (
            datetime.now(timezone.utc).date() + timedelta(days=1)
        ).isoformat()
        for value in ("yesterday", future_date):
            with self.subTest(verified_at=value):
                item = dict(self.item, verified_at=value)
                self.assertTrue(validate_opportunity(item))

    def test_report_rejects_invalid_data(self):
        with tempfile.TemporaryDirectory() as directory:
            data_path = Path(directory) / "opportunities.json"
            data_path.write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "opportunities": [
                            self.item,
                            {"title": "سجل ناقص"},
                            dict(self.item, verified_at="yesterday"),
                        ],
                    }
                ),
                encoding="utf-8",
            )
            valid, rejected = load_opportunities(data_path)

        report = build_report(
            valid,
            rejected,
            datetime(2027, 1, 1, tzinfo=timezone.utc),
        )
        self.assertEqual(valid, [self.item])
        self.assertEqual(len(rejected), 2)
        self.assertIn(self.item["title"], report)
        self.assertNotIn("سجل ناقص", report)
        self.assertIn("عدد السجلات المستبعدة: 2", report)
        self.assertIn("حدود التحقق", report)
        empty_report = build_report(
            [],
            [],
            datetime(2027, 1, 1, tzinfo=timezone.utc),
        )
        self.assertIn("لا توجد فرص موثقة", empty_report)


if __name__ == "__main__":
    unittest.main()
