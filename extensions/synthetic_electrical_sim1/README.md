# Synthetic electrical PV ranking stress test (SIM1)

This standalone research extension accompanies Qatar B. It contains only generated model inputs, code and derived synthetic evidence; no Qatar or FMI field data, correspondence, access tokens or private manuscript. The numerical pvlib gate passed on 6 December 2026. It is not a field-validation result or a claim of manuscript adoption.

## Run

A recorded successful environment used Python 3.13.18 and the pinned numerical packages in `requirements.txt`. Matplotlib is used only to render curves. From this folder:

```sh
python -m pip install -r requirements.txt
python run_sim1.py --protocol protocol.json --out results --require-pvlib
python verify_sim1.py --out results --protocol protocol.json
python verify_electrical_ledger.py . results/BRIDGE_AUDIT.json
python check_frozen_outputs.py results
```

The first two commands reconstruct all synthetic states and exact certificates. The QR bridge checks electrical ledger normalization, scenario timing and assignments, fit/calibration/prediction reconstruction, gain transformations and all 168 model-metric rows. The final command tests five deterministic artifacts against archived SHA-256 hashes. Platform-dependent floating-point or library differences may affect bytes; a mismatch is a HOLD, not a reason to modify frozen results. The original local and Colab runs matched these five artifacts exactly. `expected/` contains the original pre-admission execution reports and scenario/schedule summaries; `ADMISSION_AUDIT.json` records the later independent electrical-ledger bridge. The public bridge removes only the original run-specific Colab report prerequisite and archived-container hash field; numerical checks are unchanged.

## Scientific scope

The model uses De Soto parameters (generic illustrative coefficients) and ideal series substrings with a constant-drop bypass clamp. It compares the local voltage/MPP solver with pvlib 0.13.1, not a second independent physical model. The four physical cases and seven label settings per case share 48 evaluation dates; the 28 scenario records are dependent. At a 2% regret tolerance, 39 of 48 dates are required. All five correction vertices have the same nonzero margin sign on each date. All common and scheduled weights therefore give the same decisions as the original B vertex. Nominal acceptable counts are 48/38/44/34, and 10 of the 28 scenario records attain, 18 exclude. The two-vertex schedule ledger is exact on its declared slice. With no modeled physical change, opposite 0.5% label gains change the numerical leader on 28 or 20 dates; both retain 48 acceptable decisions. At 2% gains the counts are 20 and 28. These are hypothetical label gains, not measured calibration errors. The simulation does not validate field voltage/receipt-time gates, actual hardware or a deployable decision policy. No inference about recoverable energy or causal field effects.

Sources: De Soto, Klein and Beckman (2006), DOI [10.1016/j.solener.2005.06.010](https://doi.org/10.1016/j.solener.2005.06.010); Anderson et al. (2023), DOI [10.21105/joss.05994](https://doi.org/10.21105/joss.05994); [pvlib 0.13.1 documentation](https://pvlib-python.readthedocs.io/en/v0.13.1/). The prior scientific field snapshot is unchanged. HTML remains the primary interactive application at https://shaikhamalkawi-ux.github.io/qatar-b-pv-ranking-audit/ ; Python is for reproduction only. No new general software license is declared.
