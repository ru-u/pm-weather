# Decisions

Every non-obvious choice, dated and numbered. Newest at the bottom. A decision
that reverses an earlier one says so and leaves the earlier entry in place.

Live trading approval, if it is ever given, is recorded here by the owner.
**As of 2026-11-14 live trading is NOT approved.**

---

## 2026-11-14

**D-001. Own git repository for this project.** The project folder sat untracked
inside the owner's existing `Poly` repo (the PrediCup bot). This project gets
its own repo (`git init` here) because it deploys separately, has its own
secrets, and is meant to be shown on its own. The parent repo now sees this
folder as an untracked nested repo.

**D-002. Secrets standardised to `.env`.** The existing key file was `keys.txt`
(gitignored, never committed: `git log --all -- keys.txt` is empty). A `.env`
was generated from it with the variable names `gridstatus` and this repo
expect. `keys.txt` was left in place for the owner to delete. Both are
gitignored, along with `*.pem`, `*.key` and `.env.*`. Only the ERCOT primary
subscription key is used; the secondary is kept under its own name for rotation.

**D-003. The logger uses REST polling, not the WebSocket.** Kalshi's market-data
REST endpoints are public, but the WebSocket requires API-key headers in the
handshake (docs: "Authentication is required to establish the connection").
The brief's rule is that a logger which needs no key must not load one, so the
logger polls REST. Cost: no tick-by-tick book changes, only snapshots (5 min,
1 min when hot). Trades are unaffected because the trades endpoint returns
every print with its exchange timestamp. Revisit only if snapshot granularity
proves too coarse for the backtester, and then with a key that has read-only
scope if Kalshi offers one.

**D-004. Snow settlement source changed this season; treat station mappings as
provisional.** The 2026-27 snow and temperature markets name The Weather
Company's dashboard (weather.com/kalshi) as the source, ahead of the NWS in the
contract's hierarchy. Last season's markets cited the NWS CLI product by name.
We keep computing outcomes from NWS CLI data (it reproduced every decidable
settled market, see `docs/findings/2026-11-14-recon.md`) and will check the
first settlements of this season against it. The brief's statement that snow
"settles on the NWS Daily Climate Report" is no longer the whole story.

**D-005. Base URL.** Kalshi's docs recommend
`https://external-api.kalshi.com/trade-api/v2` for API traders. The brief
suggested `api.elections.kalshi.com`, which is still supported. We use the
recommended host.

**D-006. Fee function built from the API docs, not the fee-schedule PDF.**
kalshi.com returned HTTP 429 to every automated request for the PDF. The API
docs give the fee types, the maker multipliers and the rounding mechanics, and
their worked example pins the taker coefficient at 0.07. Open item: the owner
reads the PDF in a browser and we reconcile one real fill. Until then the
maker-fee fractions are "per API docs".

**D-007. Parquet layout is `source/table/date`, with series as a column.** The
brief asked for partitions by `source/date/series`. With about 136 matched
series and a flush every 10 minutes, per-series files would mean tens of
thousands of tiny objects a day. One file per table per flush, partitioned by
UTC date, keeps object counts near 150 a day per table. Series filters are
cheap because the column is low-cardinality and dictionary-encoded.

**D-008. Orderbook rows are one per market per snapshot, with list columns.**
Each row holds the full depth as four lists (yes/no price and size, exactly as
received) plus derived top of book. This is lossless, about 10x smaller than
one row per level, and DuckDB unnests it when needed.

**D-009. Trades are fetched only for markets whose volume moved, in idle time.**
There is no "all trades for a series" endpoint, and the unfiltered tape covers
all of Kalshi. Each base cycle the market snapshot shows which markets traded;
those are queued and fetched one request at a time between snapshots, so trade
polling never delays a book. On restart the logger re-pulls 24 hours per
market. Duplicates are expected and removed by `trade_id` at read time.

**D-010. Low-temperature markets cover all US stations, at base cadence.** The
brief asked for "cold cities". All US stations cost only three more batched
requests per cycle and avoid choosing cities before looking at data.
International stations are excluded. Low-temp markets go hot only on a volume
spike, not merely because they close soon (every daily market closes soon).

**D-011. Discovery scans three categories, not all 16k series.** Climate and
Weather, Economics (ERCOT demand) and Commodities (power prices) cover every
target. `pmw discover --all-categories` scans everything and should be run by
hand now and then to catch a series filed somewhere unexpected. Checked on
2026-11-14: the full scan matched 10 more series and every one was a false
positive (Snowflake KPIs, Lowe's, Lower Saxony, Snow White, snowboarding). So
the category restriction is also what keeps the regexes honest: the logger must
not be switched to the full scan without tightening the filters first.

**D-012. Model-release burst windows are approximate.** `configs/logger.yaml`
lists UTC windows when snow markets go to 1-minute books (GFS/GEFS and ECMWF
arrival). The windows are estimates of public availability and must be checked
against real file timestamps on NOMADS and ECMWF open data before any analysis
leans on them.

**D-013. Folder name stays `snowcot`; the package is `pmw`.** The brief's tree
calls the repo `pm-weather`. Renaming the folder would break the owner's
existing workspace for no gain.

**D-014. `scripts/` holds operational helpers; the CLI lives in the package.**
The typer app is `pmw.cli` (installed as the `pmw` command) so the Docker image
and the laptop run the same entry point. `scripts/` has `pull_data.py` and the
DuckDB view layer.

**D-015. Unauthenticated pacing is 2 requests per second.** Two processes at
4 requests per second each from one IP drew 429s; one process at that rate did
not. A base cycle needs about 15 requests, so 2/s is ample.

**D-016. Not built yet, on purpose.** Polymarket logging (read-only, lower
priority), NBM forecast snapshots, and ERCOT forecast snapshots. NBM text
bulletins and GRIB are archived publicly, so nothing is lost by logging them a
few days late; Kalshi orderbooks are the only data here that cannot be
recovered later, which is why they came first.

**D-017. Initial commit made on `main`, local only.** Nothing has been pushed
and no remote is configured. Before the first push, decide whether the GitHub
repo is private (recommended until Phase 2 is written up).

**D-018. Budget: overage on the shared Railway account is acceptable up to about
$10 a month in total** (owner, 2026-11-14). This project's estimate is $2.20 to
$2.50 a month, so the cap is only at risk if the other services already use
more than about $7.50.

**D-019. Correction: the Kalshi private key in the key file is valid.** The
first-session note called it incomplete because it is one 64-character line. It
decodes to a 48-byte PKCS#8 Ed25519 private key, which is the key type Kalshi
now generates by default (API docs, "API Keys"). It is stored without the
`-----BEGIN PRIVATE KEY-----` / `-----END PRIVATE KEY-----` lines; the future
trading service adds them when loading. Signing with an Ed25519 key signs the
pre-sign text directly (no RSA-PSS). Nothing in the logger reads this key.

**D-020. `.env` re-synced after the owner corrected the ERCOT username in
`keys.txt`.** `keys.txt` and `.env` now hold the same values. Keep one of them:
edits made to only one file will drift again.

**D-021. Pre-registration P2A frozen.** The three open choices (spread filter
0.20, pooled primary metric, 90% P&L threshold) were kept as drafted after a
design analysis that used quotes and volumes only
(`docs/findings/2026-11-14-prereg-design.md`). Added: sensitivity checks at
spreads 0.10 and 0.30, a monthly-only scope for any GO, and a prospective
storm-window experiment on live-logged data.

**D-022. Deployed to Railway on 2026-11-14 (owner said "deploy").** New project
`pm-weather` in the owner's workspace, separate from the owner's other projects,
which were not touched. Bucket `pmw-data` in US East (`iad`), always-on service
`logger` and cron service `daily-report` (00:15 UTC), both in US East
(`us-east4`). Neither service has any `KALSHI_*` or `ERCOT_*` variable. Account
usage before this project was $3.96 for the billing period, so the expected total stays under the $10 cap in D-018.

**D-023. No Railway config file in the repo.** Railway deprecated
`railway.toml` (it stops being read on 2026-12-01) in favour of
`.railway/railway.ts`, which needs a Node package installed to plan or apply.
For two small services that is not worth a second toolchain. `railway.toml` was
removed. The Dockerfile is auto-detected, and the remaining settings (start
command, restart policy, cron schedule, region) are stored on the Railway
services and listed with the exact commands in `docs/deploy.md`. Note for
later: `railway environment edit --service-config` reported "No changes to
apply" for these settings, so they were set through the GraphQL API
(`serviceInstanceUpdate`) instead.

**D-024. Builds are pinned to the Dockerfile with `RAILWAY_DOCKERFILE_PATH`, and
deploys use `railway up`.** `railway redeploy` twice rebuilt the logger with
Railpack and failed (harmlessly: the running deployment was untouched). The
latest logger deployment is a successful `railway up` build. See
`docs/deploy.md`.

**D-025. The first daily report will raise one expected alert.** Logging began
at 16:15 UTC on 2026-11-14, so the report for that date has about 93 of 288 base
cycles and trips the "under 95% of a full day" check. Reports from 2026-11-15
onward should be clean; a gap or shortfall after that date is real.

**D-026. ACIS is the second source for daily snowfall.** Used only for days
where the CLI report (via IEM) has no value, never to override a CLI value.
With it, every settled snow market outside the excluded Chicago December 2025
event reproduces (389 of 389). The settlement gate for Phase 2A is met for
last season's rules.

**D-027. Contract terms come from rule text first.** Period, station and strike
are parsed from each market's own rules when stated. A market whose rules name
a station that is not in `configs/stations.yaml` raises an error instead of
falling back to a default.

## 2026-11-15

**D-028. Logger hardened after the first night.** Every order-book stage
succeeded (851 of 851) but the market-snapshot call was rate-limited out 11
times: Railway's egress IP is shared and Kalshi limits by IP. Market snapshots
now keep the batches that worked, retries back off for up to about 50 seconds,
and pacing is 0.75 s per request. Redeployed 06:56 UTC.

**D-029. NBM comes from archived station text, by Range request.** Only the
01/07/13/19Z cycles carry the 24-hour snow percentiles, so only those are
pulled. Raw station blocks are kept verbatim per UTC day under
`data/raw/nbm/nbp/` with the S3 upload time of each file; the parsed table is
`data/interim/nbm/nbp_periods.parquet`. Availability time is the S3 upload
time when it is within 3 hours of the cycle, otherwise cycle + 2 hours.

**D-030. P2A pipeline built test-first, scoring last.** Order: composite model
with known-answer tests (single-period percentiles, Monte Carlo calibration,
copula correlation, alignment, no-lookahead) -> stage 1 forecasts with an
automated leakage check (0 violations in 41,723 rows) -> implementation
clarifications written into the pre-registration -> scoring code with the
registered synthetic runs (GO / NO GO / not GO as expected) -> real run.

**D-031. P2A result: CONDITIONAL; snow modeling is gated on P2B.** The market
was more accurate than the free NBM composite (D = -0.0103, CI excludes zero,
same sign in every registered variant); the naive taker strategy made +$508 on
33,653 contracts with an interval spanning zero and a perceived-vs-realized
edge correlation of 0.04. As registered: no Phase 4 snow model unless P2B finds
a specific NBM weakness. Priorities now: (1) ERCOT go/no-go (Phase 3),
(2) P2B, (3) keep logging for the prospective storm-window test P2A-S.

**D-032. A CLI value issued before its climate day ended is not final.** NWS
issues an intraday CLI ("valid today as of 5 PM") and IEM serves it until the
next-morning report replaces it; checking KXSNOWCITIES-26NOV15 on its last day
would otherwise have read Nov 15's 4 pm values as final. Such values, and any
day that has not ended, now count as missing in both sources. In history one
day is affected (KDCA 2026-02-21, final report never parsed by IEM); ACIS fills
it with the same 0.0, and replication is unchanged (389 reproduced, 0
contradicted). This season's rule text names stations as "City (KXXX)"; both
that and the old CLI product id are read. `settle-check --include-open` computes
markets that have not settled, without scoring them.

**D-033. First full logging day (2026-11-15) is clean after D-028.** 288 of 288
base cycles, no gaps, no alert. All 13 error rows that day (6 market-snapshot
429s, 4 trade fetches, 3 discovery) are before the 06:56 UTC redeploy; none
after. pm-weather has used $0.05 in its first 1.5 days of the billing period
(account total $4.14), in line with the ~$1 a month estimate.

**D-034. ERCOT client built and guarded; KXTXERCOTPEAK is not the target.**
`src/pmw/energy/ercot.py` (token + primary subscription key, 2.5 s pacing,
verbatim archive download) refuses to start outside a deployed Railway US
replica. Its tests use synthetic documents in the documented layout because no
real ERCOT response can be obtained before the `ercot-jobs` service exists; the
first probe run saves real ones to replace them. On the Kalshi side, every one
of the 1,334 settled KXTXERCOTPEAKD markets (78 operating days) parses, and
Kalshi's own expiration values reproduce every result under strictly-greater,
so replication reduces to matching our first-complete daily peak to Kalshi's
value. KXTXERCOTPEAK-27JAN01 (calendar-year 2026 peak, about 1.06M contracts)
settles on ERCOT's official settled peak, not the first report, has one
outcome, and is nearly decided (all strikes at 2 to 3 cents): it is context
for Phase 3, not a sample. Daily volume is concentrated in summer (median 18.9k
contracts per event, but 21 to 1,094 per day on Nov 10 to 14).

**D-035. Owner approved ERCOT credentials on a separate Railway service
(2026-11-16).** Option (a): Claude creates `ercot-jobs` and sets
`ERCOT_API_USERNAME`, `ERCOT_API_PASSWORD` and the primary
`ERCOT_PUBLIC_API_SUBSCRIPTION_KEY` from `.env` with `railway variable set`,
without printing values. The secondary key stays off Railway. `logger` and
`daily-report` never get ERCOT credentials.

**D-036. ERCOT settlement replication passes: 1,334 of 1,334.** NP6-346-CD was
backfilled on `ercot-jobs` (3,425 documents, 229 requests, 2017-06-29 to
2026-11-14), pulled with the logger's bucket credentials, and built locally.
Every settled KXTXERCOTPEAKD market reproduces; Kalshi's recorded values match
ours at their displayed precision (5 days are shown truncated or rounded). The
settlement gate (rule 6) is met for the P3A sample. NP3-565-CD forecasts are
backfilled for postings at 23, 05, 09, 13 and 16 CT only.

**D-037. Forecast backfill crashed once on bucket throttling; resumed.** At
02:45 UTC 2026-11-16 the NP3-565-CD backfill (at 2019-11) died when the Railway
bucket answered one upload with `SLOW_DOWN`; ERCOT itself was fine. ERCOT jobs
now retry bucket operations with backoff (2 s doubling to 60 s, 8 attempts).
Resumed at 04:01 UTC from 2019-11-01; documents already stored were skipped.

**D-038. P3A result: CONDITIONAL; ERCOT modeling is gated.** The Kalshi
KXTXERCOTPEAKD market was more accurate than probabilities from ERCOT's own
seven-day load forecast (D = -0.0110, CI excludes zero, same sign in every
registered variant). Not NO GO only because the 54-trade taker simulation made
+$261 (94% of resamples positive), with a negative perceived-versus-realized
edge correlation. Capacity in summer is adequate (median stressed day 37,855
contracts). As registered: no Phase 4 ERCOT model without a specific, documented
forecast weakness; next ERCOT step is a prospective test on live-logged books
through summer 2027 (P3A-S, to be registered). Both Phase 2 and Phase 3 now say
the same thing: the free public forecast is priced in.

**D-039. Kalshi account eligibility confirmed by the owner (2026-11-16).**
Kalshi support told the owner that no further emails are needed: eligibility is
decided by the site's geoblock and by completed identity verification, which the
owner has done. This removes a practical blocker for any future trading service.
It is not approval of live trading: rule 1 still requires the owner's written
approval here, and no strategy has passed a go/no-go gate (P2A and P3A are
CONDITIONAL). Research and logging use public endpoints and are unaffected.

**D-040. Owner starts Phase 4 modelling for ERCOT and snow (2026-11-16).**
After P2A and P3A came out CONDITIONAL, the owner decided to build models anyway,
following the nowcasting approach in a public write-up of a profitable Kalshi
hourly-temperature strategy (NGBoost distributional model on live observations
plus forecasts, log-odds blend with NBM, trading naive opening quotes). This
overrides the "documented forecast weakness" clause of the CONDITIONAL rule;
the rest of the discipline stands: models are trained on data before the test
period, chosen on a validation year, and scored once on a held-out period under
a pre-registered rule before any paper trading. ERCOT first (9 years of
actuals and forecasts already backfilled), then snow storm windows.

**D-041. ERCOT nowcast v1 beats the P3A baseline on validation by 20% (Brier).**
NP3-910-ER real-time load backfilled (3,455 days, 229 requests) and parsed
(early files are `48h_*` and 15-minute). LightGBM quantiles with conformal
calibration: validation Brier 0.072 against 0.090 for the P3A method, best at
every decision hour, gain growing through the day; intervals calibrated (81.5% /
95.5%). This licenses P4E (model vs Kalshi market), to be pre-registered before
any price is joined. See `docs/findings/2026-11-16-phase4-ercot-v1.md`.

**D-042. Kalshi liquidity incentives on our series, and the November volume
collapse (2026-11-16).** Prompted by the owner. Kalshi's public
`GET /incentive_programs` (no auth) lists every program: series, market, start
and end, `period_reward` in 1/10,000 dollar (1,000,000 = $100, checked against
the site), `target_size_fp` and `discount_factor_bps`. Snapshot saved in
`data/raw/kalshi/incentives/`. Facts, quotes and volume only, no model or
outcome joined:
- KXTXERCOTPEAKD had liquidity programs on 25 events between 2026-09-04 and
  2026-10-29, $50 per market per day, target 1,000 contracts. Usually a few
  strikes each day; the whole 19-strike ladder on Oct 22 to Oct 29 (about $950 a
  day). None active or upcoming today. KXTXERCOTPEAK (annual) has one now ($250
  per market per week); KXSNOWDAYS has 22 markets at $175 per market per week.
- Volume per KXTXERCOTPEAKD event (median contracts): September 41,966 without
  a program and 25,651 with one, October 16,500 and 16,275, November 1 to 15
  only 446 (none above 4,300). Incentive days did not trade more.
- Consequences: (1) P4E's sample has two quote regimes (incentive days and
  November's near-empty books), so P4E will report results with and without
  incentive days and with and without November, as registered strata. (2) Taker
  capacity outside summer and cold snaps is close to zero, so the tradable
  ERCOT season is June to September plus winter cold events; P3A-S should be
  powered on those. (3) When a program is on, quoting around a calibrated model
  (no maker fee on these series) earns a reward on top of the spread. That is a
  separate maker strategy, to be designed only after P4E. (4) Programs come and
  go without notice, so the live-inputs job logs `incentive_programs` daily.

**D-043. GitHub repo `ru-u/pm-weather` created private on 2026-11-16, to be
made public after a tidy pass** (owner: "start private then tidy then public").
Before the first public push: commit author email rewritten in all history to
the GitHub noreply address; Railway IDs and the names and spend of the owner's
other projects moved out of the tracked docs into the gitignored
`CLAUDE.local.md` (older commits still contain them, accepted as low risk since
none of it grants access); `docs/handoff.md` untracked and gitignored as a
session-only file. History was scanned for every value in `.env` and `keys.txt`
and for key-shaped strings: none found. Supersedes the "local only" note in
D-017.

**D-044. ERCOT nowcast v2 frozen for P4E: LightGBM with weather features
(2026-11-16).** NBM hourly temperature forecasts (2020-05 on) and ASOS observations
for five Texas stations, zone-weighted by trailing load share, joined on
availability. Validation Brier 0.0710 against 0.0721 for v1 (paired weekly
bootstrap CI [0.0005, 0.0017]), better at every decision hour, but no better on the
hottest 20% of days and slightly worse in summer: ERCOT's forecast already carries
the weather. NGBoost (normal, Laplace, t), XGBoost quantiles and three log-odds
blends (cross-fitted) did not beat it at every hour, so none is kept. The fitted
model is frozen with its sha256 in `docs/findings/2026-11-16-phase4-ercot-v2.md`;
the next step is P4E, registered before any price is joined.

**D-045. P4E is CONDITIONAL (2026-11-17).** The frozen ERCOT nowcast did not beat
the Kalshi mid on accuracy (D = -0.0053, 95% CI [-0.0175, +0.0086]); a naive taker
using it was profitable on 47 trades. Next: the prospective paper test P4-paper,
registered first. Full entry private (sha256 `d46f3e7538b33d4760c8b2ece93dfa3c04cee14931e152bad602ce51684b4e2e`).

**D-046. Live ERCOT inputs run in a new cron service `ercot-live`, not in
`ercot-jobs` (2026-11-17; the owner delegated the choice: "weigh the benefits of
each and make a decision").** Facts: ERCOT's public dashboard
(`/api/1/services/read/dashboards/supply-demand.json`) needs no key, answered from
the laptop, and holds the current day at 5-minute resolution; NBM bulletins (AWS)
and Kalshi incentive programs are public too. Only the hourly NP3-565-CD posting
needs ERCOT credentials. `ercot-jobs` is the one-shot runner whose start command is
swapped for each backfill; turning it into the cron would stop live logging during
every backfill, silently. A separate service keeps live snapshots and backfills
independent, at the same cost (both are billed per second of runtime). The extra
credential copy is avoided by setting `ercot-live`'s ERCOT variables as Railway
references to `ercot-jobs`' (`${{ercot-jobs.ERCOT_API_USERNAME}}` and so on), so
the values are stored and rotated in one place. `logger` and `daily-report` still
hold no ERCOT credentials; the daily Kalshi incentive snapshot goes in
`daily-report` (public endpoint). Note: P4-paper can rebuild model inputs from the
archives afterwards (as P4E did), so `ercot-live` is not on its critical path; it
measures what the live dashboard shows against the archived telemetry the model
was trained on, and is the input feed any live trading would need.
Implementation note (2026-11-17): the daily incentive snapshot runs in
`ercot-live` (its first run of each UTC day) instead of `daily-report`, so
`daily-report` did not need a redeploy; the endpoint is public either way.
`ercot-live` deployed 2026-11-17 04:37 UTC, schedule `5,35 * * * *`; first run
succeeded (see `docs/deploy.md`).

**D-047. P2B: no documented NBM snowfall weakness; NBM enters the snow model
unrecalibrated (2026-11-17).** Across 13 snow stations and 133,665 forecast cases
(1 to 3 climate-day windows, leads 1 to 7 days, winters 2021-22 to 2025-26),
NBM's composite probabilities beat station climatology by 0.21 to 0.44 in Brier
skill on the held-out winter. Development winters show too much measurable snow
at longer leads and some overconfidence at 1 to 2 inches, but these patterns
shift with NBM version and winter: a logistic recalibration fitted on 2021-25 did
not improve 2025-26 (dB = -0.0001, CI [-0.0017, +0.0014]). With P2A (the market
beat this composite), the snow edge, if any, has to come from information NBM
lacks during a storm (observed snowfall, HRRR, snow-to-liquid ratio, timing).
Next: a storm-window nowcast plan before building. See
`docs/findings/2026-11-17-p2b-result.md`.

**D-048. Snow nowcast data choices, and a CLI parser fix (2026-11-17).** The
nowcast's data and feature choices (HRRR from the AWS Zarr archive, read through
`pmw.weather.hrrr_zarr`; ISO-week bootstrap blocks) are private until P4S-paper is
evaluated. Public part: the CLI text parser marked a report intraday only on "VALID
TODAY AS OF". Boston and Providence used "VALID AS OF 0500 PM" from 2021-11 to
2024-02, and Austin and Dallas issue a "VALID AS OF 0740 AM" report, so 2,448
intraday reports were read as finals. The parser now accepts both forms, and a
report issued before its climate day ends is never treated as final. After the
fix, first finals are issued 0.35 to 5.1 hours after the day ends (median 1.0 h).
Settlement check: 394 reproduced, 0 contradicted. Full entry private (sha256
`68eded817b135416439b5faad478fb0965267627f2e406383dcf0033d4139b25`).

**D-049. Snow nowcast v1 chosen on the 2024-25 validation winter (2026-11-17).**
Candidates were fitted on winters 2021-22 to 2023-24 and compared on 2024-25 only;
the chosen model beat the P2A composite in every lead band on validation. Full
entry private (sha256 `961f8b4cf9fbbfd62102d9ad668214b2d2c388f9465519633d9482f2ca113ba2`).

**D-050. P4S-T: CONFIRMED; snow nowcast v1 frozen (2026-11-17).** Frozen model
sha256 `78867cd2f1abd34c34dbf344f59ee4fd14eb39d6c99c16422c6e87294f012b93`. P4S-T,
run once on 2025-26: D = Brier(composite) − Brier(model) = +0.0081
[+0.0057, +0.0109]. P4S-paper evaluates on or after 2027-05-15. Full entry private
(sha256 `c93db483dcfdc0f9f9dc20ed8c4bebc49a3b930f7a604599aa307c04915a93da`).

**D-051. Outcome-based window selection found in the snow nowcast training data
(2026-11-17, post hoc).** The candidate-window rule admitted some windows because it
snowed, not because snow was forecast. P4S-T's result holds on forecast-selected
windows only (D = +0.0075 [+0.0053, +0.0102]) and stands as recorded. Full entry
private (sha256 `2a6da5ae42d20ca494d9a1a555729331335f4af90afda38c91b59819b09b9377`).

**D-052. P4S-paper uses snow nowcast v1.1; v1 becomes a secondary arm
(2026-11-17).** v1.1 is v1's configuration fitted only on windows selected by the
forecast. Frozen model sha256
`d7c816dce2915a83126572ae2ce4a2822918c1daeaf36405ad56f9c574080c64`. The amendment
was made before any P4S-paper sample market opened. Full entry private (sha256
`0980fbe77a849c6bdc1cc4af9285c8fb07b523e0a0a315d074354c40029fb2d6`).

**D-053. Repository split into a public research repo and a private edge repo
(2026-11-17, owner decision).** The repository is public and people are finding
it, so the parts that would reveal where a trading edge might be move to a private
repository: the snow nowcast (code, features, findings), the P4E and P4S scoring
and execution rules, the full Phase 4 preregistration texts, and decision entries
D-045 and D-048 to D-052. They are committed here by sha256 (`docs/commitments.md`)
and revealed after each evaluation. Everything else stays public: logging,
settlement replication, data pipelines, the composite and ERCOT models, P2A, P2B,
P3A and their results. The private package plugs in through Python entry points
(`pmw.plugins`); this package never imports it. Live trading, when approved, is
deployed from the private repository only; the logger services stay on this one.
Published history was not rewritten: a secrets scan of all 71 commits (gitleaks
and a check of every value in `.env` and `keys.txt`) found nothing, and the
commits that held the private material had never been pushed.

**D-054. P2A-S scoring code, and when P2A-S is scored (2026-11-17, owner
decision on timing).** P2A-S, registered with P2A, is now implemented in
`pmw.eval.p2as` and reuses P2A's composite, observation set, Brier difference,
taker summary and decision rule unchanged. Only the quote source is new: logged
books (latest at or before the decision time, at most 10 minutes old), logged
trade volume for sizing, and fills by walking the book. P2A's `score_all` gained
an optional `simulate` argument for this; P2A's own path is untouched and its
known-answer tests still pass. The registered text says P2A-S is scored "once at
least 12 storm events in at least 8 calendar weeks have settled". The owner chose
to score it once at the end of the season, on or after 2027-05-15 (the same date
as P4S-paper), on every sample market settled by then. If the gate is not met by
then, the sample carries over to the next winter. The alternative was to score
as soon as the gate was crossed, on a smaller sample. The other clarifications
(series, which markets count as logged live, events, quotes, volume, fills) are
in `docs/preregistration.md` under P2A-S. All were written before any sample
market opened. Tested on synthetic books (GO and NO GO known answers; same D as
P2A when the books match the candles) and run end to end with `--dev` on
KXSNOWCITIES-26NOV15, which is outside the sample: 100 forecast rows, no leakage,
30 with a logged book, none two-sided.

**D-055. ERCOT paper trading starts now, during the P4-paper sample (2026-11-17,
owner decision).** The owner wants trading experience well before P4-paper is
scored in October 2027, starting with live paper trading of the frozen ERCOT
nowcast (D-044) and P4E's taker rule. The paper trader decides at each registered
decision time from inputs public at that moment and fills against the live book;
no order is sent. Its daily P&L is visible, which breaks P4-paper's rule that only
data-health counts are looked at before the evaluation. To keep P4-paper honest:
(1) the frozen model and the trading rule stay unchanged; (2) if either is changed
for any reason, P4-paper's sample ends on the last operating day before the change
and is scored on those days only, on the original date; (3) the paper trader's
results are reported separately and never substitute for P4-paper's. P4-paper
itself is still scored from logged books and inputs rebuilt from the archives,
exactly as registered. A tiny live pilot will need its own registered rules and
the owner's written approval in this file.

**D-056. Trading service for Kalshi's demo exchange (2026-11-17).** The
authenticated trading service is built in the private repository (D-053), apart
from every logger (hard rule 2). It signs requests with the owner's key type
(Ed25519), places immediate-or-cancel limit orders, enforces contract and dollar
caps rebuilt from the exchange's own positions, and has a kill switch that
cancels every resting order. An order whose outcome is unknown (a timeout or a
server error) trips the kill switch by itself. It talks to the demo exchange
unless it is given a live-approval decision from this file, which does not exist
yet. Kalshi's current docs differ from what this project assumed (rule 10):
order writes moved to the V2 endpoint `/portfolio/events/orders` and the old one
returns 410; V2 orders quote only the YES leg; and the docs do not say whether a
fill's `fee_cost` includes the rounding fee. The first demo fills are
reconciled against `pmw.markets.fees` (trade fee and trade-plus-rounding fee
both compared) before any paper P&L is trusted to the cent. Demo credentials are
separate from production ones and live only in the private repository's `.env`.

**D-057. Live trading approved for smoke tests only (2026-11-18, owner
decision).** I approve testing the trading service (D-056) on the real
exchange. Scope: `pmwe trade-smoke` only. That means one post-only bid for 1
contract at the lowest price (listed, then canceled), a kill-switch check that
sends nothing, and one immediate-or-cancel order for 1 contract at the best ask,
reconciled against `pmw.markets.fees`. Limits: 1 contract per order and per
market, at most $5 at risk, 10 orders a day, only the series under test. No
strategy orders; the ERCOT pilot needs its own registered rules and approval.
Written into this file by Claude Code on the owner's explicit instruction in
session ("yea go on", 2026-11-18).

**D-058. Smoke test on the real exchange passed (2026-11-19).** Run under D-057
on `KXTXERCOTPEAKD-26NOV19-T56500`. A post-only bid for 1 contract at $0.01 was
accepted, listed and canceled (`reduced_by` 1.00). With the kill switch engaged,
the executor sent no order. An immediate-or-cancel buy of 1 YES at the $0.70 ask
filled in full at $0.70. Kalshi charged a fee of $0.014700, equal to
`pmw.markets.fees` to the cent (0.07 x 0.70 x 0.30, no rounding up), and cash
moved by exactly $0.7147. That answers the open question in D-056: on this fill
`fee_cost` is the trade fee, and the rounding fee was zero. The paper book walk's
taker fees are therefore right. Maker fees are still unchecked. The position
(1 contract) is held to settlement. No further real orders are covered by D-057
beyond reruns of the same smoke test.

**D-059. Bucket reads retry transient errors (2026-11-27).** The 13:55 CT
`paper-ercot` run on 2026-11-27 crashed while syncing its inputs: one GetObject
returned HTTP 408 ("RequestCanceled") and nothing retried it. The run stopped
before any decision, so no paper fill was made or lost for that run, but that
decision time is missing from the paper record. `Storage.read_bytes` and
`read_parquet` now retry an `OSError` up to 4 attempts with 1, 2, 4 s backoff;
a missing file is raised at once and writes are not retried. This is plumbing
only: the frozen model, features and decision rule are unchanged, so it does not
end P4-paper's sample under D-055. The missed run is not re-run off schedule.

**D-060. ERCOT review: fail-closed loss stop, extra paper arms, no new model
(2026-12-01).** A review after the first two weeks of ERCOT paper trading
(D-055) led to four changes, all in the private repository (D-053) and none
deployed yet. (1) The pilot order layer's loss stop read a local ledger file and
a public results call, so missing results or a lost file could leave it open. It
now rebuilds the ledger from the exchange's own record of its orders and counts
any fill without a result two days after its event date as a total loss; the
size caps in the draft rules were cut. (2) A challenger to the frozen ERCOT
nowcast (D-044) was tested by a three-fold walk-forward on days up to 2026-08-27,
with the selection rule written before any fit. No candidate beat v2's own
recipe, so there is no new model; the feature and recalibration changes proposed
by the review made it worse or did nothing. The same test showed the frozen fit
is stale: on 2026-01-01 to 2026-08-27 v2's recipe trained to 2024 beat the fit
trained to 2023 by 0.0022 Brier (95% interval [0.0010, 0.0037]). A refit of the
unchanged recipe on days to 2026-08-27 was frozen as a separate model for paper
testing only. (3) Extra paper arms were built to run beside the primary arm; they
are decided after the primary's record is written and cannot change it. (4) The
2026-11-30 loss finding was corrected on one point about which inputs the live
dashboard feeds. The frozen model, the P4-paper rule and P4-paper's sample are
unchanged, so D-055's condition holds. After the owner read them, the pilot rules
and the arms' registration were frozen the same day (private commit `94f5bf4`;
hashes in `docs/commitments.md`, published before the arms are deployed and
before any pilot order). The text for a further study is still a draft. This
entry authorises no order on any exchange.

**D-061. Extra ERCOT paper arms deployed; no real-money trading until a paper
test shows an edge (2026-12-01, owner decision).** The `paper-ercot` service was
redeployed at 21:57 UTC from private commit `7d222b8` with the four extra paper
arms of P5-paper (registered text and the refitted model's hash are in
`docs/commitments.md`, published in commit `6585b7a` before this deployment).
P5-paper's sample starts with operating day 2026-12-02. The primary arm, the
frozen model and the P4-paper rule are unchanged (D-055). The owner decided
against starting the ERCOT pilot: real money is used only when a registered
paper test gives reason to think there is an edge, and the rule the pilot would
mirror has been losing on paper. The pilot's frozen rules and a later amendment
that lowers its size (both hashed in `docs/commitments.md`) stay unused; the
service holds no Kalshi key and no pilot flag, so it cannot send an order. Work
goes into the model instead: each change is tested as a challenger, first by
walk-forward on days before the first Kalshi market (as in D-060), then as a
paper arm registered before it starts.

**D-062. ERCOT nowcast v3 chosen by a second round of challengers; it runs as a
paper arm (2026-12-01).** Six changes to v2's recipe were tested by walk-forward
on days up to 2026-08-27 (2024-01-01 to 2026-08-27 as test, 4,845 rows), under a
rule committed before any fit. Two passed at the registered 99.2% level and
improved further together: the chosen recipe scores 0.0683 against 0.0696 for
v2's recipe refitted once a year, better by 0.0012 Brier (95% interval [0.0006,
0.0019], about 1.8%). The other four changes did not pass. The gain is small
next to the market's lead in P4E, and whether it shows against the market can
only be seen prospectively, so v3 is tested as one more paper arm (P6-paper),
registered and hashed in `docs/commitments.md` before it is deployed. The recipe
includes a fixed refit schedule; each later fit is mechanical, uses no Kalshi
price, and is hashed in a private append-only log before it serves. The recipe's
details, the per-candidate results and the registration text are private until
P6-paper is evaluated (D-053). The frozen v2, the P4-paper rule and the earlier
arms are unchanged. Also on 2026-12-01: two more public ERCOT archives
(NP6-345-CD and NP4-190-CD, from 2017-06) are being backfilled for the next
round; parsers and table builders are in `pmw.energy` (`pmw ercot-build
--extras`). No order is authorised by this entry.

**D-063. Paper service: one crashed run on a new image, fixed; the v3 paper arm
is deployed (2026-12-01).** The image deployed at 21:57 UTC (D-061) crashed on
its first scheduled run, the 16:55 CT run on 2026-12-01 (22:58 UTC): the run
command imported the pilot's order code even with the pilot switched off, and
the paper image does not install that code's signing dependency. The run stopped
at import, before any decision, so no paper fill was made or lost, but the 17 CT
decision time of 2026-12-01 is missing from the paper record. That decision time
is outside P4-paper's primary rule; the day's primary decisions had all run on
the previous image. As in D-059, the missed run is not re-run off schedule. The
order code is now imported only when the pilot flag is set, with tests for the
path that failed, and the fixed build was run in an environment built the way
the image is (a replay of an earlier decision time, extra arms included) before
it was deployed. The service was redeployed at 23:07 UTC from private commit
`0d1f409`, which also adds the v3 arm of P6-paper (D-062; its registration and
the model's hash were published in commit `b1c51e1`, before this deployment).
P5-paper's and P6-paper's samples both start with operating day 2026-12-02. The
service still holds no Kalshi key and no pilot flag. This is plumbing: the
frozen model, its features and the P4-paper rule are unchanged, so D-055's
condition holds. Lesson for later deployments: test a new image's run command in
an environment built like the image, not in the development environment, before
its first scheduled run. No order is authorised by this entry.

**D-064. ERCOT nowcast v4 chosen by three more rounds of challengers; it runs as
a paper arm (2026-12-02).** Eight more changes to the model's recipe were tested
by the same walk-forward (days up to 2026-08-27; test 2024-01-01 to 2026-08-27,
4,845 rows), in three rounds, each under a rule committed before any of its fits
(hashes in `docs/commitments.md`; round 5's was published before its inputs had
finished downloading). One change passed at its round's registered 97.5% level:
the chosen recipe scores 0.0674 against 0.0683 for v3's, better by 0.0009 Brier
(interval [0.0004, 0.0015], about 1.35%). The other seven did not pass, and the
rules for combining rounds left the one change as v4. Sixteen candidates have
now been tried on the same test days and each interval corrects only for its own
round, so this table is weak evidence: v4 is tested as one more paper arm
(P7-paper), registered with the first fit's hash in commit `2f3265f` before it
was deployed. As with v3, the recipe has a fixed refit schedule and each later
fit is hashed in a private append-only log before it serves; the recipe's
details, the per-candidate results and the registration text are private until
P7-paper is evaluated (D-053). The paper service was redeployed at 01:58 UTC on
2026-12-02 from private commit `1a9f17e`, after the build was run in an
environment built the way the image is (D-063's lesson); P7-paper's sample
starts with operating day 2026-12-02, the same day as P5-paper's and P6-paper's.
The service still holds no Kalshi key and no pilot flag, and the frozen v2, the
P4-paper rule and the earlier arms are unchanged, so D-055's condition holds.

Also recorded here:

- **PP**, a paper study of ERCOT order books late in the operating day, is
  registered (hash in commit `ef30532`). It reads only logged books and is
  evaluated once, on or after 2027-02-07.
- **Data.** The backfills of NP6-345-CD (actual load by weather zone, 3,470 days)
  and NP4-190-CD (day-ahead settlement point prices, 3,472 postings) from
  2017-06 are complete and parse without an unreadable file; the weather-zone
  totals match the forecast-zone table within 0.01 MW on every hour. A wider
  station set (`configs/ercot_stations_wz.yaml`, 14 stations over the eight
  weather zones) has its bulletins and observations pulled for research; the
  live collector and the paper service still use the five-station set.
- **One live decision without forecast features.** At the 10 CT decision of
  2026-12-01, NOAA had posted the bulletin cycle the features use too late (the
  13Z cycle came 2.6 hours after its issue time, the next two later still), so
  the weather forecast features were empty for every model at that decision and
  the two cycles are not in the live snapshots. It is the only such decision of
  the 69 made since 2026-11-18. Nothing is changed or re-run: a model sees an
  empty feature as it would in the historical data, where 0.7% of the test rows
  have none.

No order is authorised by this entry.

**D-065. ERCOT round 6 of challengers: nothing passed, v4 stays the newest recipe
(2026-12-02).** Two more changes were tested against v4's recipe by the same
walk-forward, under a rule whose hash was published (commit `36e1229`) before any
of the round's features was computed. Neither passed at the registered 97.5%
level: one was indistinguishable from v4 (better by 0.0001 Brier, interval
[-0.0001, +0.0003]) and one was worse (by 0.0008, interval [-0.0016, -0.0001]).
There is no v5. One clarification was made before any feature was computed and
is logged with the result: a bulletin element changed units between NBM versions
in September 2020, and the earlier values were put on the later unit. Eighteen
candidates have now been tried in six rounds on the same test days and three
have passed; the last ten produced one pass. Further rounds on these days with
the inputs on disk would mostly add multiple-testing risk. The next model work
is therefore on new information (more of ERCOT's forecast postings, or a second
weather model), not on more features from the same inputs, and the evidence
against the market comes from the registered paper arms. For this round the forecast parser learned to keep the weather-zone columns
of NP3-565-CD (`forecast_wz_hourly.parquet`, `pmw ercot-build --extras`). No
order is authorised by this entry.

**D-066. Found: one model input is computed differently live than in training
(2026-12-02). Nothing is changed yet; the owner decides.** `rev_rel`, a feature
of every ERCOT nowcast version, is ERCOT's revision of its forecast peak since
the previous posting on file (`pmw.models.ercot_peak.build_dataset`). The
historical archive holds five postings a day (23, 05, 09, 13 and 16 CT, D-035's
storage limit), so in training the previous posting is four to seven hours
older. The live collector saves every hourly posting (since 2026-11-15), so
live, and in any table rebuilt from the archive for those days, it is one hour
older. Measured on all 69 decisions the paper service has made (2026-11-17 to
12-01), from its saved feature rows and the postings, with no book, price or
outcome read: the live value is about a quarter of the trained one in size
(mean absolute 0.0011 against 0.0045) and correlates 0.24 with it. The effect on
the frozen v2's probabilities over a 500 MW strike ladder is small: the mean
absolute change per strike is 0.0006 to 0.0035 by decision hour, one strike of
one decision (2026-11-25, 06 CT) moves by 0.10, and no other strike moves by
more than 0.05. P4E's sample (to 2026-11-13) is not affected. P4-paper's sample
and every paper arm are, alike and since their first day. The 2026-12-01 review
checked levels and missing values of the live inputs and did not catch this.
Options: (a) define the feature on the five slot postings wherever it is
computed, which restores the trained input for every arm from the fix onward and
makes the registered scorer compute it that way for the whole sample; (b) leave
it, so the live record and the scorer stay as they are and the models keep
seeing a near-constant input. Either is a logged deviation for P4-paper, whose
frozen model and rule are untouched in both. Until the owner chooses: no
posting other than those five slots is added to the historical archive (it
would move the trained definition too), and the quarterly refits due
2027-01-01 wait on the choice, because their calibration year contains both
kinds of day. No order is authorised by this entry.

**D-067. D-066 resolved: the forecast revision input is defined on the slot
postings everywhere (2026-12-02, owner decision).** The owner chose option (a).
`rev_rel` is now the revision since the previous posting at one of the five slot
hours (23, 05, 09, 13, 16 CT), whatever else is on file (public commit `8dcafd2`,
with a test that fails on the old code). Rebuilt training rows are identical to
the saved modelling dataset (checked on 2017-07 to 2019-12 and 2023-01 to
2026-08-27), so no frozen model, walk-forward result or registered P4E result
changes. Replays of 2026-12-01 00 and 10 CT in an environment built like the
image now serve the trained values (-0.0091 and +0.0175, against 0.0009 and 0.0000
before). The paper service was redeployed at 06:04 UTC from private commit
`3917663` with the public package pinned to `8dcafd2`; the first decision with the
fix is 06 CT on operating day 2026-12-02 (12:00 UTC); the 00 CT decision of that day ran on the
previous image, with all six extra arms recorded. Deviation for P4-paper, logged here as its registration requires:
its frozen model and rule are unchanged, but its scorer rebuilds inputs from the
archive with the fixed definition, so for operating days 2026-11-18 to the
deployment its probabilities can differ slightly from the live record (D-066:
mean change per strike 0.0006 to 0.0035, one strike of one decision by 0.10). The
same holds for every paper arm. From the deployment on, the live record and the
scorer agree. Archiving the other hourly postings of NP3-565-CD is now safe for
the model and is the next data job. No order is authorised by this entry.

**D-068. ERCOT round 7 of challengers (changes to the fitting): nothing passed,
v4 stays the newest recipe (2026-12-02).** Four changes to how the model is
fitted were tested against v4's recipe by the same walk-forward, under a rule
whose hash was published (commit `3461b62`) before any fit; the round was asked
for by the owner. None passed the registered 98.75% level. Two were slightly
better on average but inside their intervals (by 0.00007 and 0.00008 Brier), one
changed nothing, and one was clearly worse (by 0.0015, interval
[-0.0026, -0.0005]). There is no v5. Twenty-two candidates have now been tried in
seven rounds and three have passed. Together with D-065 this covers both the
inputs on disk and the form of the model; the remaining model work is new
information, starting with the hourly ERCOT forecast postings, which D-067 made
safe to archive. No order is authorised by this entry.

**D-069. ERCOT round 8: the full hourly forecast archive and a neural network
challenger (2026-12-02, owner decision).** The owner asked for a deep-learning
model and chose to pair it with new information rather than run it on the inputs
already tested. Two steps. (1) `ercot-jobs` started 2026-12-02 on every posting
of NP3-565-CD from June 2017 (`pmw ercot-backfill np3-565-cd 2017-06-01
2026-12-01`, no hour filter; files already in the bucket are skipped), about
4 GB more than the five daily slots kept since D-035. D-067 made this safe for
every trained input. (2) Round 8's selection rule was written and committed
before any round-8 fit or feature build (hash in `docs/commitments.md`). It
names three candidates against v4's recipe in the same walk-forward: revision
features from the hourly postings, a neural network that reads each day's
hourly curves, and a fixed average of that network and v4. The network is tuned
on years before the test period only, and its code is developed on days up to
2023-12-31 before any test day is scored. Before any candidate runs, v4's rows
rebuilt from the larger archive must equal the rows of its frozen fit. PyTorch
is an optional extra of the private package; the paper image is unchanged. No
order is authorised by this entry.

**D-070. ERCOT round 8: a blend of v4 and the neural network passes and becomes
v5; one logged deviation (2026-12-03).** The full hourly archive of NP3-565-CD
is on file (82,606 postings from June 2017, against 17,181 before), and the
forecast tables were rebuilt from it. Rows of the postings already on file are
identical in the new tables (`forecast_spread_hourly.parquet` is new: the
number, mean and spread of ERCOT's load models per posting and hour).
Deviation, by owner decision: the round's precondition failed on float rounding
only. One of v4's columns rebuilt from the bigger tables differs from the
frozen rows in 3,959 of 16,712 rows by at most 4.4e-16 (4 units in the last
place), because pandas' grouped mean of the same six values rounds differently
on a bigger table. Postings, rows and every other column are bit-identical,
and v4's features in the round come from the frozen rows. The rule said stop;
the owner chose to log it and run. The check that refitted v4 equals its saved
rows stayed exact and passed. Result, against v4's recipe (Brier 0.06740) at
the registered 98.33% level: the revision features from the hourly postings
were slightly worse (by 0.0002, interval [-0.0004, +0.00002]); the network alone
was not distinguishable (worse by 0.0005, interval [-0.0026, +0.0015]); their
fixed average with v4 passed (better by 0.0016, interval [+0.0005, +0.0026],
Brier 0.06584, better in 8 of 11 quarters). The average is v5. It is fitted once
on days to 2026-08-27 and tested only prospectively as a registered paper arm
beside v4's. Twenty-five candidates have now been tried in eight rounds and
four have passed; the interval corrects for this round's three only. This is
evidence about the models, not about the market. No order is authorised by
this entry.

**D-071. ERCOT nowcast v5, first fit frozen (2026-12-03).** Rule 5 of round 8
(D-070): v5 is fitted once on days to 2026-08-27 and tested only prospectively.
v5 is the plain average of two parts. The first is v4's first fit, unchanged
(its hash was published with D-064 and was checked again before this fit). The
second is the neural network, fitted by v4's windows (train to 2025-08-27,
calibrate on the year to 2026-08-27) on the rows of v4's first fit plus round
8's hourly columns. The network is frozen as one array file (the weights of
each seed, the scaling constants and the calibration shift; no pickled code
object), whose bytes depend only on its contents, and its rows are kept
beside it. Both hashes are in `docs/commitments.md`, published before any
prospective day is scored. The fit was run twice from the same commit and gave
the same bytes both times, and the frozen file reloaded gives the fitted
quantiles back exactly. Before v5 can run as a paper arm, the network's
forward pass is to be copied to NumPy and checked against the frozen weights
(the paper image carries no PyTorch), its live inputs built and replayed
against past decisions, and its paper arm registered and hashed. No order is
authorised by this entry.

**D-072. ERCOT nowcast v5 registered as a paper arm (P8-paper) (2026-12-04).**
The three steps D-071 named are done:

- **The network's forward pass is copied to NumPy.** On every row the network
  was fitted on, it matches the PyTorch model within 1.1e-7 in the predicted
  log ratio. The paper image needs no new dependency.
- **The live inputs are built from what is public before each decision time.**
  The posting archive the service already syncs gives the forecast inputs, the
  ERCOT dashboard gives load so far and the previous day's load, and the
  bulletin snapshots give the weather. The archived load report used in
  training is a 2-day report and never holds those two days live, so the
  dashboard stands in for it, as it already does for v2's intraday features.
- **A replay of the 63 paper decisions of 2026-11-18 to 2026-12-03 found every
  input** at each decision that had a quotable book. The v4 arm's stored
  probabilities came back exactly, so the replay saw what the service saw.
  Building the load inputs from the dashboard rather than the archive moved v5's
  probabilities by at most 0.005. The live weather bulletins were identical to
  the archived ones used in training.

P8-paper registers v5 as one more paper arm. It takes P7-paper's rule, decision
times and scoring date, and a bar for seven arms beside the primary. It is
committed in `docs/commitments.md` before the arm is deployed. v5 is refitted on
v4's dates. Each fit of the network is hashed in a private append-only log
before it serves, and v4's half is only ever paired with the network of its own
refit date. The replay computed no outcome, score or P&L of v5 for any day after
2026-08-27. The frozen v2, the P4-paper rule and the earlier arms are unchanged,
so D-055's condition holds. The arm's deployment and first sample day are
recorded below when it is deployed. No order is authorised by this entry.

- 2026-12-04: the paper service was redeployed at 01:03 UTC from private commit
  `3d5b7c6`, with the image's public package pinned to `a2eabb2`. The build was
  first run in an environment made the way the image is: no PyTorch, every
  arm's model on in a replay of a past decision, and the same v5 probabilities
  as the development environment. P8-paper's sample starts with operating day
  2026-12-04. The service still holds no Kalshi key and no pilot flag.

**D-073. Daily-high temperature markets: study T1 registered (2026-12-16).**
Kalshi lists daily-high temperature markets for many US cities, and Polymarket
lists them for about 46 cities worldwide. A separate research session tested
Polymarket's daily highs against a public day-ahead forecast, the observed
running maximum and an intraday nowcast over 2026-12-05 to 12-15, and the market
was more accurate than all three. That matches P2A and P3A, so a public-forecast
model is not tried again here. T1 asks a different question about these
markets. Its text is private (D-053). Its sha256 is in `docs/commitments.md`, published
before any price of its sample was downloaded. It is run once, and its result
is recorded under Results in `docs/preregistration.md`. Paper only: no order is
authorised by this entry.

**D-074. `ercot-live`: an ERCOT outage no longer fails every run (2026-12-17).**
From 13:37 UTC on 2026-12-17 ERCOT's archive API timed out on every call to
`/archive/np3-565-cd` (6 attempts of 60 s each). Each `ercot-live` run then exited
1, and Railway sent a crash email every 30 minutes. NP3-565-CD is the first
archive in the loop, so the failure also skipped NP3-910-ER and NP6-346-CD. The
dashboard, NBH and incentives parts kept saving. Two changes, in
`pmw.energy.live.refresh_archives`: each archive is refreshed on its own, and a
failure caused by ERCOT being unavailable (timeouts, dropped connections, 5xx,
429, after the client's retries) is recorded as `degraded` and the run exits 0.
The outage start is kept in `live/ercot/archives_outage.json`. When an outage
reaches 6 hours the run exits 1 once (one email per outage), and the file is
removed on the first full success. Any other archive failure (a parse error, 401
or 403, a bucket error) still fails every run. Each run looks 1 to 3 days back, so
the first run after an outage catches up; a longer outage is filled with
`ercot-jobs` backfill. Data collection and features are unchanged.

**D-075. ERCOT nowcast v5: study C1 registered (2026-12-19, owner decision).**
P8-paper scores v5 against the market on or after 2027-10-15, and the owner did
not want to wait that long for a first answer. v5 was fitted on days to
2026-08-27 and its paper sample starts with operating day 2026-12-04 (D-071,
D-072), so operating days 2026-08-28 to 2026-12-03 are days on which v5 has never
been scored. Kalshi prices exist for them: hourly candles to 2026-11-13 (as in
P4E) and logged books from 2026-11-14 (as in P4-paper). C1 asks whether v5 makes
money after fees on those days when it is restricted to its most confident
trades, and whether that is more than a rule with no model makes. The idea came
from v5's paper fills since 2026-12-04, which are not in C1's sample and are
never pooled with it; C1's text says so. Its text is private (D-053). Its sha256
is in `docs/commitments.md`, published before any price of its sample was joined
to a v5 probability or an outcome. Its implementation clarifications (code and a
dry run with no price loaded) are hashed in the same way before it runs. It is
run once, and its result is recorded under Results in `docs/preregistration.md`.
P8-paper and the other paper arms are unchanged. Paper only: no order is
authorised by this entry.

**D-076. C1 is GO (2026-12-20).** C1 (D-075) was run once on 2026-12-20, after its
registration and its implementation clarifications were hashed and published.
It passed every condition of its registered rule, narrowly: +13.0c per contract
after fees on 60 trades on 32 operating days, interval [+0.5c, +27.3c], above a
model-free rule by +13.7c [+0.1c, +29.8c]. Both price regimes were positive.
Settlement replication was 1,695 of 1,695, and the leakage checks 0 / 0 / 0. As
registered, the rule is next registered as a prospective paper arm on live
books, with an evaluation date months away. The result goes to the owner, who
decides whether it is enough for a tiny pilot. The registered paper arms and
their rules are unchanged. Details private (D-053). No order is authorised by
this entry.

**D-077. P9-paper registered: C1's rule as a prospective paper arm (2026-12-20,
owner decision).** As C1 registered for a GO (D-076), its rule is now tested
prospectively on live books, operating days 2026-12-20 to 2027-03-31, scored once
on or after 2027-04-15. The paper service is not changed or redeployed. The arm
is computed from the observations and books the v5 arm (P8-paper) already saves
at each decision, by a private command that also shows the running record. Days
already seen (C1's sample and 2026-12-04 to 2026-12-19) are not in the sample.
Its text is private (D-053). Its sha256 is in `docs/commitments.md`, published
before operating day 2026-12-20 began. The owner also chose to draft a tiny live
pilot of the same rule. That needs its own registered rules and the owner's
written approval in this file before any order. Its orders are never part of
P9-paper's record. No order is authorised by this entry.

**D-078. ERCOT pilot 2: rules frozen; not yet approved (2026-12-20, owner
decision).** The owner chose to run a small live test of C1's rule beside
P9-paper (D-077), mainly to learn whether real orders fill at the depth the paper
record assumes. Its rules are private (D-053). They set caps in code, a
pessimistic loss stop counted from the exchange's own records, a kill switch and
an end date of 2027-03-31. Their sha256 is in `docs/commitments.md`, published
before any approval entry or order. Before approval: the order code is switched
to this rule and tested against P9-paper's computation, run end to end on
Kalshi's demo exchange, and run in an environment built like the paper image
(D-063). Approval then is a separate entry whose first line contains "Live",
"approved" and "pilot", naming the deployed private commit. The 2026-12-01 pilot
rules stay unused. No order is authorised by this entry.

**D-079. Live trading approved: ERCOT pilot 2, step 1 (2026-12-20, owner decision).**
I approve pilot 2: C1's rule (D-076) as real orders beside P9-paper (D-077), under
its frozen rules (sha256 `274e10a5...`, D-078) as amended by amendment 1 (sha256
`c3d2ed6d...`, in `docs/commitments.md`). This entry covers step 1 only: series
KXTXERCOTPEAKD, the primary decision times, at most 20 contracts per order and
per market, $40 at risk per event, $100 at risk open, 8 orders per UTC day, a
pessimistic loss stop of -$150 counted from the pilot's first order, client order
ids starting `pmwe-pilot2-`, ending 2027-03-31. Steps 2 and 3 each need their own
entry. The rules' section 6 is done with two deviations, recorded in the
amendment: the demo exchange run is replaced by the real exchange (no demo key
exists and the demo exchange has no ERCOT books, as for D-057), so the first live
decision is the end to end run; and the image check used an in-memory exchange.
That check, in a venv built like the image, found and fixed one bug before any
order. The pilot's 36 intents on 2026-12-04 to 2026-12-19 equal P9-paper's sized
trades. Code: private commit `b5a3f42`; the deployed commit changes only the
pinned public commit in the image. It runs on `paper-ercot` alone, the only
service given the production key. The cash comes from the account's default
sub-exchange, where these markets trade; no money is moved for step 1. The
2026-12-01 pilot rules stay unused. Written into this file by Claude Code on the
owner's explicit instruction in session ("the pilot has my go", 2026-12-19;
"Can we just use real keys for the run?", 2026-12-20).

**D-080. ERCOT model round 9 registered (2026-12-21, owner decision).** A ninth
round of challengers to the ERCOT nowcast, with candidates taken from an
exploration of the current recipe's out-of-sample errors. Because that
exploration chose them, the round is scored first on days it did not look at,
and only a candidate that passes there goes further. Its rule is private (D-053);
its sha256 is in `docs/commitments.md`, published before any round-9 fit. Nothing
here touches v5, the pilot (D-079) or P9-paper (D-077).

**D-081. Live trading approved: ERCOT pilot 2, step 1, with amendment 2 (2026-12-21, owner decision).**
The owner bought a position by hand in the series the pilot trades. The pilot's
caps counted every position in the series, so that trade used up its room until
it settled. Amendment 2 (sha256 in `docs/commitments.md`) makes the caps count
only the pilot's own positions and orders, still rebuilt from the exchange's
records by the pilot's client order ids, so a lost ledger file cannot hide one.
The account's other positions are read only to stop the pilot buying the side
opposite one of them (the exchange would net the two). Rules, caps, loss stop and
end date are otherwise those of D-079, which this entry replaces as the pilot's
approval. Code: private commit `c36e6be`; the deployed commit changes only the
pinned public commit in the image. The same deployment also makes the paper
record keep the model's probability for every strike (no rule reads it). Tested
as D-079 was: unit tests for the new measure, and the image check on 2026-12-04 to
2026-12-19 gives the same 32 orders, all within the caps. Written into this file
by Claude Code on the owner's explicit instruction in session ("have the pilot
count only its numbers", 2026-12-21).

**D-082. Backup sources for ASOS observations (2026-12-21, owner decision).** The
Iowa Environmental Mesonet stopped answering on 2026-12-21 (from about 10:00 CT,
from Railway and from the laptop). The ERCOT paper service reads station
observations from it at every decision, and the arms that need them were skipped
at 10:00 and 14:00 CT. `pmw.weather.asos.fetch_text_backed` now tries IEM first
and, only if IEM fails, builds the same CSV from the Aviation Weather Center's
METAR API, then from the NWS API. Checked against three IEM pulls the paper
service saved (2026-12-17 to 2026-12-21, 9 stations, 544 reports): AWC gives the
same reports with the same temperatures, none missing; NWS gives the same values
but lacks 77 of the 544 reports, so it comes last. Details in
`docs/data_sources.md`. The paper service records which source each decision
used. A registered experiment that reads these observations treats a decision
made with a backup source as a deviation, reported with its evaluation. Approved
by the owner in session ("yes", 2026-12-21, to adding a backup source after
checking it against IEM and logging the switch as a deviation).

**D-083. ERCOT paper arms P10-paper registered (2026-12-21, owner decision).** A
model from round 9 (D-080) and a variant of it are recorded as prospective paper
arms: the ERCOT paper service records their probabilities beside v5's at every
decision, after the registered arms and pilot 2 have run, and sends no order. The
rule is private (D-053); its sha256 is in `docs/commitments.md`, published before
the sample's first operating day (2026-12-22). It is scored once at a checkpoint
on or after 2027-04-15 and finally on or after 2027-10-15. The paper service also
syncs a month of telemetry and one more day of dashboard snapshots for these arms;
the registered arms read what they read before. Pilot 2 (D-081) and P9-paper
(D-077) are unchanged, and no model switch can happen without a new registered
amendment and the owner's written approval. Deployed 2026-12-22 00:01 UTC from
private commit `31549a3`. Approved by the owner in session ("I approve",
2026-12-21).

**D-084. P2A-S gate kept as registered (2026-12-22, owner decision).** An
inventory of every Kalshi snow market (`docs/findings/2026-12-22-snow-market-inventory.md`)
shows 6 storm-window events in 3 ISO weeks in all of 2025-26, and none listed
since KXSNOWCITIES-26NOV15 (outside the sample). At that rate P2A-S's gate (12
events in at least 8 distinct ISO weeks) is not met in May 2027 and may take
about three winters. The gate stays as registered and D-054's carry-over rule
applies: the distinct-weeks rule is what stops one storm from counting as
several independent bets. The alternatives were to lower the gate now, logged as
a deviation before any sample market existed, or to widen the sample with other
contract types. Nothing in `pmw.eval.p2as` changes. Approved by the owner in
session ("A", 2026-12-22).

**D-085. P4SM-paper and study M1 registered (2026-12-22, owner decision).**
P4SM-paper is a private paper test of the frozen snow nowcast on Kalshi's city
monthly snowfall markets for January to March 2027, on logged books. Its text was
frozen at 19:10 UTC, before any window of its sample opened; the sha256 is in
`docs/commitments.md` and the text stays private until it is scored, once, on or
after 2027-04-15. It reuses the frozen model, the composite and the logger, so
nothing new is deployed and no order is placed. Its open choices were settled by
the owner before freezing. Study M1, registered in `docs/preregistration.md`,
describes how this winter's snow markets form (listings, questions, book depth,
trading hours, monthly ladders around storm-window listings, Polymarket) with no forecast or
outcome joined to any price; it is reported once, on or after 2027-05-15, after
the snow paper tests are scored. Approved by the owner in session ("yes i approve
your picks", 2026-12-22).

**D-086. Stations for the new city monthly series; frozen samples keep their 14
stations (2026-12-23).** Kalshi lists 17 city monthly snow series this season with
no configured station (11 first seen on 2026-12-22, with no markets yet, and
KXCLTSNOWM, KXDENSNOWM, KXMKESNOWM, KXMSPSNOWM, KXPITSNOWM and KXTTNSNOWM, open for
December). Only Trenton's rules name a station (KTTN, CLITTN); Denver's 2025-26
rules named CLIDEN; the others say "choose the city and station specified in this
market's rules" and specify none. The Weather Company's dashboard, first in
SNOWOVERTIME's source hierarchy, lists exactly one station per city for all of
them (`weather.com/kalshi/api/climate/primary`, read 2026-12-22), and each ICAO
matches the series ticker. Those stations are added to `configs/stations.yaml`
with `since: 2026-12-23` and the source of each mapping in `verified`; KPVD and
KEWR gain their monthly series. Each had a CLI report on every day of Dec 2025 to
Mar 2026. The rule text of the 11 unlisted series is checked when they list.

Adding stations would otherwise widen any sample defined as "configured stations".
P2A, P2B, P2A-S and P4S-paper were registered against the 14 stations configured
since 2026-11-15, so their commands now read
`load_stations_config(as_of=REGISTERED_STATIONS_AS_OF)` (2026-11-17); P2A-S
clarification 9 says so. No sample changes: no storm-window market has listed
since 2026-11-15. Settlement replication after the change: 397 of 404 settled snow
markets reproduce, 0 contradict; the other 7 are the excluded KXCHISNOWM-25DEC
event.

**D-087. Study L1 registered (2026-12-23, owner decision).** The logger has
recorded the order books of Kalshi's daily ERCOT peak markets about once a minute
since 2026-11-14, and every hourly ERCOT load forecast posting (NP3-565-CD) has
been saved since 2026-11-15. L1 is a study on those records, operating days
2026-11-15 to 2026-12-21: how the market's quotes behave around ERCOT's forecast
postings. Its text is private (D-053). Its sha256 is in `docs/commitments.md`,
published before any price or quote was joined to a posting. Its implementation
clarifications (code and a dry run with no price loaded) are hashed in the same
way before it runs. It is run once, and its result is recorded under Results in
`docs/preregistration.md`. Its outcomes can lead only to a separately registered
paper arm. The paper arms, their decision times and the pilot are unchanged. No
order is authorised by this entry. Approved by the owner in session ("you have
my approval", 2026-12-23).

One fact found while designing it: in all 39 events logged since 2026-11-14,
Kalshi opened the day's ERCOT market at 23:55 CT the evening before the operating
day and closed it 24 hours later (`open_time` and `close_time` in the logged
market metadata). `CLAUDE.md` said 23:00 CT and is corrected; registered texts
that say 23:00 CT are left as written.

**D-088. L1 is CONDITIONAL (2026-12-23).** L1 (D-087) was run once on 2026-12-23,
after its registration and its implementation clarifications were hashed and
published. Its event table was built and hashed from the forecast postings with
no price loaded (627 events on 37 operating days), and the run rebuilt the same
table before it read a quote. Settlement replication was 703 of 703 and both
leakage checks were 0. Neither registered condition for acting on ERCOT's
postings was met. As registered for this outcome, no paper arm is added and no
decision time changes; P9-paper, P10-paper and the pilot are unchanged. The text
allows one repeat on later days, registered separately; none is planned now.
Details private (D-053). No order is authorised by this entry.

**D-089. Study S1 registered (2026-12-23, owner decision).** The owner asked
whether the ERCOT rule's edge is smaller on the days after a loss, since a size
rule should follow the edge. The priced record is too short to say (C1's rule
traded on 32 days). S1 asks the question of the model instead, on the
walk-forward predictions of the model selection rounds, operating days
2024-01-01 to 2026-08-27, with no market price: are the model's confident calls
right less often on the day after it got one wrong? The walk-forward is re-run
by the round's own code to save its probabilities, and must reproduce the saved
scores exactly before anything else is computed; no frozen fit is rewritten.
Its text is private (D-053). Its sha256 is in `docs/commitments.md`, published
before any prediction was joined to an outcome by the previous day's result. Its
implementation clarifications are hashed in the same way before it runs. It is
run once, and its result is recorded under Results in `docs/preregistration.md`.
Its outcomes can lead only to a separately registered paper variant. No size,
cap or rule of the paper arms or the pilot changes because of it. No order is
authorised by this entry. Approved by the owner in session ("you have my
approval", 2026-12-23).

**D-090. Paper arm P11-paper registered; a deviation logged for study PP
(2026-12-24, owner decision).** The registered decision times of the ERCOT paper
arms end in the afternoon of the operating day, and the market stays open until
23:55 CT. P11-paper is a prospective paper arm that recomputes its odds for the
daily peak at fixed times later in the operating day and trades them on paper,
buys and sells, against books it fetches itself, with Kalshi's taker fee on
every fill. Its sample is operating days 2026-12-29 to 2027-03-31, scored once
on or after 2027-04-15. Its text is private (D-053). Its sha256 is in
`docs/commitments.md`, published before its service was built and before its
first operating day. It runs as its own cron service, `paper-evening`, with
bucket credentials only: it holds no Kalshi key and sends no order, and the
`paper-ercot` service is not redeployed for it. The owner chose that its running
record may be looked at during the sample, as with P9-paper; its rules and code
stay frozen. Its nights to 2027-01-31 are also in the sample of study PP, which
is scored once on or after 2027-02-07, and prices inside PP's sample had already
been looked at in other work on 2026-12-21 to 2026-12-23. A private deviation
note, hashed in `docs/commitments.md`, lists what was and will be looked at. PP's
text, rule and code are unchanged; it is scored as registered, with the check
the note names. P4-paper to P10-paper and the pilot are unchanged. No order is
authorised by this entry. Approved by the owner in session ("Yea i think B is
best and yea I agree with the drafts", 2026-12-24).

**D-091. `paper-evening` built and deployed (2026-12-24).** The service for
P11-paper (D-090) was built in the private repo after the registration and
deployed to Railway on 2026-12-24 at about 19:10 UTC, as a cron service in
project `pm-weather` (US East). It holds the five bucket references and no other
variable: no Kalshi key, no ERCOT credentials. It reads ERCOT's public dashboard
and Kalshi's public books and writes its records under `paper/evening/` in the
bucket. Its implementation clarifications were hashed in `docs/commitments.md`
before the deployment (private commit `9af8452`). Checks before deploying: the
private `make check` (245 passed), the service's probabilities equal to the
registered reference on saved snapshots of three evenings (324 values, no
difference), and one full run against the bucket in an environment built the
way the image is. Cost estimate in `docs/deploy.md`: under $0.05 a month. Runs
on operating days before 2026-12-29 are plumbing checks and are never scored;
from 2026-12-29 the service's code does not change. `paper-ercot` was not
redeployed and the pilot is unchanged. No order is authorised by this entry.

**D-092. Live approved: one cash transfer between the account's own Kalshi sub-exchanges (2026-12-24, owner decision).**
All cash in the sports sub-exchange (exchange index 3) moves to the default one
(index 0), where the ERCOT and snow markets trade. It is a single transfer inside
the owner's own account, not a deposit, withdrawal or order. It replaces the
"no money is moved for step 1" line of D-079. Every rule and cap of pilot 2
(D-081) is unchanged, and no order is authorised by this entry. Written into this
file by Claude Code on the owner's explicit instruction in session ("you can move
all the money over", 2026-12-24).
