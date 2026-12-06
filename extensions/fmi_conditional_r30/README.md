# FMI conditional PV ranking audit — public R30 reproduction

Companion to *Beyond Prediction Accuracy: Reliability, Stability, and Repairability of Photovoltaic Performance Rankings* (Qatar B). This public extension contains only the Helsinki and Kuopio **public-source-derived** conditional study, not restricted Qatar data. The main scientific manuscript remains an author-review candidate; this is not a claim of journal acceptance or full-protocol validation.

## Try the application

- [Browser application (GitHub Pages)](https://shaikhamalkawi-ux.github.io/qatar-b-pv-ranking-audit/) — primary HTML/JavaScript interface; publicly deployed on 6 December 2026.
- [Self-contained browser application source](../../docs/index.html): download the raw HTML and open it locally. All computations run in the browser; no server, credentials or external data uploads are needed.
- [Optional Python reproduction notebook](../../docs/PV_Ranking_Audit_Example.ipynb) · [Open in Colab](https://colab.research.google.com/github/shaikhamalkawi-ux/qatar-b-pv-ranking-audit/blob/main/docs/PV_Ranking_Audit_Example.ipynb) (Google authentication may be required to execute).

The synthetic example provides exact two-candidate/two-vertex strict lower and favorable-tie upper certificates. The field example evaluates archived schedules and exact gain-cell reachability, and applies the specific verified Kuopio 109-date certificate; it is not a general arbitrary-dimension schedule optimizer.

## Reproduce the archived results (Python >= 3.10; standard library only)

From this directory:

```sh
python verify_sc3.py inputs
python verify_schedule.py inputs expected
python build_gain_schedule.py inputs /tmp/fmi_r30
python verify_gain_schedule.py inputs /tmp/fmi_r30
python compare_generated.py /tmp/fmi_r30
```

The last command checks the exact bytes of the regenerated gain summary, full cell ledger and transition certificate. The full 8.6 MB cell ledger is generated on demand instead of duplicated in the repository. The verified source-derived decimal arrays are byte-identical to the corresponding archived inputs. The public input adapter replaces the private-container reader, leaving the numerical kernels unchanged. `SC3_results.json` is a public subset of the run metadata; no private file IDs are distributed. The independent integer verifier is distinct from the rational builder. `expected/` preserves the interval and schedule certificates and full target/budget sweep.

Expected: four overlapping conditional cases, 124/118/111/100 evaluation dates, nominal Kuopio expanded schedule frontier 106/107/108/108/109. The uniform 109-date target needs four changes for b <= 5196715853398661/3533100738210755639, five through b = 2906992708801803/1831499613416554297, and is excluded above that for b < 1. Here b is a fraction of one, not percentage points; equality endpoints are included. The 80% illustrative target remains 89 dates. All numerical results are conditional and retrospective; no physical calibration or future operation guarantee.

## Optional raw replay

Obtain the two original CSVs from the cited FMI version, without modifying them. Save as `FMI_Helsinki_PV.csv` and `FMI_Kuopio_PV.csv` in a local input directory. Run `python -m pip install numpy==2.4.6 pandas==2.2.3 scikit-learn==1.6.1` on a compatible Python environment (archived run used Python 3.13.18). Run `python selftest.py`, then `python run_raw_checked.py --raw-dir /path/to/raw --out /tmp/fmi_raw`. The wrapper validates MD5 and SHA-256; `replay.py` is the original public-source replay logic. This public release independently rechecked the stored daily arrays, not a fresh raw-source download/retraining. Environment changes can affect fitted floating-point values; exact certificate verification uses the frozen decimal strings.

## Provenance, license and limitations

Source: Juha A. Karhu and Anders V. Lindfors, Finnish Meteorological Institute, METIS v4 (2025), [DOI 10.57707/fmi-b2share.c7b3ec9f19324a6497639d6d8c0cde84](https://doi.org/10.57707/fmi-b2share.c7b3ec9f19324a6497639d6d8c0cde84), [publisher record](https://fmi.b2share.csc.fi/records/238fk-zyw57), data license recorded as Creative Commons Attribution (CC-BY). Dataset descriptor: Karhu et al. (2026), [DOI 10.1002/gdj3.70039](https://doi.org/10.1002/gdj3.70039). Derived quantities preserve common minute support, per-string rating normalization, date aggregation, training/calibration/evaluation years, predictions, calibration corrections and source-QC/as-recorded distinctions; see `protocol.json`. Retain attribution and the upstream rights statement when reusing the data. Code is publicly inspectable; this release does not choose a new general software license or grant rights to private project materials.

The two sites are one collection and source-QC/as-recorded modes overlap. The original positive DC voltage gate remains HOLD. Source QC is retrospective, not proof of hardware health. The gain model is a hypothetical constant multiplicative label perturbation, not empirical measurement uncertainty. Weight schedules are chosen after observing the frozen evaluation record. No validated receipt-time policy, independent raw retraining in this release, causal effect or deployed controller is claimed.
