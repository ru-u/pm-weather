from datetime import UTC, date, datetime
from pathlib import Path

import httpx
import pytest

from pmw.weather.asos import AVAILABILITY_LAG, parse_asos_csv, pull_year

FIX = Path(__file__).parent / "fixtures"


def test_parse_real_freeze_day_keeps_negative_temperatures_and_specials():
    obs = parse_asos_csv((FIX / "iem_asos_MAF_2021-02-15.csv").read_text())
    assert len(obs) == 30
    assert obs[0].station == "MAF" and obs[0].valid == datetime(2021, 2, 15, 0, 53, tzinfo=UTC)
    by_time = {o.valid: o.tmpf for o in obs}
    assert by_time[datetime(2021, 2, 15, 9, 53, tzinfo=UTC)] == -0.9
    assert by_time[datetime(2021, 2, 15, 1, 29, tzinfo=UTC)] == 6.0  # a special report
    assert obs[0].available_at == obs[0].valid + AVAILABILITY_LAG


def test_parse_skips_missing_and_rejects_wrong_header():
    text = "station,valid,tmpf\nIAH,2024-07-01 00:53,M\nIAH,2024-07-01 01:53,88.00\n"
    assert [o.tmpf for o in parse_asos_csv(text)] == [88.0]
    with pytest.raises(ValueError):
        parse_asos_csv("station,valid,dwpf\nIAH,2024-07-01 00:53,70\n")


def test_pull_year_skips_saved_past_years_and_refreshes_current(tmp_path):
    calls: list[httpx.QueryParams] = []
    body = (FIX / "iem_asos_MAF_2021-02-15.csv").read_text()

    def fake(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.params)
        return httpx.Response(200, text=body)

    client = httpx.Client(transport=httpx.MockTransport(fake))
    today = date(2026, 11, 16)
    assert pull_year(client, tmp_path, "MAF", 2021, today=today) is not None
    assert pull_year(client, tmp_path, "MAF", 2021, today=today) is None  # saved, past year
    assert pull_year(client, tmp_path, "MAF", 2026, today=today) is not None
    assert pull_year(client, tmp_path, "MAF", 2026, today=today) is not None  # current: refetch
    assert len(calls) == 3
    assert calls[0]["year2"] == "2022" and calls[0]["day2"] == "1"  # end date is exclusive
    assert calls[1]["month2"] == "11" and calls[1]["day2"] == "17"
    assert calls[0].get_list("report_type") == ["3", "4"]


# --- backup sources (D-082) ---------------------------------------------------

import json  # noqa: E402

from pmw.weather.asos import (  # noqa: E402
    _metar_tmpf,
    fetch_text_awc,
    fetch_text_backed,
    fetch_text_nws,
    nws_rows,
)

AWC_NOW = datetime(2026, 12, 21, 22, 30, tzinfo=UTC)


def test_metar_temperature_follows_iem():
    # tenths group: whole deg F (IEM serves 2026-12-20 14:53 DFW as 49.00)
    assert _metar_tmpf(" KDFW 201453Z 18008KT 9SM FEW250 09/07 A3010 RMK AO2 T00940067 ") == 49.0
    assert _metar_tmpf(" KAUS 160953Z 00000KT 10SM CLR M01/M04 A3009 RMK T10061056 ") == 31.0
    # whole deg C only: exact conversion (IEM serves 11 C as 51.80)
    assert _metar_tmpf(" SPECI KDFW 222248Z 17012KT 10SM 11/05 A2990 RMK AO2 ") == 51.8
    assert _metar_tmpf(" KAUS 160353Z 21003KT 10SM CLR M01/M04 A3013 RMK AO2 ") == 30.2
    assert _metar_tmpf(" KDFW 201453Z 18008KT 9SM FEW250 A3010 RMK AO2 ") is None


def _awc_body() -> str:
    return (FIX / "awc_metar_KDFW_8h.json").read_text()


def test_awc_rows_as_iem_csv():
    calls: list[httpx.QueryParams] = []

    def fake(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.params)
        return httpx.Response(200, text=_awc_body())

    client = httpx.Client(transport=httpx.MockTransport(fake))
    text = fetch_text_awc(client, ["DFW"], date(2026, 12, 21), date(2026, 12, 22), now=AWC_NOW)
    obs = parse_asos_csv(text)
    assert calls[0]["ids"] == "KDFW" and calls[0]["hours"] == "24"
    assert len(obs) == 13 and {o.station for o in obs} == {"DFW"}
    by = {o.valid: o.tmpf for o in obs}
    assert by[datetime(2026, 12, 21, 21, 53, tzinfo=UTC)] == 69.0  # T0206 = 20.6 C
    assert by[datetime(2026, 12, 21, 22, 19, tzinfo=UTC)] == 68.0  # a special, T0200
    # the end date is exclusive, as at IEM
    assert fetch_text_awc(client, ["DFW"], date(2026, 12, 20), date(2026, 12, 21),
                          now=AWC_NOW) == "station,valid,tmpf\n"  # fmt: skip
    with pytest.raises(ValueError):  # older than AWC keeps
        fetch_text_awc(client, ["DFW"], date(2026, 12, 10), date(2026, 12, 22), now=AWC_NOW)


def test_nws_keeps_metars_and_fills_a_missing_hour_from_a_close_5min_row():
    feats = json.loads((FIX / "nws_obs_KDFW_2026-12-20.json").read_text())["features"]
    rows = {v.strftime("%H:%M"): t for _, v, t in nws_rows(feats, "DFW")}
    # 12:53 to 18:53 as IEM serves them; 13:53 has no row within 5 minutes (gap);
    # 15:53 is missing at NWS and filled from 15:55 (12 C); 19:45 is too far from 19:53
    assert rows == {"12:53": 38.0, "14:53": 49.0, "15:55": 54.0, "16:53": 59.0,
                    "17:53": 63.0, "18:53": 66.0}  # fmt: skip


def test_nws_follows_pages_until_empty():
    first = (FIX / "nws_obs_KDFW_2026-12-20.json").read_text()
    seen: list[str] = []

    def fake(request: httpx.Request) -> httpx.Response:
        seen.append(str(request.url))
        if "cursor" in request.url.params:
            return httpx.Response(200, json={"features": [], "pagination": {}})
        return httpx.Response(200, text=first)

    client = httpx.Client(transport=httpx.MockTransport(fake))
    text = fetch_text_nws(client, ["DFW"], date(2026, 12, 20), date(2026, 12, 21))
    assert len(seen) == 2 and "/stations/KDFW/" in seen[0]
    assert len(parse_asos_csv(text)) == 6


def test_backed_falls_back_in_order():
    def route(iem_ok: bool, awc_ok: bool):
        def fake(request: httpx.Request) -> httpx.Response:
            host = request.url.host
            if host == "mesonet.agron.iastate.edu":
                if not iem_ok:
                    raise httpx.ConnectError("[Errno 101] Network is unreachable")
                return httpx.Response(200, text="station,valid,tmpf\nDFW,2026-12-21 21:53,69.00\n")
            if host == "aviationweather.gov":
                return httpx.Response(200 if awc_ok else 502, text=_awc_body())
            return httpx.Response(200, json={"features": [], "pagination": {}})

        return httpx.Client(transport=httpx.MockTransport(fake))

    span = (["DFW"], date(2026, 12, 21), date(2026, 12, 22))
    assert fetch_text_backed(route(True, True), *span, now=AWC_NOW)[1] == "iem"
    text, src = fetch_text_backed(route(False, True), *span, now=AWC_NOW)
    assert src == "awc" and len(parse_asos_csv(text)) == 13
    assert fetch_text_backed(route(False, False), *span, now=AWC_NOW)[1] == "nws"
