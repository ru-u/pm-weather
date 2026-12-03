"""Turn the raw ERCOT archive (pulled from the bucket) into analysis tables. Laptop only;
no ERCOT call is made here.

Inputs (verbatim documents saved by `pmw ercot-backfill`, with month manifests):
  raw/ercot/np6-346-cd/...   actual hourly load by forecast zone, every posted version
  raw/ercot/np3-565-cd/...   seven-day load forecasts, postings at selected CT hours

Outputs under data/interim/ercot/:
  np6_346_versions.parquet   one row per posted document: operating day, post time,
                             complete?, peak
  daily_peak.parquet         one row per operating day: the FIRST complete version's
                             peak (what Kalshi settles on), plus the latest version's
  hourly_load.parquet        hourly TOTAL and zones from the first complete version
  forecast_peaks.parquet     one row per (posting, delivery day, model): forecast daily
                             peak; model INUSE (in_use = True) is the hour-by-hour
                             flagged model, which is what P3A uses
  forecast_hourly.parquet    hourly SystemTotal of the in-use model, per posting, for the
                             posting day and the next day only
  forecast_spread_hourly.parquet  per posting and hour (same two days): number of models,
                             their mean and population std of SystemTotal
  wz_hourly_load.parquet     hourly load of the eight weather zones (NP6-345-CD), from the
                             first complete posted version of each operating day
  dam_prices.parquet         day-ahead settlement point prices (NP4-190-CD) of hubs and
                             load zones, with each file's post time (join on it)
  forecast_wz_hourly.parquet hourly forecast of the in-use model by weather zone, per
                             posting, for the posting day and the next day only; zone
                             columns named as in wz_hourly_load.parquet
"""

from __future__ import annotations

import logging
import zipfile
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq

from pmw.energy.ercot import (
    ACTUAL_LOAD_BY_FORECAST_ZONE,
    ACTUAL_LOAD_BY_WEATHER_ZONE,
    AGG_ZONES,
    CENTRAL,
    DAM_SETTLEMENT_POINT_PRICES,
    FZN_ZONES,
    IN_USE,
    LOAD_FORECAST_BY_WEATHER_ZONE,
    MIN_POINTS_PER_HOUR,
    REAL_TIME_LOAD,
    WZN_ZONES,
    ForecastHour,
    LoadHour,
    daily_peak,
    expected_hours,
    forecast_daily_peaks,
    in_use_daily_peaks,
    is_complete,
    parse_agg_load_summary,
    parse_dam_spp_csv,
    parse_load_by_forecast_zone_csv,
    parse_load_by_weather_zone_csv,
    parse_load_forecast_csv,
    read_doc_csv,
)

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Doc:
    doc_id: int
    post_utc: datetime
    path: Path


def manifest_docs(root: Path, emil: str, since: datetime | None = None) -> list[Doc]:
    """Documents listed in the month manifests that exist locally, in post order.

    With `since`, only documents posted at or after it (a live job builds recent
    tables from recent documents; missing older files are then not warned about).
    """
    docs = []
    for mf in sorted((root / "raw/ercot" / emil / "manifest").glob("*.parquet")):
        for r in pq.read_table(mf).to_pylist():
            if since is not None and r["post_datetime_utc"] < since:
                continue
            path = root / r["path"]
            if path.exists():
                docs.append(Doc(r["doc_id"], r["post_datetime_utc"], path))
            else:
                log.warning("manifest lists %s but it is not local", r["path"])
    return sorted({d.doc_id: d for d in docs}.values(), key=lambda d: (d.post_utc, d.doc_id))


def _f(x: Decimal | None) -> float | None:
    return None if x is None else float(x)


def build_actuals(root: Path, out: Path, since: datetime | None = None) -> dict[str, Any]:
    docs = manifest_docs(root, ACTUAL_LOAD_BY_FORECAST_ZONE, since)
    versions: list[dict[str, Any]] = []
    rows_by_doc: dict[int, list[LoadHour]] = {}
    by_day: dict[date, list[Doc]] = defaultdict(list)
    bad = 0
    for d in docs:
        try:
            _, text = read_doc_csv(d.path.read_bytes())
            rows = parse_load_by_forecast_zone_csv(text)
        except (ValueError, KeyError) as exc:
            bad += 1
            log.warning("doc %s unreadable: %s", d.doc_id, exc)
            continue
        rows_by_doc[d.doc_id] = rows
        for day in sorted({r.oper_day for r in rows}):
            complete = is_complete(rows, day)
            versions.append(
                {
                    "oper_day": day,
                    "doc_id": d.doc_id,
                    "post_utc": d.post_utc,
                    "n_rows": sum(r.oper_day == day for r in rows),
                    "expected_rows": expected_hours(day),
                    "complete": complete,
                    "peak": _f(daily_peak(rows, day))
                    if any(r.total for r in rows if r.oper_day == day)
                    else None,
                    "peak_str": str(daily_peak(rows, day))
                    if any(r.total for r in rows if r.oper_day == day)
                    else None,
                }
            )
            by_day[day].append(d)

    daily, hourly = [], []
    for day in sorted(by_day):
        vs = [v for v in versions if v["oper_day"] == day]
        vs.sort(key=lambda v: (v["post_utc"], v["doc_id"]))
        done = [v for v in vs if v["complete"]]
        first = done[0] if done else None
        latest = done[-1] if done else None
        daily.append(
            {
                "oper_day": day,
                "n_versions": len(vs),
                "first_posted_complete": vs[0]["complete"],
                "first_complete_doc": first["doc_id"] if first else None,
                "first_complete_post_utc": first["post_utc"] if first else None,
                "peak_first_complete": first["peak"] if first else None,
                "peak_first_complete_str": first["peak_str"] if first else None,
                "peak_latest": latest["peak"] if latest else None,
            }
        )
        if first:
            for r in rows_by_doc[first["doc_id"]]:
                if r.oper_day == day:
                    hourly.append(
                        {
                            "oper_day": day,
                            "hour_ending": r.hour_ending,
                            "repeated": r.repeated,
                            "total": _f(r.total),
                            **{z.lower(): _f(r.zones[z]) for z in FZN_ZONES},
                        }
                    )
    out.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pylist(versions), out / "np6_346_versions.parquet")
    pq.write_table(pa.Table.from_pylist(daily), out / "daily_peak.parquet")
    pq.write_table(pa.Table.from_pylist(hourly), out / "hourly_load.parquet")
    return {
        "documents": len(docs),
        "unreadable": bad,
        "operating_days": len(daily),
        "days_without_complete_version": sum(r["first_complete_doc"] is None for r in daily),
        "days_with_several_versions": sum(r["n_versions"] > 1 for r in daily),
        "days_first_posted_incomplete": sum(not r["first_posted_complete"] for r in daily),
        "days_latest_differs": sum(
            r["peak_latest"] is not None and r["peak_latest"] != r["peak_first_complete"]
            for r in daily
        ),
        "first_day": str(daily[0]["oper_day"]) if daily else None,
        "last_day": str(daily[-1]["oper_day"]) if daily else None,
    }


SPREAD_SCHEMA = pa.schema(
    [
        ("doc_id", pa.int64()),
        ("post_utc", pa.timestamp("us", tz="UTC")),
        ("delivery_day", pa.date32()),
        ("hour_ending", pa.int64()),
        ("repeated", pa.bool_()),
        ("model_n", pa.int64()),
        ("model_mean", pa.float64()),
        ("model_std", pa.float64()),
    ]
)


def model_spread_rows(doc: Doc, rows: list[ForecastHour], post_day: date) -> list[dict[str, Any]]:
    """Per hour of the posting day and the next: how many models gave a SystemTotal, their
    mean and their population standard deviation (every model in the posting, in use or not)."""
    by: dict[tuple[date, int, bool], list[float]] = defaultdict(list)
    for r in rows:
        if r.system_total is not None and 0 <= (r.delivery_day - post_day).days <= 1:
            by[(r.delivery_day, r.hour_ending, r.repeated)].append(float(r.system_total))
    out = []
    for (day, he, rep), v in sorted(by.items()):
        m = sum(v) / len(v)
        out.append(
            {
                "doc_id": doc.doc_id, "post_utc": doc.post_utc, "delivery_day": day,
                "hour_ending": he, "repeated": rep, "model_n": len(v), "model_mean": m,
                "model_std": (sum((x - m) ** 2 for x in v) / len(v)) ** 0.5,
            }
        )  # fmt: skip
    return out


def build_forecasts(root: Path, out: Path, since: datetime | None = None) -> dict[str, Any]:
    docs = manifest_docs(root, LOAD_FORECAST_BY_WEATHER_ZONE, since)
    peaks_rows, hourly_rows = [], []
    spread_rows: list[dict[str, Any]] = []
    bad = 0
    headers: defaultdict[str, int] = defaultdict(int)
    for d in docs:
        try:
            _, text = read_doc_csv(d.path.read_bytes())
            headers[text.split("\n", 1)[0].strip()] += 1
            rows = parse_load_forecast_csv(text)
        except (ValueError, KeyError) as exc:
            bad += 1
            log.warning("doc %s unreadable: %s", d.doc_id, exc)
            continue
        for day, peak in in_use_daily_peaks(rows).items():
            peaks_rows.append(
                {
                    "doc_id": d.doc_id,
                    "post_utc": d.post_utc,
                    "delivery_day": day,
                    "model": IN_USE,
                    "in_use": True,
                    "peak": float(peak),
                }
            )
        for (day, model), peak in forecast_daily_peaks(rows).items():
            peaks_rows.append(
                {
                    "doc_id": d.doc_id,
                    "post_utc": d.post_utc,
                    "delivery_day": day,
                    "model": model,
                    "in_use": False,  # single models; the in-use series is IN_USE
                    "peak": float(peak),
                }
            )
        post_day = d.post_utc.astimezone(CENTRAL).date()
        spread_rows.extend(model_spread_rows(d, rows, post_day))
        for r in rows:
            # Hourly detail only for the posting day and the next (the trading horizon).
            if r.in_use and 0 <= (r.delivery_day - post_day).days <= 1:
                hourly_rows.append(
                    {
                        "doc_id": d.doc_id,
                        "post_utc": d.post_utc,
                        "delivery_day": r.delivery_day,
                        "hour_ending": r.hour_ending,
                        "repeated": r.repeated,
                        "model": r.model,
                        "system_total": _f(r.system_total),
                    }
                )
    out.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pylist(peaks_rows), out / "forecast_peaks.parquet")
    pq.write_table(pa.Table.from_pylist(hourly_rows), out / "forecast_hourly.parquet")
    pq.write_table(
        pa.Table.from_pylist(spread_rows, schema=SPREAD_SCHEMA),
        out / "forecast_spread_hourly.parquet",
    )
    return {
        "documents": len(docs),
        "unreadable": bad,
        "header_variants": len(headers),
        "postings_without_in_use_model": len(docs)
        - bad
        - len({r["doc_id"] for r in peaks_rows if r["in_use"]}),
        "postings": len(docs) - bad,
        "forecast_peak_rows": len(peaks_rows),
    }


def build_telemetry(root: Path, out: Path, since: datetime | None = None) -> dict[str, Any]:
    """5-minute real-time load (NP3-910-ER) and its hourly averages.

    In history this stands in for what ERCOT's public dashboard showed live. The
    hourly averages are compared with the settled NP6-346-CD hourly TOTAL on the
    overlap, so the model's "load so far" error is known.
    """
    docs = manifest_docs(root, REAL_TIME_LOAD, since)
    seen: set[tuple[datetime, bool]] = set()
    points: list[dict[str, Any]] = []
    bad = 0
    for d in docs:
        try:
            pts = parse_agg_load_summary(d.path.read_bytes())
        except (ValueError, KeyError, zipfile.BadZipFile) as exc:
            bad += 1
            log.warning("doc %s unreadable: %s", d.doc_id, exc)
            continue
        for p in pts:
            key = (p.ts_local, p.repeated)
            if key in seen:
                continue
            seen.add(key)
            points.append(
                {
                    "ts_utc": p.ts_utc,
                    "oper_day": p.oper_day,
                    "hour_ending": p.hour_ending,
                    "repeated": p.repeated,
                    "system": p.system,
                    **{z.lower(): p.zones[z] for z in AGG_ZONES},
                }
            )
    out.mkdir(parents=True, exist_ok=True)
    five = pa.Table.from_pylist(sorted(points, key=lambda r: r["ts_utc"]))
    pq.write_table(five, out / "telemetry_5min.parquet")

    hourly: dict[tuple[date, int, bool], list[float]] = defaultdict(list)
    for r in points:
        hourly[(r["oper_day"], r["hour_ending"], r["repeated"])].append(r["system"])
    hourly_rows = [
        {
            "oper_day": k[0],
            "hour_ending": k[1],
            "repeated": k[2],
            "mean_load": sum(v) / len(v),
            "n": len(v),
        }
        for k, v in sorted(hourly.items())
    ]
    pq.write_table(pa.Table.from_pylist(hourly_rows), out / "telemetry_hourly.parquet")

    gap: list[float] = []
    settled = out / "hourly_load.parquet"
    if settled.exists():
        tot = {
            (r["oper_day"], r["hour_ending"], r["repeated"]): r["total"]
            for r in pq.read_table(settled).to_pylist()
        }
        for r in hourly_rows:
            t = tot.get((r["oper_day"], r["hour_ending"], r["repeated"]))
            n = int(r["n"])  # type: ignore[call-overload]
            if t and n >= MIN_POINTS_PER_HOUR:
                gap.append(float(r["mean_load"]) / t - 1)  # type: ignore[arg-type]
    gap.sort()
    return {
        "documents": len(docs),
        "unreadable": bad,
        "points": len(points),
        "days": len({r["oper_day"] for r in points}),
        "hours_compared_with_settled": len(gap),
        "telemetry_vs_settled_median_pct": round(100 * gap[len(gap) // 2], 3) if gap else None,
        "telemetry_vs_settled_p05_p95_pct": [
            round(100 * gap[int(0.05 * len(gap))], 3),
            round(100 * gap[int(0.95 * len(gap))], 3),
        ]
        if gap
        else None,
    }


def build_wz_load(root: Path, out: Path, since: datetime | None = None) -> dict[str, Any]:
    """Hourly load by weather zone, first complete posted version per operating day."""
    docs = manifest_docs(root, ACTUAL_LOAD_BY_WEATHER_ZONE, since)
    seen: set[date] = set()
    hourly: list[dict[str, Any]] = []
    bad = 0
    for d in docs:  # post order: the first complete version of a day wins
        try:
            _, text = read_doc_csv(d.path.read_bytes())
            rows = parse_load_by_weather_zone_csv(text)
        except (ValueError, KeyError) as exc:
            bad += 1
            log.warning("doc %s unreadable: %s", d.doc_id, exc)
            continue
        for day in sorted({r.oper_day for r in rows} - seen):
            mine = [r for r in rows if r.oper_day == day]
            if len(mine) != expected_hours(day) or any(r.total is None for r in mine):
                continue
            seen.add(day)
            for r in mine:
                zones = {z.lower(): _f(r.zones[z]) for z in WZN_ZONES}
                hourly.append({"oper_day": day, "hour_ending": r.hour_ending,
                               "repeated": r.repeated, "post_utc": d.post_utc,
                               "total": _f(r.total), **zones})  # fmt: skip
    out.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pylist(hourly), out / "wz_hourly_load.parquet")
    days = sorted(seen)
    return {
        "documents": len(docs),
        "unreadable": bad,
        "operating_days": len(days),
        "first_day": str(days[0]) if days else None,
        "last_day": str(days[-1]) if days else None,
    }


# NP3-565-CD names the weather zones differently from NP6-345-CD; the tables use the latter's.
LF_TO_WZ = {
    "Coast": "coast", "East": "east", "FarWest": "far_west", "North": "north",
    "NorthCentral": "north_c", "SouthCentral": "south_c", "Southern": "southern", "West": "west",
}  # fmt: skip


def build_forecast_wz(root: Path, out: Path, since: datetime | None = None) -> dict[str, Any]:
    """Hourly in-use forecast by weather zone, per posting, posting day and the next."""
    docs = manifest_docs(root, LOAD_FORECAST_BY_WEATHER_ZONE, since)
    rows_out: list[dict[str, Any]] = []
    bad = 0
    for d in docs:
        try:
            _, text = read_doc_csv(d.path.read_bytes())
            rows = parse_load_forecast_csv(text, zones=True)
        except (ValueError, KeyError) as exc:
            bad += 1
            log.warning("doc %s unreadable: %s", d.doc_id, exc)
            continue
        post_day = d.post_utc.astimezone(CENTRAL).date()
        for r in rows:
            if r.in_use and 0 <= (r.delivery_day - post_day).days <= 1:
                assert r.zones is not None
                rows_out.append({"doc_id": d.doc_id, "post_utc": d.post_utc,
                                 "delivery_day": r.delivery_day, "hour_ending": r.hour_ending,
                                 "repeated": r.repeated, "system_total": _f(r.system_total),
                                 **{LF_TO_WZ[z]: _f(v) for z, v in r.zones.items()}})  # fmt: skip
    out.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pylist(rows_out), out / "forecast_wz_hourly.parquet")
    return {
        "documents": len(docs),
        "unreadable": bad,
        "postings": len({r["doc_id"] for r in rows_out}),
        "rows": len(rows_out),
    }


def build_dam_prices(root: Path, out: Path, since: datetime | None = None) -> dict[str, Any]:
    """Day-ahead prices of hubs and load zones, one row per (file, delivery hour, point).
    `post_utc` is when ERCOT posted the file: a feature may use a price only at a
    decision time after it."""
    docs = manifest_docs(root, DAM_SETTLEMENT_POINT_PRICES, since)
    rows: list[dict[str, Any]] = []
    bad = 0
    days: set[date] = set()
    for d in docs:
        try:
            _, text = read_doc_csv(d.path.read_bytes())
            prices = parse_dam_spp_csv(text)
        except (ValueError, KeyError) as exc:
            bad += 1
            log.warning("doc %s unreadable: %s", d.doc_id, exc)
            continue
        days |= {p.delivery_day for p in prices}
        rows += [{"doc_id": d.doc_id, "post_utc": d.post_utc, "delivery_day": p.delivery_day,
                  "hour_ending": p.hour_ending, "repeated": p.repeated, "point": p.point,
                  "price": float(p.price)} for p in prices]  # fmt: skip
    out.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pylist(rows), out / "dam_prices.parquet")
    return {
        "documents": len(docs),
        "unreadable": bad,
        "delivery_days": len(days),
        "rows": len(rows),
        "first_day": str(min(days)) if days else None,
        "last_day": str(max(days)) if days else None,
    }
