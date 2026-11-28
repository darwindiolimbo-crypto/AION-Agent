"""Centralized AION timekeeping.

Store timestamps in UTC. Convert to Asia/Manila only for schedules and display.
Termux and some minimal Python installs omit the IANA timezone database. The
Philippines currently uses UTC+08:00 year-round, so a fixed-offset fallback
keeps AION's Manila clock usable when zoneinfo data is unavailable.
"""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

UTC = timezone.utc
APP_TIMEZONE_NAME = "Asia/Manila"

try:
    APP_TIMEZONE = ZoneInfo(APP_TIMEZONE_NAME)
except ZoneInfoNotFoundError:
    APP_TIMEZONE = timezone(timedelta(hours=8), name=APP_TIMEZONE_NAME)


def utc_now():
    """Return an aware UTC timestamp for storage and cross-runner consistency."""
    return datetime.now(UTC)


def local_now():
    """Return current aware time in AION's configured operating timezone."""
    return utc_now().astimezone(APP_TIMEZONE)


def to_local(value):
    """Convert an aware datetime to AION's operating timezone."""
    if value.tzinfo is None:
        raise ValueError("Naive datetimes are not allowed; provide an aware datetime.")
    return value.astimezone(APP_TIMEZONE)


def next_production_date(now=None):
    """Return the next Manila calendar date for the evening production run."""
    current = to_local(now) if now is not None else local_now()
    return (current + timedelta(days=1)).date()


def iso_utc(value=None):
    """Format a timestamp as an ISO-8601 UTC string ending in Z."""
    current = value or utc_now()
    if current.tzinfo is None:
        raise ValueError("Naive datetimes are not allowed.")
    return current.astimezone(UTC).isoformat().replace("+00:00", "Z")
