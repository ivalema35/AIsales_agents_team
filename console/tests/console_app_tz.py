# -*- coding: utf-8 -*-
"""Test helper: the start of today in the console's own timezone (CONSOLE_TZ_OFFSET_MIN, default IST), as a UTC datetime."""
from datetime import datetime, timedelta, timezone
import os


def ist_midnight_utc():
    tz = timezone(timedelta(minutes=int(os.environ.get("CONSOLE_TZ_OFFSET_MIN", "330"))))
    return datetime.now(tz).replace(hour=0, minute=0, second=0, microsecond=0).astimezone(timezone.utc)
