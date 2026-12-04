# AI use log (HW8)

Tools: Claude in the Claude app, linked to my PC (same setup as ICE 13). It read my ICE 13 and Assignment 6/7 files, wrote the code, ran the tests and the app, and took the screenshots. I checked the numbers against my Assignment 6/7 reconciliations.

## Prompt 1: build the app

**Prompt:** I attached the HW8 assignment and asked "can you do this", then chose "Build it with me" and pointed Claude at `C:\MIS3060\mis3060-bi-ai`.

**What Claude used:** my ICE 13 `wildcat_data.py`, `app.py` and `check_data.py`; my Assignment 6 measures (`hw06/powerbi/measures.md`) for the fee-yield and alpha definitions and the ±2% alpha thresholds; the verified values in `hw06/reports/measure_reconciliation.csv` and `hw07/reports/kpi_reconciliation.csv`; and my Power BI page screenshots as the design spec.

**What I used:** the split into `wildcat/data.py` + `wildcat/metrics.py`, the four pages, the tests.

**What I changed:** _(fill in your own edits)_

**Error Claude made, caught by a check:** in the Advisor Explorer scorecard, a negative net flow showed as **`$-0.3M`** (Susan Rogers, 2024). Claude's column format put the `$` before the sign, which is exactly the formatting bug the assignment warns about for `money()`. It was caught by looking at the page screenshot, not by a test (the tests check `money()`, but the table uses `st.column_config`). Fixed by showing the column in $M with `%+.1f`.

## Prompt 2: AI-assisted summary for the About page

**Prompt:** _(paste the prompt you used, e.g. "Here are my verified 2024 numbers: … Write a 120–150-word summary for the managing director.")_

**What I used:** the 139-word summary on the About page.

**What I changed:** _(fill in)_

**Check:** every number traced to a metric function and a test in the audit table on the About page. All 12 match.

## Prompt 3: screenshot to page

**Prompt:** _(e.g. "Here is my Power BI Growth Drivers page. Rebuild it as the Growth Overview page with the same cards, waterfall and tier/region bars.")_

**Error caught:** Claude's first version of the AUM trend title said "with a dip in 2022" as fixed text. With other filters (or another year) that sentence isn't true. Fixed to state the start and end values from the data.

## Prompt 4: code review of `hw08/`

**Prompt:** _(e.g. "Review the whole hw08 folder: balances vs. flows, caching, empty states, deployment readiness. List findings.")_

### Review findings

| # | Finding | Fix / won't fix + reason |
|---|---|---|
| 1 | AUM trend title hard-coded "dip in 2022" | **Fix:** title built from the data |
| 2 | Negative net flows shown as `$-0.3M` in the scorecard | **Fix:** "Net flows ($M)" with `%+.1f` |
| 3 | "In line" alpha signal shown with a green up arrow (`st.metric` delta) | **Fix:** signal moved into the label |
| 4 | Root `.gitignore` ignores `*.csv`, so the deployed app would have no data | **Fix:** `!data/wildcat/*.csv` in `hw08/.gitignore`, checked with `git check-ignore` |
| 5 | Theme only read from the repo root on Community Cloud | **Fix:** copied `config.toml` to the repo root |
| 6 | AUM slider resets when the tier/region filter changes its range | **Won't fix:** resets safely instead of crashing |
| 7 | 17 MB transactions file read in full | **Won't fix:** cached, read once |

Checked with no problem: balances use the last month only; flows are summed; rates from sums; suspect returns excluded from alpha (test); 2020 returns NaN (test); empty states tested for no tier, no region, 2020, 2022, HNW + West.
