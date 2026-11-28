import unittest
from datetime import datetime, timedelta, timezone

from modules.time_config import (
    APP_TIMEZONE,
    APP_TIMEZONE_NAME,
    iso_utc,
    local_now,
    next_production_date,
    to_local,
)


class TimeConfigTests(unittest.TestCase):
    def test_operating_timezone_is_manila(self):
        self.assertEqual(APP_TIMEZONE_NAME, "Asia/Manila")
        self.assertEqual(local_now().utcoffset(), timedelta(hours=8))
        self.assertEqual(datetime(2026, 11, 29, 12, tzinfo=APP_TIMEZONE).utcoffset(), timedelta(hours=8))

    def test_utc_timestamp_converts_to_manila(self):
        value = datetime(2026, 11, 28, 20, 17, tzinfo=timezone.utc)
        self.assertEqual(to_local(value).strftime("%Y-%m-%d %H:%M"), "2026-11-29 04:17")

    def test_next_production_date_is_next_manila_day(self):
        value = datetime(2026, 11, 28, 12, 17, tzinfo=timezone.utc)
        self.assertEqual(str(next_production_date(value)), "2026-11-29")

    def test_iso_utc_uses_z_suffix(self):
        value = datetime(2026, 11, 28, 12, 17, tzinfo=timezone.utc)
        self.assertEqual(iso_utc(value), "2026-11-28T12:17:00Z")

    def test_naive_datetime_is_rejected(self):
        with self.assertRaises(ValueError):
            to_local(datetime(2026, 11, 28, 12, 17))


if __name__ == "__main__":
    unittest.main()
