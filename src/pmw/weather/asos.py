"""ASOS station observations (METAR) via the Iowa Environmental Mesonet.

Endpoint (public, no key):
    https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py
    ?station=IAH&data=tmpf&year1=..&month1=..&day1=..&year2=..&month2=..&day2=..
    &tz=Etc/UTC&format=onlycomma&latlon=no&missing=M&report_type=3&report_type=4

`report_type=3` is routine hourly METARs (normally at :51 to :56), `4` adds
specials. Times are UTC with `tz=Etc/UTC`. The end date is exclusive.

Availability: a METAR reaches public feeds within minutes of its observation
time. `AVAILABILITY_LAG` (15 minutes) is added to every observation before it
may be joined to a decision time, which is later than the normal delay.

IEM asks automated users to make modest, sequential requests: one request per
station per year, run one at a time with a pause.

Backup (D-082): when IEM cannot be reached, `fetch_text_backed` builds the same CSV
from the Aviation Weather Center's METARs (aviationweather.gov, last 7 days), then
from the NWS API's station observations (api.weather.gov), METAR rows only.
"""

from __future__ import annotations

import csv
import io
import logging
import math
import re
import time
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx

ASOS_URL = "https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py"
AVAILABILITY_LAG = timedelta(minutes=15)
log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Obs:
    station: str  # IEM id, e.g. "IAH"
    valid: datetime  # observation time, UTC
    tmpf: float  # deg F

    @property
    def available_at(self) -> datetime:
        return self.valid + AVAILABILITY_LAG


def asos_params(
    station: str, start: date, end_exclusive: date
) -> list[tuple[str, str | int | float | bool | None]]:
    return [
        ("station", station),
        ("data", "tmpf"),
        ("year1", start.year),
        ("month1", start.month),
        ("day1", start.day),
        ("year2", end_exclusive.year),
        ("month2", end_exclusive.month),
        ("day2", end_exclusive.day),
        ("tz", "Etc/UTC"),
        ("format", "onlycomma"),
        ("latlon", "no"),
        ("missing", "M"),
        ("report_type", 3),
        ("report_type", 4),
    ]


def parse_asos_csv(text: str) -> list[Obs]:
    """Rows with a numeric temperature; "M" (missing) rows are skipped."""
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None or not {"station", "valid", "tmpf"} <= set(reader.fieldnames):
        raise ValueError(f"unexpected ASOS header: {reader.fieldnames}")
    out: list[Obs] = []
    for row in reader:
        raw = (row["tmpf"] or "").strip()
        if raw in ("", "M"):
            continue
        valid = datetime.strptime(row["valid"], "%Y-%m-%d %H:%M").replace(tzinfo=UTC)
        out.append(Obs(row["station"], valid, float(raw)))
    return out


def pull_year(
    client: httpx.Client, root: Path, station: str, year: int, *, today: date | None = None
) -> Path | None:
    """Save one station-year as CSV (skips years already saved; the current year is
    re-fetched so it stays fresh). Returns the path, or None when nothing was written."""
    today = today or datetime.now(UTC).date()
    path = root / station / f"{station}_{year}.csv"
    if path.exists() and year < today.year:
        return None
    start = date(year, 1, 1)
    end = min(date(year + 1, 1, 1), today + timedelta(days=1))
    for attempt in range(6):
        try:
            resp = client.get(ASOS_URL, params=asos_params(station, start, end))
            if resp.status_code == 200:
                break
        except httpx.TransportError:
            pass
        time.sleep(min(60.0, 5.0 * 2**attempt))
    else:
        raise RuntimeError(f"IEM ASOS failed for {station} {year}")
    parse_asos_csv(resp.text)  # refuse to save something that does not parse
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".part")
    tmp.write_text(resp.text)
    tmp.rename(path)
    return path


def fetch_text(
    client: httpx.Client, stations: list[str], start: date, end_exclusive: date, tries: int = 4
) -> str:
    """Raw IEM CSV for several stations over a short span, in one request (IEM
    rate-limits bursts of requests). A live job fetches yesterday to tomorrow."""
    params = [p for p in asos_params(stations[0], start, end_exclusive) if p[0] != "station"]
    params = [("station", s) for s in stations] + params
    for attempt in range(tries):
        resp = client.get(ASOS_URL, params=params)
        if resp.status_code != 429 or attempt == tries - 1:
            resp.raise_for_status()
            return resp.text
        time.sleep(5.0 * 2**attempt)
    raise RuntimeError("unreachable")


# ---------------------------------------------------------------------------
# Backup sources, used only when IEM fails: the Aviation Weather Center's METAR
# API, then the NWS API (api.weather.gov)
# ---------------------------------------------------------------------------

NWS_OBS_URL = "https://api.weather.gov/stations/{icao}/observations"
AWC_METAR_URL = "https://aviationweather.gov/api/data/metar"
AWC_MAX_HOURS = 168
NWS_HEADERS = {"User-Agent": "pmw-weather research client", "Accept": "application/geo+json"}
NWS_MAX_PAGES = 10
NWS_FILL = timedelta(minutes=5)  # a missing routine METAR: 5-min row this close
_TGROUP = re.compile(r"\sT([01])(\d{3})[01]\d{3}\b")
_MAIN = re.compile(r"\s(M?\d{2})/(M?\d{2})?\s")


def _c_to_f(c: float) -> float:
    return c * 9.0 / 5.0 + 32.0


def _metar_tmpf(raw: str) -> float | None:
    """IEM's tmpf from a METAR: whole deg F from the tenths group (T-group) when it is
    there, else the exact conversion of the whole deg C group (as IEM serves both)."""
    t = _TGROUP.search(raw)
    if t:
        c = int(t.group(2)) / 10.0 * (-1 if t.group(1) == "1" else 1)
        return float(round(_c_to_f(c)))
    m = _MAIN.search(raw)
    if m:
        c = float(m.group(1).replace("M", "-"))
        return round(_c_to_f(c), 2)
    return None


def nws_rows(features: list[dict[str, Any]], iem_id: str) -> list[tuple[str, datetime, float]]:
    """METAR rows of one station from NWS observation features, as IEM serves them:
    rows with a raw METAR, plus rows at the station's routine-report minute (NWS
    sometimes drops the raw text). Its five-minute rows, which IEM's routine and
    special reports do not hold, are left out, except that an hour whose routine
    METAR NWS lacks gets the five-minute row nearest the routine minute (within
    `NWS_FILL`; same sensor). Temperature from the raw METAR when there is one, else
    NWS's value (deg C, tenths) as whole deg F."""
    parsed = []
    for f in features:
        p = f.get("properties") or {}
        ts = p.get("timestamp")
        if not ts:
            continue
        valid = datetime.fromisoformat(ts).astimezone(UTC).replace(second=0, microsecond=0)
        raw = (p.get("rawMessage") or "").strip()
        value = (p.get("temperature") or {}).get("value")
        parsed.append((valid, raw, value))
    minutes = Counter(v.minute for v, raw, _ in parsed if raw)
    routine = minutes.most_common(1)[0][0] if minutes else None
    out: dict[datetime, float] = {}
    for valid, raw, value in parsed:
        if raw:
            tmpf = _metar_tmpf(raw)
            if tmpf is None and value is not None:
                tmpf = float(round(_c_to_f(float(value))))
        elif valid.minute == routine and value is not None:
            tmpf = float(round(_c_to_f(float(value))))
        else:
            continue
        if tmpf is not None:
            out[valid] = tmpf
    if routine is not None:  # an hour whose routine METAR NWS lacks: its nearest 5-min row
        spare = [(v, val) for v, raw, val in parsed if not raw and val is not None]
        hours = {v.replace(minute=0) for v, _, _ in parsed}
        for h in sorted(hours):
            due = h + timedelta(minutes=routine)
            if any(abs(v - due) <= NWS_FILL for v in out):
                continue
            near = [(abs(v - due), v, val) for v, val in spare if abs(v - due) <= NWS_FILL]
            if near:
                _, v, val = min(near)
                out[v] = float(round(_c_to_f(float(val))))
    return [(iem_id, v, out[v]) for v in sorted(out)]


def fetch_text_nws(
    client: httpx.Client, stations: list[str], start: date, end_exclusive: date
) -> str:
    """The same CSV as `fetch_text` (station, valid, tmpf; IEM ids), built from the NWS
    API. ICAO is "K" + the IEM id (true of every station configured here)."""
    lo = datetime(start.year, start.month, start.day, tzinfo=UTC)
    hi = datetime(end_exclusive.year, end_exclusive.month, end_exclusive.day, tzinfo=UTC)
    buf = io.StringIO()
    buf.write("station,valid,tmpf\n")
    for iem in stations:
        url: str | None = NWS_OBS_URL.format(icao=f"K{iem}")
        params: dict[str, str] | None = {
            "start": lo.isoformat().replace("+00:00", "Z"),
            "end": hi.isoformat().replace("+00:00", "Z"),
        }
        feats: list[dict[str, Any]] = []
        for _ in range(NWS_MAX_PAGES):
            if url is None:
                break
            resp = client.get(url, params=params, headers=NWS_HEADERS)
            resp.raise_for_status()
            body = resp.json()
            page = body.get("features") or []
            if not page:
                break
            feats.extend(page)
            url, params = (body.get("pagination") or {}).get("next"), None
        for st, valid, tmpf in nws_rows(feats, iem):
            if lo <= valid < hi:
                buf.write(f"{st},{valid:%Y-%m-%d %H:%M},{tmpf:.2f}\n")
    return buf.getvalue()


def fetch_text_awc(
    client: httpx.Client,
    stations: list[str],
    start: date,
    end_exclusive: date,
    now: datetime | None = None,
) -> str:
    """The same CSV as `fetch_text` from the Aviation Weather Center's METAR API (raw
    METARs, routine and special, the last `AWC_MAX_HOURS` only), one request per
    station (AWC caps rows per request). Temperature read from each raw METAR."""
    now = now or datetime.now(UTC)
    lo = datetime(start.year, start.month, start.day, tzinfo=UTC)
    hi = datetime(end_exclusive.year, end_exclusive.month, end_exclusive.day, tzinfo=UTC)
    hours = math.ceil((now - lo) / timedelta(hours=1)) + 1
    if hours > AWC_MAX_HOURS:
        raise ValueError(f"AWC keeps {AWC_MAX_HOURS} hours; {hours} asked")
    buf = io.StringIO()
    buf.write("station,valid,tmpf\n")
    for iem in stations:
        params = {"ids": f"K{iem}", "format": "json", "hours": str(max(hours, 1))}
        resp = client.get(AWC_METAR_URL, params=params, headers=NWS_HEADERS)
        resp.raise_for_status()
        rows: dict[datetime, float] = {}
        for x in resp.json() or []:
            raw, ts = x.get("rawOb") or "", x.get("obsTime")
            tmpf = _metar_tmpf(f" {raw} ")
            if ts is None or tmpf is None:
                continue
            valid = datetime.fromtimestamp(int(ts), UTC).replace(second=0)
            if lo <= valid < hi:
                rows[valid] = tmpf
        for valid in sorted(rows):
            buf.write(f"{iem},{valid:%Y-%m-%d %H:%M},{rows[valid]:.2f}\n")
    return buf.getvalue()


def fetch_text_backed(
    client: httpx.Client,
    stations: list[str],
    start: date,
    end_exclusive: date,
    now: datetime | None = None,
) -> tuple[str, str]:
    """`fetch_text` from IEM; when IEM fails, the same CSV from the Aviation Weather
    Center (the same METARs), then from the NWS API (same values, some hours
    missing). Returns (text, source): "iem", "awc" or "nws". Raises when all fail."""
    try:
        return fetch_text(client, stations, start, end_exclusive), "iem"
    except Exception as exc:
        log.warning("IEM ASOS failed (%s: %s); trying AWC", type(exc).__name__, exc)
    try:
        return fetch_text_awc(client, stations, start, end_exclusive, now), "awc"
    except Exception as exc:
        log.warning("AWC METARs failed (%s: %s); trying the NWS API", type(exc).__name__, exc)
    return fetch_text_nws(client, stations, start, end_exclusive), "nws"
