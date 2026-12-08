# Qatar B — PV ranking audit and interactive research application

**Author and maintainer:** Ghassan Malkawi, Higher Colleges of Technology, Al Ain, United Arab Emirates.

Companion software and shareable public-source data for *Beyond Prediction Accuracy: Reliability, Stability, and Repairability of Photovoltaic Performance Rankings* (Qatar B). This public release includes the earlier OEDI audit and the Finnish FMI conditional finite-record certificates, including the R29 scheduled capacities and R30 coherent-gain transitions. The manuscript is an author-review candidate, not an accepted or submitted paper.

## Application and latest public reproduction

- **[Engineer Quick Audit](https://shaikhamalkawi-ux.github.io/qatar-b-pv-ranking-audit/engineer/)** — start here for prepared daily data, requirements and a plain-language decision. Up to 500 dates, 24 channels and ten frozen score columns; local XLSX/CSV import with downloadable blank, synthetic and real-data Excel workbooks, self-declared readiness gate, nominal strict/weak bounds, printable report and independently verifiable JSON. [Worked guide](https://shaikhamalkawi-ux.github.io/qatar-b-pv-ranking-audit/engineer/guide.html) · [source](docs/engineer/README.md). It does not ingest raw measurements or compute a continuous gain-box guarantee. Automated testing is not independent human usability validation.

- **[Interactive browser application](https://shaikhamalkawi-ux.github.io/qatar-b-pv-ranking-audit/)** — primary HTML/JavaScript interface, Dashboard v2.1. Publicly deployed on 6 December 2026; updated with complete change-budget frontiers, model error/regret diagnostics, gain-cell and per-date robustness, local CSV import, CSV/JSON exports and print reports. The Electrical simulation tab replays the 28 frozen SIM1 synthetic scenarios, exact decision counts, physical-versus-label leader changes and archived I–V/P–V curves; it is not a live circuit solver. [Self-contained HTML source](docs/index.html) for offline use; no Python or sign-in needed.
- **[Optional Python reproduction notebook in Colab](https://colab.research.google.com/github/shaikhamalkawi-ux/qatar-b-pv-ranking-audit/blob/main/docs/PV_Ranking_Audit_Example.ipynb)** · [notebook source](docs/PV_Ranking_Audit_Example.ipynb). No private data needed; Google authentication may be required for execution.
- **[Public FMI conditional reproduction package](extensions/fmi_conditional_r30/README.md)**: four overlapping Helsinki/Kuopio cases, public-source-derived daily arrays, support and calibration records, exact certificate builders and independent verifiers, archived certificates, reproducible full ledger hashes and CI workflow.
- **[Georgia PVDAQ 9069 exact robust frontier](extensions/georgia_r32/README.md)**: isolated public-derived frozen arrays and rational certificates; strict and favorable-tie bounds agree at 117, 119, 120 and 121 accepted dates for zero, one, two and at least three changes under the declared coherent gain box. Download the proof ZIP and run its standard-library verifier. This is a retrospective proof reproduction, not a new field validation or full raw-data fit.
- **[Synthetic electrical stress test](extensions/synthetic_electrical_sim1/README.md)**: reproducible De Soto/ideal-bypass simulation, pvlib numerical cross-check, frozen-model and exact ranking certificates. Synthetic evidence only; no independent field validation or operational repair claim.
- **[Application and reproduction guide](docs/APP_AND_FMI_PUBLIC_RELEASE.md)**. Scientific reference snapshot: [bea3e344d3a8](https://github.com/shaikhamalkawi-ux/qatar-b-pv-ranking-audit/tree/bea3e344d3a8e3035a11bb10acbca90708e141e5).

The default six-date example shows exactly 3, 4 and 5 acceptable days with zero, one and two changes, respectively, out of six synthetic dates. The real-data view independently evaluates archived schedules over exact gain cells and interprets the verified Kuopio 109-date transition. This is retrospective research software, not a deployed control system or a measurement uncertainty estimator. The original DC voltage admission gate is unavailable for FMI; the new extension does not establish full-gate portability. No restricted Qatar telemetry, mapping, correspondence, manuscript or private archives are released. FMI upstream data rights and attribution are documented in the extension. No new general software license is selected.

---

## Historical OEDI-only public reproduction

The original OEDI instructions below are retained for reproducibility; statements describing the historical OEDI-only bundle apply to those files, not the separate FMI extension or synthetic application above.


**Author and maintainer:** Ghassan Malkawi  
**Affiliation:** Higher Colleges of Technology, Al Ain, United Arab Emirates.

**Reviewer access:** This is a public repository. The OEDI-only code and derived daily inputs can be inspected or downloaded without collaborator invitations. Use the commands below to reproduce the documented decision-endpoint checks.

**Scope:** Public NREL/Open Energy Data Initiative (OEDI) PVDAQ System 2107 operational-channel replay. Neither this historical bundle nor the current repository contains the restricted Qatar field data, confidential PV module/vendor/channel crosswalks, Qatar analysis binaries, emails, the manuscript under author approval, or the owner's restricted release archive.

**Historical manuscript context (EP11 author-review snapshot):** *Auditing PV Performance Rankings Beyond Prediction Accuracy: Evidence from Qatar and Public Inverter Data* (Qatar B R7R7-EP11). This title and version describe the earlier public audit context, not a statement of the current manuscript title, version or submission status. Public status of the historical OEDI-only bundle **does not** mean all-coauthor, Qatar data-owner, or journal approval of the paper.

## What reviewers can reproduce

1. **Baseline policy audit** (`baseline/`): re-evaluates static model selection against exact expected uniform-random and 2020-calibration best-channel choices; measures regret, admitted-window AC-specific-energy shortfall, and size-matched random-set behavior for the primary 18-channel cohort and the distinct secondary 23-channel sensitivity. Includes 5/7/14 retained-date moving-block uncertainty and fresh-label comparison for primary 18.
2. **Retrospective shadow-alert challenge** (`shadow/`): evaluates three review-trigger families on 748 primary-cohort mode-year records, with positive and negative outcomes. This is an **after-the-fact, time-ordered pseudo-stream**; it is not a prospective early-warning or deployed operator system.

3. **2020 calibration-support deletion sensitivity** (`extensions/calibration_support_360/`): independently reconstructs all 360 seven-calendar-day removal windows from the SHA-256-locked 789-row public-derived daily input, then verifies the complete 360-row, 13-column result against a separately frozen ledger. It contains neither confidential Qatar data nor a new model fit. See the [reproduction instructions](extensions/calibration_support_360/README.md).

The input CSVs are **derived, archived, daily OEDI quantities**, not the original 5-minute source and not a new raw-to-final recomputation of preprocessing or forecast fitting. This bundle is intended for **conditional reproduction of the already admitted OEDI decision endpoints**. The Qatar branch remains outside the public replay.

## Run

Requires **Python >=3.10**, `numpy` and `pandas` (tested with Python 3.11+, numpy 2.x, pandas 2.2.x). From the repository root:

```sh
python -m pip install -r requirements.txt
python baseline/scripts/reproduce_baselines.py --input-dir baseline/inputs --output-dir baseline/results
python shadow/scripts/run_challenge.py --root shadow
python shadow/scripts/independent_verify.py
python extensions/selection_depth_monthly_reference/reproduce.py
python extensions/calibration_support_360/reproduce.py --write-results
python verify_public_release.py
```

These steps are also defined in [the public OEDI-only verification workflow](.github/workflows/oedi_public_repro.yml) and [the verification guide](docs/OEDI_PUBLIC_VERIFICATION_STEPS.md). The 360-window extension independently verifies its own input hash and complete frozen expected ledger. Running commands does not require the private Qatar archive. Reproduction checks compare the key annual tables numerically against frozen reference tables, with a strict floating-point tolerance. See `docs/verification.json` for the locally exercised clean-run gate.

## Interpretation and limits

- This is a **post-outcome exploratory audit**. Do not label as preregistered or prospective validation.
- The 2020 baseline uses **calibration-period labels only**; it is not a physically switchable inverter policy.
- Uniform-random regret is an **exact within-date conditional expectation**, not realized random trials.
- Candidate-set regret is an **ex-post best-member shortfall**, not feasible within-set action regret. Near-universal sets have low selection resolution.
- Historical-year comparisons differ in calendar support; uncertainty resamples *retained dates*, which need not be consecutive calendar days.
- The OEDI `E` energy columns concern **AC kWh/kWac** on admitted windows; the restricted Qatar physical measure is **DC kWh/kWp** and is **not pooled**.
- The shadow alerts cannot be interpreted as before-day predictions because forecast features include same-day measured meteorology; observed same-day outcomes are withheld for retrospective evaluation only.

## Provenance and rights

Public underlying source: Deline et al. (2021), **Photovoltaic Data Acquisition (PVDAQ) Public Datasets**, OEDI/NREL, DOI [10.25984/1846021](https://doi.org/10.25984/1846021). System: PVDAQ 2107. See also [openEDI documentation](https://github.com/openEDI/documentation/blob/main/pvdaq.md).

This package redistributes daily derived analysis objects from the public operational-channel cohort only. The upstream PVDAQ dataset (DOI 10.25984/1846021) is listed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) in the [U.S. Department of Energy dataset catalog](https://catalog.data.gov/dataset/photovoltaic-data-acquisition-pvdaq-public-datasets), checked 2026-12-01. Retain upstream attribution, source links, license information and identification of transformations when reusing data. This is an upstream data-license statement, not a new license grant for this repository's software or any other dataset. **No license to use private Qatar project material is conveyed.** This repository does not currently grant a new general software-reuse license; publishing the code for reviewer inspection does not itself certify permission to reuse third-party inputs.

Correspondence/permission requests for the private Qatar branch must go to the original data owner. Do not file private data or owner correspondence as public GitHub issues.

## Relationship to the manuscript

The manuscript links to the public repository at https://github.com/shaikhamalkawi-ux/qatar-b-pv-ranking-audit in its Data availability and reproducibility section. Repository citation metadata identify **Ghassan Malkawi** as the sole software author; upstream data attribution is retained separately. The historical OEDI bundle supports the OEDI external component, **not** the confidential Qatar calculations. The separate FMI extension above supports its conditional DC-context calculations. Original baseline reviewer snapshot `b552f77c4dc6e4341f60759a6c3ac2db985c9d85` and selection-depth/month-reference source snapshot `bde04df0dcc3f37e63ba755a4146c07819d02cb6` remain unchanged. The new 360-window code and frozen ledger are published under `extensions/calibration_support_360/`. See [EP11 public synchronization and scope](docs/EP11_PUBLIC_SYNC_SCOPE.md). Do not describe the study as fully open-data reproducible.
