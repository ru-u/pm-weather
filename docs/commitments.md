# Commitments

Some pre-registered texts, decision entries and models are kept private until
their experiment is evaluated (D-053). This file publishes their sha256 hashes
first, so each text can be revealed later and anyone can check it was not
changed after this file was pushed.

To verify a revealed file: `shasum -a 256 <file>` must print the hash listed
here, and this file's commit must predate the experiment's evaluation date.

## Pre-registration texts (full sections of `docs/preregistration.md`)

| Experiment | Frozen (UTC) | Evaluated | sha256 of the text |
|---|---|---|---|
| P4E | 2026-11-17 04:20 | 2026-11-17 (run once) | `d57914df4968862ebd651b80a750f43f33bfacd776628f0c07268e8960e3df02` |
| P4-paper | 2026-11-17 04:45 | on or after 2027-10-15 | `ad023f9f9a5253cc0a5973a1939068f264fb5641db22f420b1cea0e44e69050f` |
| P4S-T | 2026-11-17 14:25 | 2026-11-17 (run once) | `e81c0225541654cba5dc55957138b7a0a9c67c28ba222b59e18388de7ea4b0e1` |
| P4S-paper | 2026-11-17 14:25, amended same day | on or after 2027-05-15 | `df42ae563b20bd7c22df3c4eeb66b10df85b87a7fd00c387ed6a556711c31f90` |
| P4-paper implementation clarifications | 2026-11-17, before the first sample day | with P4-paper | `3c454c2f8f6c819c2e5c0e4bd9e3dfdf3cf78a990a7db0163386cf4dc0acb9f8` |
| P4-paper implementation clarifications, part 2 | 2026-11-17, before the first sample day | with P4-paper | `b07fbb3155ca7e7d34328e4a58eafc96aa81c388dc1b8688f9221dccc4de0b2d` |
| ERCOT pilot rules | 2026-12-01 21:50, before any pilot order and before any approval | reported weekly; ends 2027-01-31 | `5bc1bc9eb6047dfc6162841b5143f1912ce9dab9bbf7024b2f6361d24269cf66` |
| ERCOT pilot rules, amendment 1 (smaller size; unused, D-061) | 2026-12-01, before any approval or order | not started | `491628f77b26efae55eadc81bdc8a4508ed8945f583396e00caeacac5fb80aa6` |
| P5-paper (extra ERCOT paper arms) | 2026-12-01 21:50, before the arms were deployed | with P4-paper, on or after 2027-10-15 | `e7b0d8e5a9e3c31e0064c71bb0dd2ef02890c01374520340d8a85d498f1036ec` |
| ERCOT v3 selection rule (D-060) | 2026-12-01, written before any fit; this hash was published after the run | 2026-12-01 (run once) | `6606cac61c936e208fbcae489fe1212741b55ac26703dfa1f6f15ffc996cc6f3` |
| ERCOT model round 2, selection rule (D-062) | 2026-12-01, committed before any fit (private commit `be23355`); this hash was published after the run | 2026-12-01 (run once) | `88aa51490fe27f7ab2da0ec476a4a98b4d732bca61b90da3288859d0fd493c93` |
| P6-paper (ERCOT nowcast v3 as a paper arm) | 2026-12-01, before the arm was deployed | with P4-paper, on or after 2027-10-15 | `7ffa8809f1812ac5fc55ddb913c3db56e8365b58cb85dee4adf0bce1636e32ce` |
| ERCOT model round 3, selection rule | 2026-12-01, committed before any round-3 fit (private commit `859f0c6`); this hash was published with three of its four candidates scored and the fourth waiting for data | 2026-12-01 and after (each candidate run once) | `f769528f29c5b2ad860ca9d5aa702eb87d3dbd282ace6616f8874a25179cc429` |
| ERCOT model round 4, selection rule | 2026-12-01, committed before any round-4 fit or feature build (private commit `7c03227`); this hash was published with one of its two candidates scored | 2026-12-01 (run once) | `0abec2b2a717c6bdc7b9806d67ca6b887512ab11edfca77360c9c07e303a8149` |
| ERCOT model round 5, selection rule | 2026-12-01, committed before any round-5 fit or feature build (private commit `c0bdb43`); this hash was published before the round's inputs had finished downloading | 2026-12-02 (run once) | `88b6242a6ecebd334744a8d99ca7d38681e4718f97aed9c793333de0b6d13a3e` |
| ERCOT model round 6, selection rule | 2026-12-02, committed before any round-6 fit or feature build (private commit `7315581`); this hash was published before any of the round's features was computed | 2026-12-02 (run once) | `5c542a5cc3ee64aa688fab7eeed9bcfd843eca717a31ab21dccdcec60bd4c512` |
| ERCOT model round 7, selection rule | 2026-12-02, committed before any round-7 fit (private commit `a69d715`); this hash was published before any fit | 2026-12-02 (run once) | `70e6589b8867c1bf49c7810451be1478f15a8d1879f9d615b2502a44eb14c532` |
| ERCOT model round 8, selection rule (D-069) | 2026-12-02, committed before any round-8 fit or feature build (private commit `aa80065`); this hash was published before any fit | once, after the hourly archive download ends | `61c252ca724e0f1f030b03bc3e1071f2fe0194f180d6eddb66fbc46f6c776f0b` |
| P7-paper (ERCOT nowcast v4 as a paper arm, D-064) | 2026-12-02, before the arm was deployed | with P4-paper, on or after 2027-10-15 | `4d944c5c4fad8b61b9df2037d795d39b398ec71fd3d7c5cfbe43251a730d5add` |
| P8-paper (ERCOT nowcast v5 as a paper arm, D-072) | 2026-12-04, before the arm was deployed (private commit `08b3d0a`) | with P4-paper, on or after 2027-10-15 | `7315627164e52af01c7b8276f9e5314968100835339ba374dcc0909ddd53946b` |
| T1 (a study of daily-high temperature markets on Kalshi and Polymarket, D-073) | 2026-12-16 17:45 UTC, before any price of the sample was downloaded (private commit `b2d123e`) | once, after the price download | `3d71f096e348d32853640bf4f5336f612df6de7c9321e53b345df3b70c69668f` |
| T1 implementation clarifications | 2026-12-16, before any price was joined to an outcome (private commit `f8a1179`) | with T1 | `7d8c065875b4843a9859e4970c50e55045c2f0a3d6615086947443dc47049378` |
| T1 implementation clarifications, part 2 | 2026-12-16, before any price was joined to an outcome (private commit `c5f5f4d`) | with T1 | `933648eef01ff8554ebd51b13bffb097ed98f78ec19d103bf540e670de1b3811` |
| C1 (ERCOT nowcast v5 on days it was never scored on, restricted to its most confident trades, D-075) | 2026-12-19, approved by the owner, before any price of the sample was joined to a v5 probability or an outcome (private commit `8ec27a4`) | once, after its implementation clarifications are hashed | `6d648f24d05bdf3c866d54af121909679dc43334ab43a758c192684d01d2a60d` |
| C1 implementation clarifications | 2026-12-20, before any price of the sample was loaded (private commit `54a5adf`) | with C1 | `e8075f2d04c6e9bb1ae52bf753e914d5877b80ae750193b27e23f43e7d18c96c` |
| P9-paper (C1's rule as a prospective paper arm, D-077) | 2026-12-20 03:52 UTC, before its first operating day (2026-12-20) began (private commit `b6dcf49`) | once, on or after 2027-04-15 | `09827ead0d4ebc98419f286523cdb79ef6069dec11455074a548f6aad132ae89` |
| ERCOT pilot 2 rules (C1's rule live, capped; D-078) | 2026-12-20, before any approval entry or pilot order (private commit `921d9ce`) | reported weekly; ends 2027-03-31 | `274e10a53ba58713a7605da11aaf34f5ce15032f8b82c914e4d015256aa40649` |
| ERCOT pilot 2 amendment 1 (step-up schedule; section 6 as done; D-079) | 2026-12-20, before the approval entry and any pilot order (private commit `b5a3f42`) | each step needs its own entry | `c3d2ed6dc07a7d9840d0ff7decb2ead138ca27b9c92d470273418ae29a12229d` |
| ERCOT pilot 2 amendment 2 (the caps count only the pilot's own positions; D-081) | 2026-12-21, before its deployment (private commit `6aa9cfa`) | applies from its deployment | `8012566a70dec9db0ea8c8a1fa5bc39ec3f502ef93913c350a7bf34134eda263` |
| ERCOT model round 9, selection rule (D-080) | 2026-12-21, committed before any round-9 feature build, fit or score (private commit `71f2a99`); this hash was published before any fit | once | `2371c1c9a2621d141e061328c6006276fe9179a5e505668960f6b52bf9f32531` |
| P10-paper (a round-9 model and a variant as prospective paper arms, D-083) | 2026-12-22 00:01 UTC, before its first operating day (2026-12-22) began (private commit `31549a3`) | checkpoint on or after 2027-04-15, final on or after 2027-10-15 | `d2236e3d59dcc1f52433f537e4c003e203699f754ec002d4c309a28513b349c7` |
| PP (a paper study of ERCOT order books late in the operating day) | 2026-12-01, before any book later than the paper trader's decision times was joined to an outcome | once, on or after 2027-02-07 | `8e7983d4038237c751d51438fa67c0ab608bf13c0ca6aff0151c400a6aca52db` |
| P4SM-paper (a snow paper test on city monthly markets, D-085) | 2026-12-22 19:10 UTC, before any window of its sample opened (private commit `8807722`) | once, on or after 2027-04-15 | `acf2dec6cea20842ee38ece3b14d9a48d29830dd3169051df68a15ec452b99c3` |
| L1 (a study of Kalshi's ERCOT order books around ERCOT's hourly forecast postings, D-087) | 2026-12-23 01:15 UTC, approved by the owner, before any price or quote was joined to a posting (private commit `1e81f39`) | once, after its implementation clarifications are hashed | `64b4e06bd7a5468f623bbec4cb10c6acda747ece79543e8602b4f52eb67bd368` |
| L1 implementation clarifications | 2026-12-23, before any price or quote of the sample was loaded (private commit `da06c14`) | with L1 | `fcc46a9aa12e69a2264e2d85664159a7988d4221b46b66865eec37aeaf5b6aea` |
| S1 (a study of the ERCOT nowcast's reliability on days after a miss, on its walk-forward predictions, D-089) | 2026-12-23 17:40 UTC, approved by the owner, before any prediction was joined to an outcome by the previous day's result (private commit `8e56cba`) | once, after its implementation clarifications are hashed | `98961ade450b88f5d5848ab318a5df1ad2fd311471346c878d49e90a4e059ba0` |
| P11-paper (a prospective paper arm on the ERCOT daily-peak books at times later in the operating day than the registered decision times, D-090) | 2026-12-24 18:46 UTC, approved by the owner, before its service was built and before its first operating day (2026-12-29) began (private commit `57ff589`) | once, on or after 2027-04-15 | `69fbfaddee00c5335c349879a85313a65550c66206c932d9534bf4a941207996` |
| PP deviation note (prices inside PP's sample that were looked at before its evaluation, D-090) | 2026-12-24, with P11-paper's registration (private commit `462bd50`) | with PP, on or after 2027-02-07 | `1de68d36c48b3515bc6d460d92321dac88e6d8c55469aab90ce5eae99ead17d7` |
| P11-paper implementation clarifications | 2026-12-24 19:06 UTC, after the service was built and tested, before its first deployment and before its first operating day (private commit `9af8452`) | with P11-paper | `d32b69f3a6c4ec54e6e9a487695bea438bc6abeb591a64f4d16761a6c739c07c` |

## Decision entries (full text of `docs/decisions.md` entries)

| Entry | sha256 |
|---|---|
| D-045 | `d46f3e7538b33d4760c8b2ece93dfa3c04cee14931e152bad602ce51684b4e2e` |
| D-048 | `68eded817b135416439b5faad478fb0965267627f2e406383dcf0033d4139b25` |
| D-049 | `961f8b4cf9fbbfd62102d9ad668214b2d2c388f9465519633d9482f2ca113ba2` |
| D-050 | `c93db483dcfdc0f9f9dc20ed8c4bebc49a3b930f7a604599aa307c04915a93da` |
| D-051 | `2a6da5ae42d20ca494d9a1a555729331335f4af90afda38c91b59819b09b9377` |
| D-052 | `0980fbe77a849c6bdc1cc4af9285c8fb07b523e0a0a315d074354c40029fb2d6` |

## Frozen models (sha256 of the pickled object)

| Model | Used by | sha256 |
|---|---|---|
| ERCOT nowcast v2 | P4E, P4-paper | `816ab8652eb46a59ce38f4f2f28e63e6926461b811b939c7949df4dd3dad48d9` |
| ERCOT nowcast v2r (v2's recipe refitted on days to 2026-08-27, D-060) | P5-paper | `6838c7d46a25763c21b3ca384888dfa2dead58daced8136ef42c568087be14a3` |
| ERCOT nowcast v3, first fit (days to 2026-08-27, D-062); later scheduled fits are hashed in a private append-only log before they serve | P6-paper | `6cca46db3196074fc70798c0bf6929b15807fa66f29bc0bed4ece9cbcd090e69` |
| ERCOT nowcast v4, first fit (days to 2026-08-27, D-064); later scheduled fits are hashed in a private append-only log before they serve | P7-paper | `d99668c97be48d438f1450c2c74e03ae3c4b278871b3cda076f8a87895cad84e` |
| ERCOT nowcast v5, first fit (days to 2026-08-27, D-071): the average of v4's first fit (above) and a network frozen as one array file; later scheduled fits are hashed in a private append-only log before they serve | v5 paper arm (to be registered) | array file `9a654137a112f075fdc9f6c457ae6188f1bd2f050986fe6eb1a0ec0ddb0ee395`; its rows `cb07a21227ca3f5d0be7ffa4ba71e9f3d7db33e60740f2f9dd3ae170be8aea11` |
| Snow nowcast v1 | P4S-T, P4S-paper secondary arm | `78867cd2f1abd34c34dbf344f59ee4fd14eb39d6c99c16422c6e87294f012b93` |
| Snow nowcast v1.1 | P4S-paper primary | `d7c816dce2915a83126572ae2ce4a2822918c1daeaf36405ad56f9c574080c64` |

## Full history before the split

The commit history up to the split, including every private file with its
original timestamps, ends at commit
`1ab8dfa3c5d422bba0538effb3a801aeb278d35d` (2026-11-17). It is kept privately
and can be published after the evaluations; a git commit hash commits to the
whole tree and history beneath it.
