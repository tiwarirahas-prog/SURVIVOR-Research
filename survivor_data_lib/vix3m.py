"""Bounded development-only VIX3M loader with a labeled SPY fallback."""
import csv
from dataclasses import dataclass
from datetime import date, timedelta
import hashlib
import io
import math
import statistics
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from development_update import BOUNDARY, ROOT

SPY = ROOT / "carry_development_2011_2026.csv"
SPY_SHA256 = "0a901b34b0a828f508fb87e776584aa59939562b0dc2ceda217878e32f6feea8"
ONE_DAY = timedelta(days=1)
MAX_RESPONSE = 2 * 1024 * 1024


@dataclass(frozen=True)
class Observation:
    through: date
    available_on: date | None
    value: float


@dataclass(frozen=True)
class Series:
    kind: str
    source: str
    observations: tuple[Observation, ...]
    failures: tuple[str, ...]


def _fetch(host, params, column, start, end, available):
    url = f"https://{host}?{urlencode(params)}"
    with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=10) as response:
        raw = response.read(MAX_RESPONSE + 1)
    if len(raw) > MAX_RESPONSE:
        raise ValueError("VIX3M response exceeded the size limit")
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    if reader.fieldnames != ["observation_date", column]:
        raise ValueError("Unexpected VIX3M CSV header")
    rows = []
    previous = None
    for row in reader:
        if None in row or any(value is None for value in row.values()):
            raise ValueError("Malformed VIX3M CSV row")
        day = date.fromisoformat(row["observation_date"])
        if not start <= day < end or (previous is not None and day <= previous):
            raise ValueError("Out-of-window, unsorted or duplicate VIX3M observation")
        previous = day
        value = row[column]
        if value in ("", "."):
            continue
        level = float(value)
        if not math.isfinite(level) or level <= 0:
            raise ValueError("Invalid VIX3M level")
        rows.append(Observation(day, available, level))
    if not rows:
        raise ValueError("No usable VIX3M observations")
    return url, tuple(rows)


def spy_realized_vol_ratio(start: date, end: date) -> tuple[Observation, ...]:
    """Return pinned SPY ratios by availability date without a network request."""
    if not start < end <= BOUNDARY:
        raise ValueError("Invalid or reserved SPY ratio window")
    if SPY.resolve() != SPY:
        raise ValueError("Pinned SPY input must be a local project file")
    raw = SPY.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SPY_SHA256:
        raise ValueError("Pinned SPY checksum mismatch")
    previous_day = None
    previous_close = None
    returns = []
    observations = []
    for row in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
        if row["symbol"] != "SPY":
            continue
        day = date.fromisoformat(row["date"])
        if day >= BOUNDARY or (previous_day is not None and day <= previous_day):
            raise ValueError("Invalid SPY development calendar")
        if day >= end:
            break
        close, distribution = float(row["close"]), float(row["distribution"])
        if not math.isfinite(close) or close <= 0 or not math.isfinite(distribution) or distribution < 0:
            raise ValueError("Invalid pinned SPY close or cash distribution")
        if previous_close is not None:
            returns.append(math.log((close + distribution) / previous_close))
            available = day + ONE_DAY
            if len(returns) >= 63 and start <= available < end:
                long_vol = statistics.stdev(returns[-63:])
                if long_vol > 0:
                    observations.append(Observation(day, available, statistics.stdev(returns[-10:]) / long_vol))
        previous_day, previous_close = day, close
    if not observations:
        raise ValueError("No causal SPY ratios after the 63-return warm-up")
    return tuple(observations)


def load_vix3m(start: date, end: date, *, vintage: date | None = None) -> Series:
    """Load a half-open development date range. Never mix levels and ratios.

    An explicit vintage selects ALFRED. A failed vintage request goes directly
    to the SPY proxy because FRED's latest history cannot satisfy that request.
    Without a vintage, FRED levels carry no point-in-time availability claim.
    The fallback emits ratios usable from the calendar day after the last close.
    """
    if not start < end <= BOUNDARY or (vintage is not None and not start <= vintage < BOUNDARY):
        raise ValueError("Invalid or reserved VIX3M window or vintage")
    params = {"id": "VXVCLS", "cosd": start, "coed": end - ONE_DAY}
    if vintage is None:
        host, column, available = "fred.stlouisfed.org/graph/fredgraph.csv", "VXVCLS", None
    else:
        host = "alfred.stlouisfed.org/graph/alfredgraph.csv"
        params.update(vintage_date=vintage, coed=min(vintage, end - ONE_DAY))
        column, available = f"VXVCLS_{vintage:%Y%m%d}", vintage + ONE_DAY
    try:
        source_end = end if vintage is None else min(end, vintage + ONE_DAY)
        source, observations = _fetch(host, params, column, start, source_end, available)
    except (URLError, OSError, ValueError, csv.Error) as exc:
        observations = spy_realized_vol_ratio(start, end)
        return Series("spy_realized_vol_10d_over_63d", f"{SPY.name} sha256={SPY_SHA256}",
                      observations, (f"{host}: {exc}",))
    return Series("vix3m_index_level", source, observations, ())
