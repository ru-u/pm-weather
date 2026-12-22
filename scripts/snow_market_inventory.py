"""Inventory of snow markets on Kalshi, Polymarket and Polymarket US (public endpoints only).

    uv run python scripts/snow_market_inventory.py pull       # about 10 minutes, paced
    uv run python scripts/snow_market_inventory.py summarize  # tables for the findings doc

`pull` writes JSON to data/interim/snow_inventory/. `summarize` reads it and prints
the tables in docs/findings/2026-12-22-snow-market-inventory.md.
"""

from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path
from typing import Any

import httpx

from pmw.markets.kalshi import KalshiPublic

OUT = Path("data/interim/snow_inventory")
UA = {"User-Agent": "pmw-research/0.1", "Accept-Encoding": "gzip"}
SNOW = re.compile(r"snow|blizzard|nor.?easter", re.I)
# Titles that match "snow" but are not about snowfall.
NOT_WEATHER = re.compile(
    r"snowflake|\(SNOW\)|snow white|snowboard|snowdown|snow crab|charlie snow|mckenzie snow",
    re.I,
)


def kind(series: str) -> str | None:
    """Contract type of a Kalshi snow series, or None if it is not about snowfall."""
    s = series
    if re.search(r"SNOWFLAKE|EARNINGSMENTIONSNOW|SNOWMENTION|^KXSNOWA$|RTSNOWWHITE|WOSBOARD", s):
        return None
    if re.search(r"SNOWCRAB|CLOSE$|OPEN$", s):
        return None  # crab catch; ski-area opening and closing dates
    if s in ("KXSNOWSTORM", "KXSNOWCITIES"):
        return "storm window"
    if re.search(r"MAMMOTH|PARKC|STOWE|BEAVER|KEYSTONE|NORTHSTAR|ALTA|BIGSKY|JACW|ASP", s):
        return "ski/mountain total"
    if re.search(r"SNOWM$|SNOWMB$|SNOWNYM$|^KXSNOWNY$|^KXSNOWAZ$", s):
        return "city monthly total"
    if re.search(r"XMAS|CHRISTMAS|^KXSNOWS$|NYE|THANKSGIVING", s):
        return "holiday any-snow"
    if "FIRSTSNOW" in s:
        return "first-snow date"
    if s == "KXSNOW":
        return "daily any-snow"
    if s == "KXSNOWDAYS":
        return "season snow-day count"
    if s == "KXMSPDAILYSNOW":
        return "single-day maximum"
    return "unclassified"


def pull_kalshi() -> list[dict[str, Any]]:
    k = KalshiPublic(min_request_interval_s=0.5)
    series = [s for s in k.series_list() if SNOW.search(s["ticker"] + " " + (s.get("title") or ""))]
    rows: list[dict[str, Any]] = []
    for s in series:
        markets = k.settled_markets(s["ticker"]) + k.markets(
            series_ticker=s["ticker"], status="open"
        )
        for m in markets:
            rows.append(
                {
                    "series": s["ticker"],
                    "series_title": s.get("title"),
                    "event": m.get("event_ticker"),
                    "ticker": m.get("ticker"),
                    "title": m.get("title"),
                    "open_time": m.get("open_time"),
                    "close_time": m.get("close_time"),
                    "status": m.get("status"),
                    "volume": m.get("volume_fp") or m.get("volume"),
                }
            )
    return rows


def pull_polymarket(client: httpx.Client) -> list[dict[str, Any]]:
    """Gamma search. Search can miss small events; the doc says so."""
    seen: dict[str, dict[str, Any]] = {}
    queries = ["snow", "snowfall", "blizzard", "inches of snow", "snowstorm", "white christmas"]
    for q in queries:
        for status in ("closed", "active"):
            for page in range(1, 21):
                params: dict[str, Any] = {
                    "q": q,
                    "events_status": status,
                    "limit_per_type": 50,
                    "page": page,
                }
                j = client.get("https://gamma-api.polymarket.com/public-search", params=params)
                body = j.raise_for_status().json()
                for e in body.get("events") or []:
                    seen[e["slug"]] = e
                time.sleep(0.3)
                if not (body.get("pagination") or {}).get("hasMore"):
                    break
    return [
        e
        for e in seen.values()
        if re.search(r"snow|blizzard", e.get("title", ""), re.I)
        and not NOT_WEATHER.search(e.get("title", ""))
    ]


def pull_polymarket_us(client: httpx.Client) -> dict[str, list[dict[str, Any]]]:
    out: dict[str, list[dict[str, Any]]] = {}
    for label, params in (
        ("closed", {"closed": "true"}),
        ("open", {"active": "true", "closed": "false"}),
    ):
        events: list[dict[str, Any]] = []
        offset = 0
        while True:
            r = client.get(
                "https://gateway.polymarket.us/v1/events",
                params={**params, "limit": 100, "offset": offset},
            )
            batch = r.raise_for_status().json().get("events") or []
            events += batch
            if len(batch) < 100:
                break
            offset += 100
            time.sleep(0.15)
        out[label] = [
            e
            for e in events
            if re.search(r"snow|blizzard", e.get("slug", "") + " " + e.get("title", ""), re.I)
            and not NOT_WEATHER.search(e.get("title", ""))
        ]
        out[label + "_total"] = [{"count": len(events)}]
    return out


def pull() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with httpx.Client(headers=UA, timeout=30) as c:
        (OUT / "polymarket.json").write_text(json.dumps(pull_polymarket(c)))
        (OUT / "polymarket_us.json").write_text(json.dumps(pull_polymarket_us(c)))
    (OUT / "kalshi.json").write_text(json.dumps(pull_kalshi()))


def summarize() -> None:
    import pandas as pd

    d = pd.DataFrame(json.loads((OUT / "kalshi.json").read_text()))
    d["volume"] = pd.to_numeric(d["volume"], errors="coerce").fillna(0)
    for c in ("open_time", "close_time"):
        d[c] = pd.to_datetime(d[c], utc=True, errors="coerce")
    d["kind"] = d["series"].map(kind)
    w = d[d["kind"].notna()].copy()
    # Season = the year it starts (July to June).
    w["season"] = w["close_time"].dt.year.where(
        w["close_time"].dt.month >= 7, w["close_time"].dt.year - 1
    )
    print("Kalshi snow series:", d["series"].nunique(), "markets:", len(d))
    print("unclassified:", sorted(w.loc[w["kind"] == "unclassified", "series"].unique()))
    vol = w.pivot_table(index="kind", columns="season", values="volume", aggfunc="sum")
    print("\nVolume (thousand contracts) by season\n", (vol.fillna(0) / 1e3).round(0).to_string())
    ev = w.groupby(["kind", "season"])["event"].nunique().unstack(fill_value=0)
    print("\nEvents by season\n", ev.to_string())
    s25 = w[w["season"] == 2025]
    by_month = s25.pivot_table(
        index="kind", columns=s25["close_time"].dt.strftime("%m"), values="volume", aggfunc="sum"
    )
    print("\n2025-26 volume by close month (k)\n", (by_month.fillna(0) / 1e3).round(0).to_string())
    city = (
        w[(w["kind"] == "city monthly total") & (w["season"] == 2025)]
        .groupby("series")["volume"]
        .sum()
        .sort_values(ascending=False)
    )
    print("\n2025-26 city monthly by series (k)\n", (city / 1e3).round(0).to_string())
    storm = (
        w[w["kind"] == "storm window"]
        .groupby("event")
        .agg(
            opened=("open_time", "min"),
            closed=("close_time", "max"),
            markets=("ticker", "count"),
            volume=("volume", "sum"),
        )
        .sort_values("opened")
    )
    print("\nStorm-window events\n", storm.to_string())

    pm = json.loads((OUT / "polymarket.json").read_text())
    print("\nPolymarket weather snow events:", len(pm))
    for e in sorted(pm, key=lambda e: -float(e.get("volume") or 0)):
        end = (e.get("endDate") or "")[:10]
        print(f"  {end}  ${float(e.get('volume') or 0):>11,.0f}  {e['title']}")
    us = json.loads((OUT / "polymarket_us.json").read_text())
    print(
        "\nPolymarket US: closed events",
        us["closed_total"][0]["count"],
        "of which snow",
        len(us["closed"]),
        "| open events",
        us["open_total"][0]["count"],
        "of which snow",
        len(us["open"]),
    )


if __name__ == "__main__":
    {"pull": pull, "summarize": summarize}[sys.argv[1]]()
