"""Parsers for ERCOT's weather-zone load (NP6-345-CD) and day-ahead settlement point
prices (NP4-190-CD), on real documents saved by the 2026-12-01 probe. The price file
is trimmed to its hub and load-zone rows plus two resource nodes."""

from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from pmw.energy import ercot as er

FIX = Path(__file__).parent / "fixtures"


def test_weather_zone_load_real_document():
    _, text = er.read_doc_csv((FIX / "ercot_np6-345-cd_20261201.zip").read_bytes())
    rows = er.parse_load_by_weather_zone_csv(text)
    assert len(rows) == 24 and {r.oper_day for r in rows} == {date(2026, 11, 30)}
    first = rows[0]
    assert first.hour_ending == 1 and first.total == Decimal("48488.04")
    assert first.zones["COAST"] == Decimal("11182.64") and set(first.zones) == set(er.WZN_ZONES)
    # The eight zones add up to TOTAL in every hour (to the cent, as published).
    for r in rows:
        assert abs(sum(v for v in r.zones.values() if v is not None) - r.total) <= Decimal("0.05")
    with pytest.raises(ValueError, match="unexpected NP6-345-CD header"):
        er.parse_load_by_weather_zone_csv(text.replace("FAR_WEST", "FARWEST", 1))


def test_day_ahead_prices_real_document_keeps_hubs_and_load_zones():
    _, text = er.read_doc_csv((FIX / "ercot_np4-190-cd_20261201_trimmed.zip").read_bytes())
    rows = er.parse_dam_spp_csv(text)
    points = {r.point for r in rows}
    assert "HB_HUBAVG" in points and "LZ_NORTH" in points and len(points) == 15
    assert not any(p.endswith("_RN") or p.endswith("_ALL") for p in points)  # nodes dropped
    assert {r.delivery_day for r in rows} == {date(2026, 12, 2)}  # posted the day before
    hub = sorted((r for r in rows if r.point == "HB_HUBAVG"), key=lambda r: r.hour_ending)
    assert [r.hour_ending for r in hub] == list(range(1, 25)) and all(r.price > 0 for r in hub)
    assert len(er.parse_dam_spp_csv(text, prefixes=("HB_",))) == 7 * 24
    with pytest.raises(ValueError, match="unexpected NP4-190-CD header"):
        er.parse_dam_spp_csv(text.replace("SettlementPointPrice", "Price", 1))


def test_builders_write_tables_from_a_local_archive(tmp_path):
    import pyarrow as pa
    import pyarrow.parquet as pq

    from pmw.energy.build import build_dam_prices, build_wz_load
    from pmw.energy.ercot import parse_post_datetime

    for emil, fixture, post in (
        ("np6-345-cd", "ercot_np6-345-cd_20261201.zip", "2026-12-01T05:50:00.000"),
        ("np4-190-cd", "ercot_np4-190-cd_20261201_trimmed.zip", "2026-12-01T12:33:21.000"),
    ):
        rel = f"raw/ercot/{emil}/2026/12/1.zip"
        (tmp_path / rel).parent.mkdir(parents=True)
        (tmp_path / rel).write_bytes((FIX / fixture).read_bytes())
        mf = tmp_path / f"raw/ercot/{emil}/manifest/2026-12.parquet"
        mf.parent.mkdir(parents=True)
        pq.write_table(pa.Table.from_pylist([{"doc_id": 1, "path": rel,
                                              "post_datetime_utc": parse_post_datetime(post)}]), mf)  # fmt: skip
    out = tmp_path / "out"
    wz = build_wz_load(tmp_path, out)
    assert wz["operating_days"] == 1 and wz["first_day"] == "2026-11-30" and wz["unreadable"] == 0
    dam = build_dam_prices(tmp_path, out)
    assert dam["rows"] == 15 * 24 and dam["first_day"] == "2026-12-02"
    t = pq.read_table(out / "dam_prices.parquet").to_pylist()
    # The file for 12-02 was posted at 12:33 CT on 12-01: usable at every decision time of 12-02.
    assert all(r["post_utc"].isoformat().startswith("2026-12-01T18:33") for r in t)
    assert len(pq.read_table(out / "wz_hourly_load.parquet")) == 24


def test_weather_zone_station_set():
    from pmw.energy.ercot import WZN_ZONES
    from pmw.utils.config import load_ercot_stations_config, load_ercot_wz_stations_config

    wz, base = load_ercot_wz_stations_config(), load_ercot_stations_config().stations
    assert set(base) <= set(wz.stations)  # the five frozen stations are all in the wide set
    assert set(wz.extra()) == set(wz.stations) - set(base) and len(wz.extra()) == 9
    assert {s.wzone for s in wz.stations.values()} == {z.lower() for z in WZN_ZONES}
    assert all(k == "K" + s.asos for k, s in wz.stations.items())
    assert len({s.asos for s in wz.stations.values()}) == len(wz.stations)
