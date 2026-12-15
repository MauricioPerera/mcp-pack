"""Functional probes for the two official MCP reference servers."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo


def time_cases(call, legacy=False):
    city = "America/Mexico_City"

    def read(data, zone):
        value = datetime.fromisoformat(data["datetime"])
        if (data["timezone"] != zone or value.tzinfo is None or
                value.utcoffset() != value.astimezone(ZoneInfo(zone)).utcoffset()):
            raise ValueError(f"Wrong zone or offset: {data}")
        return value

    def relative(name, delta, **kwargs):
        start = datetime.now(timezone.utc)
        result = read(call(name, timezone=city, **kwargs), city)
        end = datetime.now(timezone.utc)
        if not start - timedelta(seconds=2) <= result + delta <= end + timedelta(seconds=2):
            raise ValueError(f"Wrong {name}: {result}")

    relative("get_current_time", timedelta())
    for source, clock, target in [("UTC", "12:00", "Asia/Tokyo"),
                                  ("Europe/Madrid", "18:30", city),
                                  ("America/New_York", "23:45", "Europe/London")]:
        start = datetime.now(ZoneInfo(source)).date()
        data = call("convert_time", source_timezone=source, time=clock, target_timezone=target)
        end = datetime.now(ZoneInfo(source)).date()
        src = read(data["source"], source)
        dst = read(data["target"], target)
        if (src.date() not in (start, end) or src.strftime("%H:%M:%S") != clock + ":00"
                or dst != src.astimezone(ZoneInfo(target))):
            raise ValueError(f"Wrong conversion: {data}")
    if not legacy:
        relative("get_time_ago", timedelta(minutes=150), hours_ago=2, minutes_ago=30)


def history(call, restart):
    records = "F" if restart else "ABCDE"
    for index, letter in enumerate(records, 1):
        data = call("sequentialthinking", thought="Registro " + letter, thoughtNumber=index,
                    totalThoughts=len(records), nextThoughtNeeded=index < len(records))
        if data["thoughtHistoryLength"] != index:
            raise ValueError(f"Unexpected history for {letter}: {data}")
