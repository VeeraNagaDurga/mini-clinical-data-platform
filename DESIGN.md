# Design note

**Flow:** CSVs → DuckDB in memory → cleaning with audit log → de-identified database → count-only API.

**Result on the provided data:** 66 patients. SQL, plain Python and the de-identified database agree.

| Cleaning rule | Rows |
|---|---|
| Exact duplicate observations removed | 1,249 |
| Medication STOP before START or invalid: STOP cleared | 70 |
| Liver enzyme `[iU]/L` relabelled `U/L` | 30 |
| Globulin labelled `g/L` but with g/dL-sized values: relabelled | 12,773 |
| eGFR in `mL/min` kept as a separate test (not comparable without body size) | 14,640 |

Read: 3,539 patients, 35,874 conditions, 371,210 medications, 1,480,409 observations.
No unknown patients were found. Calendar dates are used as written. Blank STOP means unknown or ongoing.

**Privacy:** patient IDs become keyed HMAC codes; each patient's dates shift by one offset of up to a year;
names, addresses, other ID numbers, birth dates and text results are not stored. Only the shifted
18th birthday is kept. Counts under 10 are refused, as are queries that differ slightly from earlier ones.

**Several queries revealing one person:** our demo shows a three-query attack that still succeeds.
Further defences: a fixed list of approved queries, a permanent per-user query log, a limit on query
numbers, and calibrated noise (differential privacy).

**Own feature:** the three-way answer check, suggested by the AI. It caught a real privacy-step bug.

**Limits and left out:** not fully anonymous (rare combinations remain, very old ages are not hidden);
query history resets on restart; no API login; generic drug names come from a text-cleaning heuristic;
unit fixes are specific to this data, and other unit conflicts keep only the most common unit.
Left out: frontend and chatbot, which add risk without answering the question.

## AI log
Used AI (Claude) for the code, tests, debugging help and drafting this page. I ran it on the real data.

| AI got wrong | How it was found | Change |
|---|---|---|
| `CAST` crashed on an impossible date already removed | Test | `TRY_CAST` |
| "Most common unit" rule removed 14,680 mostly valid rows | Row counts and value ranges on real data | Explicit, logged unit fixes |
| Capping very old ages changed the age test | Three-way check failed | Cap removed |
Blank values kept: condition STOP 22,007; medication STOP 11,889 (both include cleared STOPs); observation units 51,831 (not a lab unit conflict for HbA1c, where `%` is required).
Blank values kept: condition STOP 22,007; medication STOP 11,889 (includes the 70 cleared); observation UNITS 51,831. HbA1c rows are only accepted with a valid unit.