# Results — v14 vs v13 vs v11 vs v9 vs v8 vs baselines (exact integer backtester)

Backtester validated against kit grade-local: momentum baseline score
620892344722 pBTC, final 787967223127, DD 212032 ppm, 440 trades —
identical to the kit's own grading. All numbers below are the shipped
`main.py` (or the named candidate source) run through the exact
engine, not a research proxy.

**Kit grade-local (v14, process driver; streams identical to v11):
score 986733900701 pBTC, final 1008311980845, worst drawdown
21400 ppm (2.140%), 15 trades (ETH 8, SOL 3, RAY 4), 0 of 864
decisions rejected, L1 regrade reproduced byte for byte.**
Double-run stdout byte-identical (15685 bytes, sha256 prefix
17b8fbc1897ac954). Dev improves on v9 (959233627561, DD 2.220%):
score +2.75 pts, drawdown −0.08 pts, same 15 trades.

## v14 changes (hygiene + confirmation, no mechanics change)

v14 ships v13/v11 mechanics unchanged. No trading parameter
or guard changed; the only `main.py` edit is the header
docstring. Stream identity re-verified for the shipped source:
dev 864 decisions sha256
5cbeb387fafb6f22f5b712fd959c4c18e39c91115cfe6aaaf0aecd0f65e53ff7,
TUNE 207,360
b96ffd842e8a23d0fc611a0522873c373e0b27ec5b67825e389e199a975be712,
HOLD61 207,360
09e1cec04f51cbd159c0bf45e6de7346e1060422d625562cde1ef9de063b3da4 —
all three match the v11 hashes exactly, and the dev double-run
is byte-identical. Every v11/v13 trading number below is
therefore the v14 number.

v14 answers the v13 audit (FAIL 8.5/10; one new artifact: the
unbridged v13 commit parity; a compliance regression in
authored share) with two legs, pre-registered before any v14
run:

- Leg 1 (hygiene): the per-file SHA-256 + git blob SHA-1
  bridge for v13 local `62854fb` ↔ GitHub `24c2b63` (Leg B
  below); a fresh usage export and re-bundle restoring the
  authored share (compliance section below); stale pre-push
  packet language removed.
- Leg 2 (confirmation): the pre-registered run on the fresh
  untouched 71000-series block, 240 paths, v13 (= v11
  streams) vs v8/v9 same-block, with paired bootstrap CIs and
  the crash_recover slice. Result: 1 of 4 acceptance gates
  passed. The confirmation does not confirm superiority at
  the pre-registered strength; the numbers are reported
  plainly below and the hygiene package ships on its own
  merits.

## v13 changes (evidence-only, no mechanics change)

v13 ships v11 mechanics unchanged. No trading parameter or guard
changed; the only `main.py` edit is the header docstring. Hard
gate: decision streams byte-identical to v11 on dev (864
decisions, sha256
5cbeb387fafb6f22f5b712fd959c4c18e39c91115cfe6aaaf0aecd0f65e53ff7),
TUNE 240 paths (207,360 decisions,
b96ffd842e8a23d0fc611a0522873c373e0b27ec5b67825e389e199a975be712),
and HOLD61 240 paths (207,360 decisions,
09e1cec04f51cbd159c0bf45e6de7346e1060422d625562cde1ef9de063b3da4).
Every v11 number below is therefore the v13 number.

v13 folds in three evidence items from the v11 audit's ROI list:
(1) the travel-confirmed leader candidate C3 evaluated on
pre-registered gates and rejected (below); (2) paired pathwise
win-rates with bootstrap 95% confidence intervals, v11 vs v8/v9
on 61000; (3) the per-file SHA-256 bridge between the local v11
commit and the GitHub v11 commit, plus the formal v9-verdict
attestation. The rebound re-entry sleeve evaluated for v12 was
negative in both forms (61000 median 0.9690 -> 0.9606, worst
0.8856 -> 0.8830, DD worst 5.967% -> 6.326% in v2) and is not
shipped; no rebound symbols remain in the shipped source.

## Leg A: travel-confirmed leader (C3) — evaluated, rejected

Candidate: v11 plus one delta only. The leader tier rises to 80%
behind the existing 1.4% EMA-spread gate, or when the leader's
spread is at least 0.8% (2x STRONG_SPREAD) and its 48-step
trailing return is at least +3.0% (4x TRAIL_MIN_RET). No rebound
symbols were carried into the candidate.

Parity control (run first): the candidate with the travel gate
disabled (travel spread set unreachable) reproduces v11 exactly —
dev 0.9867 / DD 2.140% / 15 trades, and byte-identical decision
streams on TUNE and HOLD61 (hashes above). The delta is therefore
isolated: every difference below is C3 alone.

Pre-registered gates (61000, 240 paths; gates compare the
reported 4-decimal metrics, the precision at which the v11
thresholds were stated — v11's own unrounded worst 0.88555,
median 0.96896, and DD worst 5.9672% sit on the same rounding
boundary, so unrounded comparisons are reported alongside):

| gate | threshold | v11 | C3 candidate | verdict |
|---|---|---|---|---|
| 61000 worst | >= 0.8856 | 0.8856 | 0.8856 | pass (held exactly) |
| P(score > 1.05) | >= 21/240 | 20/240 | **23/240** | pass |
| 61000 median | >= 0.9690 | 0.9690 | 0.9684 | **FAIL** |
| DD worst | <= 5.967% | 5.967% | 5.967% | pass (held exactly) |
| 61000 mean | >= 0.9763 | 0.9773 | 0.9767 | pass |
| shield | 0 violations, min gap >= 72, snap-ups 0 | 0 / 72 / 0 | 0 / 72 / 0 | pass |
| dev trades | <= 25 | 15 | 19 | pass |
| determinism | byte-identical double-run | yes | yes | pass |

Unrounded: C3 median 0.96844 vs v11 0.96896 (delta −0.00052);
C3 mean 0.97675 vs v11 0.97732 (delta −0.00057); worst and DD
worst identical to v11 to full precision (the block-worst
gap_crash path is gate-insensitive). C3 fails the median gate at
both reported and unrounded precision. Per the pre-registered
plan the fresh 71000-series acceptance block was not run for C3:
a candidate that fails a 61000 gate does not get a second block
to rescue it.

Full C3 numbers (same-block v11 reference):

| metric | v11 TUNE | C3 TUNE | v11 61000 | C3 61000 |
|---|---|---|---|---|
| mean | 0.9763 | 0.9742 | 0.9773 | 0.9767 |
| median | 0.9643 | 0.9643 | 0.9690 | 0.9684 |
| worst | 0.8756 | 0.8756 | 0.8856 | 0.8856 |
| P(score > 1.05) | 21/240 | 19/240 | 20/240 | 23/240 |
| DD worst | 6.425% | 6.425% | 5.967% | 5.967% |
| DD median / mean | — | — | 2.607% / 2.668% | 2.595% / 2.723% |
| trades/path | 12.62 | — | 11.88 | 12.16 |
| dev score / DD / trades | 0.9867 / 2.140% / 15 | 0.9864 / 2.716% / 19 | (same dev) | (same dev) |

Paired per-path deltas, C3 vs v11 on 61000: wins 51, losses 63,
ties 126 (the travel gate binds on fewer than half the paths);
win rate on decided paths 44.7%; mean delta −0.0006, bootstrap
95% CI [−0.0025, +0.0016]; median delta 0.0000, CI [0.0000,
0.0000]; worst delta −0.0809, best +0.1506. Per-regime median
deltas: crash_recover +0.0038, slow_bleed +0.0034, gap_crash
+0.0011, pump_dump +0.0006, trend_down −0.0003, bootstrap
−0.0013, vol2_down −0.0024, trend_up −0.0024, whipsaw −0.0044,
chop −0.0047, mixed −0.0059, vol2 0.0000 (min −0.0169).

Read: C3 buys tail convexity (+3 paths over 1.05, crash_recover
median +0.0038) with median mass (−0.0005 median, −0.0006 mean,
TUNE P 21 -> 19, dev DD 2.140% -> 2.716% at +4 dev trades). The
trade is the mirror of the v10 leader gate's: the 1.4% gate
bought tail at zero median cost on 61000; the travel gate buys
tail at a small median cost in chop/mixed/whipsaw, where 3% of
48-step travel is routinely noise rather than trend confirmation.
The pre-registered gates price median-holding as a hard
requirement, so C3 does not ship. The mechanism is closed at
these thresholds (2x strong spread, 4x entry bar); a future
travel gate would need a discriminator outside chop noise,
pre-registered as a new design.

Shield audit on the C3 candidate (61000, instrumented trace):
437 re-anchors (68 fast + 369 slow), 197 post-breaker, minimum
post-breaker gap exactly 72 steps, 0 shield violations, 0
snap-ups, 0 cooldown firings. C3 touches only leader sizing; the
shield result is a regression check, and it holds.

## Leg B (ROI-2): paired win-rates and bootstrap CIs, v11 vs v8/v9

Paired pathwise comparison on the 61000 block (240 paths,
same-block runs; bootstrap: 10,000 paired resamples, percentile
95% CIs on mean and median score deltas):

| pair (61000) | W / L / T | win rate (decided) | mean delta [95% CI] | median delta [95% CI] |
|---|---|---|---|---|
| v11 − v8 | 117 / 94 / 29 | 55.5% | +0.0027 [−0.0003, +0.0059] | 0.0000 [0.0000, +0.0012] |
| v11 − v9 | 101 / 102 / 37 | 49.8% | +0.0009 [−0.0017, +0.0036] | 0.0000 [0.0000, 0.0000] |
| C3 − v11 (rejected) | 51 / 63 / 126 | 44.7% | −0.0006 [−0.0025, +0.0016] | 0.0000 [0.0000, 0.0000] |
| C3 − v8 (rejected) | 121 / 90 / 29 | 57.4% | +0.0022 [−0.0006, +0.0052] | +0.0001 [0.0000, +0.0015] |

Honest read: every mean-delta CI includes zero. v11's edge over
v8 (+0.0027 mean, 117 wins vs 94 losses, worst +0.0038, DD worst
−0.303 pt) is directionally consistent across aggregates,
regimes, and path counts, but at 240 paths it is not
statistically separable from zero on the mean; the median delta
is exactly zero because the modal path is decided by the shared
sleeve, not by the v10 fixes. Against v9 the paired record is a
coin flip on wins (101/102) with the aggregate edge carried by
tail magnitude (trend_up +0.0130, P +1 path) and dev. This is
the low-power statement the aggregate tables imply, now priced:
displacement of v8 by v11 rests on worst-path, DD, dev, and
trend_up evidence jointly, not on a significant mean shift. At
v13 the 71000-series block was pre-registered as C3 acceptance
only and stayed untouched when C3 failed its 61000 gate. v14
spent it as the pre-registered confirmation block for the
shipped streams (next section): the fresh-block paired table
below is that run, gates and all.

## v14 Leg 2: pre-registered confirmation on the fresh 71000 block

Pre-registered before the run (gates, block, bootstrap spec
fixed in advance): block `build_block(71000, 72000, 73000)`,
240 paths, same regime mix as 61000; arms v13 (= v11 streams),
v8, v9 same-block. The 71000 block had never been run for any
arm before this registration. Paired bootstrap: pathwise
deltas resampled with replacement, 10,000 resamples, seed
20261209, percentile 95% CI (2.5th/97.5th percentile of the
bootstrap distribution of the mean and of the median) — the
same spec as the 61000 paired analysis.

| metric (71000) | v8 | v9 | v13 (= v14 streams) |
|---|---|---|---|
| score mean | 0.9739 | 0.9744 | **0.9754** |
| score median | 0.9658 | 0.9679 | 0.9676 |
| score worst | 0.8819 | 0.8955 | **0.8976** |
| P(score > 1.05) | 13/240 | 13/240 | **14/240** |
| trend_up median | 1.0229 | 1.0229 | **1.0386** |
| DD worst | 6.548% | **5.678%** | 6.778% |
| DD median | 2.601% | 2.541% | **2.500%** |
| mean trades/path | 13.97 | 13.36 | **12.13** |
| crash_recover median/min | 0.9800/0.9318 | **0.9808/0.9318** | 0.9778/0.9271 |
| dev score / DD / trades | 0.9667 / 2.291% / 22 | 0.9592 / 2.220% / 15 | **0.9867 / 2.140% / 15** |

Paired pathwise (240 paths): v13 − v8: 126 wins / 87 losses /
27 ties (win rate 0.5915 of decided, 0.5250 of all), mean
delta +0.0016 [95% CI −0.0008, +0.0040], median delta +0.0009
[0.0000, +0.0029]. v13 − v9: 114/90/36 (0.5588 decided,
0.4750 all), mean delta +0.0011 [−0.0010, +0.0032], median
delta 0.0000 [0.0000, +0.0010].

Acceptance gates (pre-registered, from the v13 audit's ROI-2):

| gate | threshold | v13 measured | verdict |
|---|---|---|---|
| worst | ≥ 0.8856 | 0.8976 | PASS |
| median | ≥ 0.9690 | 0.9676 | FAIL |
| DD worst | ≤ 5.967% | 6.778% | FAIL |
| paired mean CI vs v8 | strictly above 0 | [−0.0008, +0.0040] | FAIL |

1 of 4 gates passed. Read plainly: on a second untouched
block the shipped streams again lead v8 and v9 on mean,
worst, tail count, trend_up, DD median, and dev, and win more
paths than they lose — but the median sits below the 61000
median the gate was anchored to, the worst-path drawdown on
this block (6.778%) exceeds both v9's 5.678% and the 5.967%
gate, the crash_recover slice favors v9/v8 slightly, and the
paired mean CI vs v8 still includes zero. The confirmation
therefore does not upgrade the 61000 statement: the edge over
v8 remains joint worst/DD-median/dev/trend evidence at low
statistical power, now with a worse DD-worst draw on the
fresh block. No mechanics change is justified by this block
alone, and none ships in v14.

## Leg B (ROI-3): commit bridges and v9-verdict attestation

**v13 bridge (v14 Leg 1; closes the v13 audit's new
artifact).** Per-file SHA-256 of the four shipped v13 files at
local commit `62854fb7a2e960ad0273f1b2b9446890d35024f6`, with
the git blob SHA-1 each file hashes to in that commit's tree
(computed locally: `git ls-tree 62854fb`, cross-checked by
`git hash-object` on each file's committed content — all four
agree). Git blob ids are content-addressed: a GitHub tree
entry carrying the same blob id holds byte-identical content,
hence the same SHA-256. The GitHub v13 commit is `24c2b63`
(web-upload commit on `nurannisa41-prog/btc-ledger-20261208`);
the blob ids below are the values the hub verifies against
that commit's tree in the browser.

| file | bytes | SHA-256 (local 62854fb) | git blob SHA-1 |
|---|---|---|---|
| main.py | 36512 | 31b922b3b6f99dd7c16828dc61b1e535a6e9f80fb2b20ea421bef9a3ded08dd2 | 393405070c45ddd04d24da3fb659c5973b8d70f3 |
| STRATEGY.md | 27351 | a672feb8d791a3e26a33697648fc8b78a349499b0c92d6761406add4571564e2 | 2addfd75ffcef13ce5512dc69484eb8e25ab2977 |
| results.md | 20831 | 104ed178a5b8c41cf7cda98392c5288812934f0a144f7ec56b3ba0dc672d55f7 | 18c2c5ad4abacd145a135b29955d2f502c3fc4d0 |
| README.md | 2892 | a594c55562cc76b66745205f74d4848ca8b828a987141b67fd6cae00a37ada74 | a9ebc26a47a2bfa8dec954f9080e5b849bc76d02 |
| LICENSE (unchanged) | 1131 | 1d795dce2fd751484d1ef8c97cdd03f3cb1304284b2be97f40fdd6a81a0b7778 | ff32fdb173c1f4003f1c8a2d884af11d8d7e767a |

**v11 bridge (v13 Leg B, verified).** Per-file SHA-256 of the
four shipped v11 files at local commit
`6d8fc814ae246b5d85463f04d48b501ff670199c`, with the git blob
SHA-1 each file hashes to in that commit's tree. The GitHub
v11 commit `b38a4aa` (web-upload commit on
`nurannisa41-prog/btc-ledger-20261208`) carries the same four
blob ids — the bridge was checked 4/4 at the v13 audit — so
the GitHub files are byte-identical to the local v11 files
below.

| file | bytes | SHA-256 (local 6d8fc81) | git blob SHA-1 |
|---|---|---|---|
| main.py | 35641 | a477396044e2fb0e753346958f185726c8b7e574d7acfa3c0f3f148369d0adef | bd67b294a3f756c19c9527b260769e39c9e9178d |
| STRATEGY.md | 23888 | d7a5103855e21ea2f4d44a7a6c56f7285c5fa2bb93082c81cdca901b1cf99f0e | 701c555baaa2adb6839473e05c088032c34c89fa |
| results.md | 17261 | 7cde5cb07c983c09d03e5654f0b37be338a9e2b4bf78b88ed9cbdd669cd11134 | 5d135fd44c52895072e2b06bf45dfa2bfcbb7c15 |
| README.md | 2292 | 092c2640ac1bb314041e0769f6bb8b888e378d73aed76e5c43e5d84828229dc9 | 87d3e7105a598ac115f0a5b6c572464fd13ec86c |
| LICENSE (unchanged) | 1131 | 1d795dce2fd751484d1ef8c97cdd03f3cb1304284b2be97f40fdd6a81a0b7778 | ff32fdb173c1f4003f1c8a2d884af11d8d7e767a |

**v9-verdict attestation.** The verbatim text of the Gemini v9
audit verdict (score 8.2 FAIL, 4 artifacts) is not present in
the project records. Records searched for this attestation and
for the v11 evidence pack: the audit directory
(`audit-btc-ledger/`, including `results-v10.md`, which
documents the three v10 fixes made against that verdict), the
loop records (`loop-0315-20261209.md`, which preserves the
surviving line "Gemini v9: 8.2 FAIL 4 artifacts; v8 = locked
T-30 fallback"), and the daily memory files (which preserve
the v8 verdict's five artifacts in full and record "v9 verdict
text not found in records"). What survives is therefore: the
score (8.2), the verdict (FAIL), the artifact count (4), the
three fixes v10 shipped against it, and v9's own results. The
fourth artifact's wording does not survive. Row 4 of the
closure table below remains a labeled reconstruction from v9's
recorded open items, not a recovered quote; it is closed by
proof-of-redundancy (the grid-tested post-breaker gate had zero
effect in every form), and if the verdict text is ever
recovered, row 4 must be replaced with the recovered wording
and re-closed against it. No other row depends on the missing
text: rows 1–3 map the documented v10 fixes one-to-one.

## Compliance: authored-share regression, cause, and restoration (v14 Leg 1)

The v13 kit check reported authored share 72.9% (1122 of
1537 counted lines; non-authored 415), down from v11's 92.5%
(1287 of 1390; non-authored 103), with main.py authored lines
falling 706 -> 437 even though the v13 `main.py` diff is the
header docstring only. Cause, measured: the v13 transcript
bundle (32 sessions) dropped two sessions the v11 bundle (28
sessions) carried — `9291924d` and `c920548e`, the two
earliest build sessions, credited with 206+ counted lines at
v11 — so the lines those sessions authored lost their
transcript coverage, and counted lines grew with the longer
v13 results.md. The regression was bundle coverage, not
authorship and not mechanics.

Restoration: v14 re-bundles the union session set (35
sessions: the v11 set, the v13 set, and the v14 build
session) with a fresh usage export (194 priced usage records,
all 194 attached; the v13 bundle carried 29). Kit check on
the restored bundle at the v13 commit `62854fb` (isolating
the bundle change from any file change): ok=true;
thinking_reproduces 1444 of 1537 counted lines (93.9%
authored, 0 pasted; non-authored 93), main.py 720 authored
lines; thinking_priced 194 records. Authored share before/
after: 72.9% -> 93.9% (v11 baseline 92.5%). The v14 commit's
own kit check is reported in the v14 audit packet.

The five kit-check skips, named explicitly (identical set at
v11, v13, and the restored bundle; each is a note, none
blocks):

- `committed_secret` — no `--dotenv` given locally; the site
  scans the entry history for pushed secrets at submit.
- `thinking_committed` — the entry is unsigned locally;
  submit signs the entry message over the uploaded
  transcripts.
- `thinking_fresh` — only 329 of 1444 credited lines (22.7%
  on the restored bundle) come from sessions showing the
  anchor line before their first counted write; a note, the
  entry is not rejected for it.
- `thinking_own_work` — sessions fetched other entries'
  make.fun output for reference; none of it sits in the
  deliverable in runs; a note, never a rejection.
- `repo_public` — a source-bundle entry has no GitHub
  repository to make public; `submit --source` uploads its
  history.

## 61000 same-block outcomes: v8 / v9 / v13 (= v11 streams)

Fresh same-block runs on HOLD61 (240 paths); v8 had never been
run on 61000 before the v11 evidence. v13 streams = v11 streams
= v10 streams.

| metric (61000) | v8 | v9 | v13 | v13 − v8 | v13 − v9 |
|---|---|---|---|---|---|
| score mean | 0.9746 | 0.9764 | **0.9773** | +0.0027 | +0.0009 |
| score median | 0.9674 | 0.9679 | **0.9690** | +0.0016 | +0.0011 |
| score worst | 0.8818 | 0.8856 | **0.8856** | +0.0038 | 0.0000 |
| P(score > 1.05) | 0.0792 (19/240) | 0.0792 (19/240) | **0.0833 (20/240)** | +1 path | +1 path |
| trend_up median | 1.0685 | 1.0685 | **1.0815** | +0.0130 | +0.0130 |
| DD worst | 6.270% | 5.967% | **5.967%** | −0.303 pt | 0.000 |
| DD median | 2.671% | 2.624% | **2.607%** | −0.064 pt | −0.017 pt |
| DD mean | 2.868% | 2.759% | **2.668%** | −0.200 pt | −0.091 pt |
| mean trades/path | 13.65 | 12.96 | **11.88** | −1.77 | −1.08 |
| dev score / DD / trades | 0.9667 / 2.291% / 22 | 0.9592 / 2.220% / 15 | **0.9867 / 2.140% / 15** | +0.0200 / −0.151 pt / −7 | +0.0275 / −0.080 pt / 0 |

| regime | v8 med/min | v9 med/min | v13 med/min | v13 DD med/worst |
|---|---|---|---|---|
| trend_up | 1.0685/0.9507 | 1.0685/0.9615 | **1.0815**/0.9560 | 2.206%/3.898% |
| trend_down | 0.9718/0.9356 | 0.9718/0.9356 | **0.9750/0.9467** | 1.488%/3.295% |
| chop | 0.9553/0.9212 | 0.9567/0.9225 | **0.9634/0.9312** | 2.477%/3.765% |
| crash_recover | 0.9772/0.9261 | **0.9860/0.9447** | 0.9743/0.9382 | 2.458%/4.226% |
| mixed | 1.0030/0.9398 | 1.0002/0.9501 | **1.0066/0.9551** | 2.778%/4.267% |
| vol2 | 0.9592/0.9161 | 0.9590/0.9161 | 0.9578/**0.9353** | 2.972%/4.134% |
| vol2_down | 0.9691/0.9404 | 0.9687/0.9404 | **0.9713**/0.9323 | 1.928%/3.446% |
| gap_crash | 0.9501/0.8856 | 0.9501/0.8856 | **0.9524**/0.8856 | 3.436%/5.967% |
| slow_bleed | 0.9697/0.9259 | 0.9669/0.9259 | 0.9663/0.9304 | 2.311%/3.543% |
| whipsaw | 0.9141/0.8818 | 0.9201/0.8919 | **0.9284**/0.8870 | 3.797%/5.820% |
| pump_dump | 0.9636/0.9068 | 0.9616/0.9093 | **0.9734/0.9170** | 3.056%/4.247% |
| bootstrap | 0.9667/0.9246 | 0.9701/0.9287 | **0.9706**/0.9287 | 3.023%/4.513% |

Read: v13 ≥ v8 on every block aggregate; regime medians ≥ v8 in
9/12 (exceptions crash_recover −0.0029 vs v8 / −0.0117 vs v9,
vol2 −0.0014, slow_bleed −0.0034); mins ≥ v8 in 10/12. The tail
margin is one path in 240 — directional, low statistical power
(priced by the bootstrap CIs above).

## Per-fix ablation (same blocks)

| arm | dev score | dev DD | dev trades | 61000 worst | 61000 P | 61000 median | 61000 mean | 61000 trend_up |
|---|---|---|---|---|---|---|---|---|
| neither (v9) | 0.9592 | 2.220% | 15 | 0.8856 | 19/240 | 0.9679 | 0.9764 | 1.0685 |
| entry +0.75% alone | 0.9565 | 2.240% | 13 | 0.8856 | 19/240 | 0.9681 | 0.9761 | 1.0753 |
| leader 80%@1.4% alone | 0.9666 | 2.134% | 21 | 0.8856 | 20/240 | 0.9685 | 0.9775 | 1.0766 |
| **both (shipped)** | **0.9867** | **2.140%** | **15** | 0.8856 | 20/240 | **0.9690** | 0.9773 | **1.0815** |
| both + C3 travel gate (rejected) | 0.9864 | 2.716% | 19 | 0.8856 | 23/240 | 0.9684 | 0.9767 | 1.0791 |

Attribution: the leader gate alone carries the 61000 tail gain
(P 19->20, trend_up +0.0081) at +6 dev trades. The entry filter
alone adds nothing on 61000 P; its effects are tuning worst
+0.0036 and trend_up +0.0068. The combination is super-additive
only on dev (+0.0201 over leader-alone, trades back to 15) and
trend_up (+0.0049). C3 on top adds +3 tail paths and gives back
the median the combination had won. Overfitting read: two
thresholds selected from a 16-arm grid on 240 tuning paths; the
61000 margins over v9 (+1 tail path, +0.0130 trend_up) are
directionally consistent across tuning and 61000 but within
single-path noise on the tail.

## v9 four-artifact closure table

Rows 1–3 map the documented v10 fixes one-to-one; row 4 is a
labeled reconstruction (see the attestation above).

| # | v9 artifact | v10/v11/v13 fix | evidence |
|---|---|---|---|
| 1 | Dead step-only breaker branch shipped disabled (`BREAKER_STEP_ONLY = 0`) | Branch deleted outright; v11 also collapses the equal-width breaker tier | Decision streams identical to v9 on dev + 240 tuning paths (v10 fix 1); v11 streams identical to v10 and v13 streams identical to v11 on dev/TUNE/HOLD61 (hashes above). No `BREAKER_STEP_ONLY`/`DD_BREAK_HI_PCT`/`DD_TIER_PEAK` symbol remains. |
| 2 | Dev DD margin miss: v9 dev DD 2.220% vs pre-registered <=2.191% target | Entry filter +0.75% + gated leader lift | Dev DD **2.140%** <= 2.191%. Ablation: leader-alone 2.134%, both 2.140%, entry-alone 2.240% (the gate closes it, not the filter). |
| 3 | No convexity/tail lift: v9 = v8 on tail (51000 P 0.075 both) | Leader 70%->80% behind 1.4% gate | 61000: P 19->20/240, trend_up 1.0685->1.0815 vs v9; tuning P held 0.087. |
| 4 | **[RECONSTRUCTION]** Weak post-breaker / fresh-entry quality (inferred from v10's grid-tested post-breaker re-entry gate) | Entry bar +0.75% shipped; post-breaker gate (24/48-step) grid-tested with zero effect in every form, not shipped | Post-breaker arms identical to reference exactly (equity gate + shield already block weak entries). 61000 crash_recover 0.9743/0.9382 vs v9 0.9860/0.9447 — **not improved**; closure is by proof-of-redundancy, not improvement. |

## The 249 non-breaker re-anchor firings

One fast re-anchor site and one slow (>=72 flat steps) site
exist. Fast guards (all conjunctive): equity < eq_ema (snap-up
impossible by construction), outside breaker cooldown, >=4 flat
steps, recorded exit_dd < 0.5%, and no >=1.0% breaker within 72
steps (shield). Instrumented trace of the shipped bot on all
240 HOLD61 paths:

| class | fast (4-step) | slow (72-step) | total |
|---|---|---|---|
| post-breaker (breaker_dd >= 1.0%) | 22 | 164 | **186** |
| non-breaker (breaker_dd < 1.0%) | 45 | 204 | **249** |
| total | 67 | 368 | **435** |

All 249 non-breaker firings occur on paths where no breaker had
ever fired (the "prior breaker with DD < 1.0%" class is 0).
Snap-ups 0/435; shield-window firings 0/186 (minimum gap
exactly 72); cooldown firings 0; fast exit_dd range
0.0600–0.4981% (all < 0.5% guard). Artifact 5 was a labeling
error ("fast firings" included the 72-step path), not a
mechanics defect.

## Reachability scan

AST scan: every module constant referenced, every function
called, no constant-condition branches. The v10 scan found one
behaviorally dead parameter — `DD_BREAK_HI_PCT = 2.0` equal to
`DD_BREAK_PCT`, making the tier branch inert — which v11
removes. v13 additionally asserts no rejected-candidate symbol
remains: no C3 travel constants, no rebound (RRS) symbols, no
exceptional-tier constants in the shipped source. Line coverage
over dev + TUNE + HOLD61 (481 paths) left only import-time
lines, the stdin/stdout loop (exercised by kit grade-local),
malformed-input guards, and stale-feed defensive fallbacks
unexecuted, each with a stated triggering condition; none is
provably unreachable.

## v11 changes (hygiene + evidence, no mechanics change)

1. **Dead breaker tier collapsed.** v10 shipped
   `DD_BREAK_HI_PCT = 2.0` equal to `DD_BREAK_PCT = 2.0`, so
   `_dd_threshold()` returned 2.0% on both branches and
   `DD_TIER_PEAK` was inert. v11 removes both parameters, the
   branch, and the stale tier comments; the breaker tests
   `DD_BREAK_PCT` (2.0%) directly. Decision streams
   byte-identical to v10 on dev/TUNE/HOLD61.
2. **Floor wording corrected.** The v10 text's "breached the
   tuning floor" overclaimed: no tuning-worst gate was stated,
   and the shipped tuning worst 0.8756 sits below the rejected
   1.2%-alone arm's 0.8758. The real discriminators were tuning
   P (0.087 shipped vs 0.079 @1.2%), 61000 trend_up (1.0815 vs
   1.0578–1.0634), and dev score/DD.
3. **Evidence folded in:** 61000 same-block outcomes for
   v8/v9/v11, per-fix ablation, the v9 four-artifact closure
   table (4th row a labeled reconstruction), the 249-firing
   audit, and the reachability scan.

## v10 fixes (v9 audit)

1. **Dead step-only breaker branch removed** (mode-gated
   complete-step evaluation behind `BREAKER_STEP_ONLY = 0`,
   deleted outright; streams identical to v9 on dev + tuning).
2. **Entry-quality filter:** fresh entries require trailing
   return +0.75% (was +0.5%). Tuning worst 0.8815 -> 0.8851 at
   +0.75%, 0.8921 at +1.0%, at a small tail cost; a
   post-breaker strong-spread re-entry gate (24/48-step) had
   exactly zero effect in every form and was not shipped.
3. **Leader lift behind a spread gate:** leader tier 70% -> 80%
   only when the leader's EMA spread clears 1.4%. Tuning worsts:
   ungated 0.8727, @1.0% 0.8727, @1.2% alone 0.8758, shipped
   @1.4% combination 0.8756 — the floor does not separate the
   shipped arm from the rejected 1.2% arm; tuning P, 61000
   trend_up, and dev score/DD do.

## v9 fixes (v8 audit)

1. **Cushion-erasure guard:** both equity re-anchors require
   equity < eq_ema, so a profitable exit cannot snap eq_ema up
   and erase the gate's profit cushion.
2. **Dead sweep removed:** v8's complete-step breaker sweep
   could never fire; replaced by a step-only mode grid-priced
   and rejected, then deleted in v10.
3. **Churn bound:** fast re-anchor exit-drawdown bound 0.8% ->
   0.5% (dev trades 22 -> 15 at equal tuning tail).
4. Hygiene: stray `pass`, truncated docstring sentence, and the
   mislabeled version header fixed.

## Verification

`verify_v13.py` (v11 suite plus a rejected-candidates regression
asserting no C3/RRS symbol remains, and stream identity vs v11
on dev/TUNE/HOLD61): determinism byte-identical (15685 bytes,
sha256 prefix 17b8fbc1897ac954); lockout, no-cushion lockout,
shield-integrity, fast re-anchor, cushion-preservation,
dead-tier, activity, dust, stale-best, full-close gap,
leader-race, stale-leader, hysteresis regressions PASS;
lockstep parity PASS on dev; stream identity PASS (hashes in
the v13 changes section). C3 candidate verification: parity
control (C3 disabled = v11 streams), shield audit 0 violations
/ min gap 72 / 0 snap-ups on 61000, determinism byte-identical.
Kit check and transcript bundle recorded with the re-audit
packet.
