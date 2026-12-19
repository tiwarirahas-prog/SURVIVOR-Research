"""Date guards and provenance for bounded research inputs."""

from dataclasses import dataclass
from datetime import UTC, datetime, time

from development_update import BOUNDARY


def utc(value):
    if value.utcoffset() is None:
        raise ValueError("Timestamp must carry a timezone")
    return value.astimezone(UTC)


def development_window(start, end):
    start, end = utc(start), utc(end)
    if not start < end <= datetime.combine(BOUNDARY, time.min, UTC):
        raise ValueError("Invalid or reserved half-open UTC window")
    return start, end


@dataclass(frozen=True)
class Provenance:
    source_url: str
    retrieved_utc: str
    checksum_url: str
    sha256: str
    point_in_time: str = "exchange event time; historical receipt unverified"
