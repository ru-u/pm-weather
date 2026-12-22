# 2026-12-22: Snow markets on Kalshi, Polymarket and Polymarket US

What kinds of snow markets these venues have listed, how much they traded and
when. Market data only: no forecast or outcome is joined to any price here.
Reproduce with:

```
uv run python scripts/snow_market_inventory.py pull       # public endpoints, about 10 minutes
uv run python scripts/snow_market_inventory.py summarize
```

Pulled 2026-12-22. Open markets count with their volume to date.

## Kalshi

125 series match "snow", "blizzard" or "nor'easter" in ticker or title; 76 have
at least one market (2,012 markets). Series that are not about snowfall
(Snowflake earnings and KPIs, Snow White, Olympic snowboarding, snow crab, ski
area opening and closing dates) are dropped.

Volume in thousands of contracts, by season (July to June):

| Contract type | 2021-22 | 2022-23 | 2023-24 | 2024-25 | 2025-26 | 2026-27 to date |
| - | -: | -: | -: | -: | -: | -: |
| City monthly total (`KX*SNOWM`, `KXSNOWNYM`) | 251 | 25 | 602 | 1,138 | **15,266** | 307 |
| Storm window (`KXSNOWSTORM`, `KXSNOWCITIES`) | 0 | 0 | 0 | 0 | **10,567** | 31 |
| Holiday any-snow (Christmas, Christmas Eve, NYE, Thanksgiving) | 0 | 0 | 0 | 286 | 457 | 897 |
| Ski or mountain total | 0 | 0 | 0 | 0 | 420 | 288 |
| Season snow-day count (`KXSNOWDAYS`) | 0 | 0 | 0 | 0 | 0 | 375 |
| First-snow date (`KXFIRSTSNOW*`) | 0 | 0 | 0 | 0 | 0 | 300 |
| Daily any-snow (`KXSNOW`) | 0 | 0 | 0 | 0 | 0 | 5 |

Events, by the same seasons:

| Contract type | 2021-22 | 2022-23 | 2023-24 | 2024-25 | 2025-26 | 2026-27 to date |
| - | -: | -: | -: | -: | -: | -: |
| City monthly total | 13 | 4 | 5 | 4 | 62 | 13 |
| Storm window | 0 | 0 | 0 | 0 | 6 | 1 |
| Holiday any-snow | 0 | 0 | 0 | 1 | 3 | 13 |
| Ski or mountain total | 0 | 0 | 0 | 0 | 4 | 10 |

**2025-26 by month of close** (thousands of contracts):

| Contract type | Dec | Jan | Feb | Mar | Apr |
| - | -: | -: | -: | -: | -: |
| City monthly total | 274 | 4,054 | 4,758 | 4,959 | 1,221 |
| Storm window | 0 | 6,359 | 4,208 | 0 | 0 |

December is quiet. Volume arrives in January and stays through March.

**2025-26 city monthly by city** (thousands): NYC 6,606; DC 1,659; Philadelphia
1,178; Chicago 1,074; Miami 698; Los Angeles 649; Boston 554; Dallas 553;
Detroit 516; Salt Lake City 501; Denver 423; Seattle 400; Houston 200; San
Francisco 138; Austin 115. NYC is 43% of the total. Miami and Los Angeles volume
is in markets whose answer is almost never in doubt.

**Every storm-window event so far:**

| Event | Window | Listed (UTC) | Markets | Contracts |
| - | - | - | -: | -: |
| KXSNOWSTORM-26JANNYC | Jan 24 to 26, 2026 | Jan 23 03:00 | 10 | 6,002,638 |
| KXSNOWSTORM-26JANCHI | Jan 24 to 26 | Jan 23 03:00 | 10 | 192,069 |
| KXSNOWSTORM-26JANBOS | Jan 24 to 26 | Jan 23 03:00 | 10 | 164,559 |
| KXSNOWSTORM-26FEBNYC | Jan 30 to Feb 3 | Jan 28 20:00 | 10 | 170,345 |
| KXSNOWSTORM-26FEBNYC2 | Feb 21 to 24 | Feb 21 03:00 | 13 | 4,031,941 |
| KXSNOWSTORM-26FEBDC2 | Feb 21 to 24 | Feb 21 03:00 | 10 | 5,591 |
| KXSNOWCITIES-26NOV15 | Nov 12 to 15, 2026 | Nov 11 03:00 | 5 | 31,272 |

Kalshi lists a storm window a day or two before a major storm, mostly in the
Northeast. Two NYC events carry 95% of storm-window volume. None has been listed
since KXSNOWCITIES-26NOV15.

## Polymarket

Gamma's search endpoint finds 18 weather snow events (search can miss small
ones). Volume is in US dollars, which is not comparable one-to-one with Kalshi
contracts.

| Ends | Volume | Event |
| - | -: | - |
| 2026-01-26 | $1,447,818 | How many inches of snow in NYC this weekend? (Jan 24-26) |
| 2025-12-31 | $172,157 | Where will it snow this December? |
| 2026-01-31 | $112,024 | How many inches of snow in NYC in January? |
| 2026-01-31 | $94,563 | How many inches of snow in Washington D.C. in January? |
| 2026-12-04 | $75,880 | First snow of the 2026 season |
| 2026-05-01 | $74,312 | Where will it snow first? |
| 2026-01-26 | $59,800 | Where will it snow this weekend? (January 24 - 26) |
| 2025-01-31 | $56,848 | How many inches of snow in NYC in January? |
| | under $25k each | ten more (NYC Feb 21-23 storm, holidays, older one-offs) |

The one large market was the same NYC storm that led Kalshi's storm windows.

## Polymarket US

None of its 2,499 settled events is about snow. It lists 77 open snow events
(Christmas and New Year's Eve, three daily "where will it snow", three snow-day
counts, a Des Moines window, and 17 ski areas at four dates each). On 2026-12-22 only the Christmas and New Year's Eve events
had traded ($1,870 and $559), and most books were one-sided or empty.

## What this means for registered experiments

P2A-S is scored once, on or after 2027-05-15, if at least 12 storm-window events
have windows starting in at least 8 distinct ISO weeks; otherwise its sample
carries over to the next winter (D-054). The whole of 2025-26 had 6 events in 3
ISO weeks (2026-W04, W05 and W08). If this winter looks like last winter, the
gate will not be met in May 2027, and at that rate reaching 8 distinct weeks
would take about three winters. The owner kept the gate as registered (D-084).
