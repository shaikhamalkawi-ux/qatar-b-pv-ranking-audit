# Engineer Quick Audit — nominal finite-record review

Open [the application](https://shaikhamalkawi-ux.github.io/qatar-b-pv-ranking-audit/engineer/) and [the full worked guide](https://shaikhamalkawi-ux.github.io/qatar-b-pv-ranking-audit/engineer/guide.html). Download the self-contained `index.html` for offline use, or download the blank, six-day and Georgia Excel workbooks. The v1.1 app supports direct XLSX and CSV import, locally. The XLSX reader reads only the Data sheet, accepts stored or deflated OOXML values, preserves exact fractions as text and rejects formulas and malformed data. The three immutable XLSX files are verified against canonical CSVs and embedded in the standalone HTML. No macros, external links, raw telemetry or .xls support. A current browser with DecompressionStream is required for compressed XLSX; CSV remains a fallback. This is a local browser tool for prepared daily normalized observations and frozen predictions, not a raw telemetry processor or a prospective controller. Readiness flags are user declarations, not verified metrology. The existing research dashboard and exact robust proofs remain separate.

The teaching record has six dates. At 2% regret and 80% required share, exact counts are 3, 4, 5 with 0, 1, 2 changes. The public Georgia nominal record (132 dates, five candidates, ten score vertices) has current count 123 and exact common-vector capacity 127 at 2%; a 95% target requires 126. The 128 daily upper excludes 98% (130 required). The separate ±0.5% robust frontier is not computed by this screen. All requirements are illustrative, all actions retrospective. No claim of engineering savings, calibration uncertainty or future accuracy.

The core uses exact rational integer comparisons. For two candidates/two vertices up to 60 dates, all weight cells are enumerated. For general input, strict lower witnesses use vertices, equal blend and pair midpoints; weak upper bounds use strict vertexwise dominance and a bounded search for verified disjoint conflicts, then interval dynamic programming. An open interval yields unresolved, not fabricated optimality. `verify_audit.py` independently verifies lower schedules, upper bounds, conflict multipliers, requirement and selected daily ledger from exported JSON. It does not admit sources.

From this directory (Python 3.10+, Node 18+):

```sh
python build.py ../../extensions/georgia_r32/Georgia_R32_Public_FrozenProof.zip
python verify_workbooks.py
node test-engineer.js
node test-exports.js
python verify_examples.py
```

The builder verifies the pinned parent ZIP hash and regenerates the CSVs and self-contained HTML. If the optional browser-test dependencies (Python Playwright and Chromium) are installed, run `python test_browser.py`. That test writes local screenshots and a report; do not commit those binaries. Browser checks are automated, not human user tests.

Data attribution: Deline et al. (2021), PVDAQ Public Datasets, OEDI/NREL, System 9069, DOI [10.25984/1846021](https://doi.org/10.25984/1846021), CC BY 4.0. The derived daily arrays are reshaped from the hash-locked `Georgia_R32_Public_FrozenProof.zip` with C1–C5 assigned in archived order; no numerical values are refitted. No private source or manuscript is included; no new general software license is granted.

Excel workbooks: `workbooks/PV_Input_Template.xlsx`, `workbooks/PV_Six_Day_Example.xlsx`, `workbooks/PV_Georgia_132_Days.xlsx`. Each has Start Here and Data sheets. `make_workbooks.py` records generation via artifact_tool; regenerated OOXML bytes may differ, so the release uses three hash-locked original binaries. `verify_workbooks.py` checks all cells and checksums, and `test_excel_browser.py` exercises actual downloads, import, readiness gates and rejected files with offline Chromium.
