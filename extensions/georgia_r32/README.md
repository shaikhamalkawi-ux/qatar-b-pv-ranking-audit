# Georgia PVDAQ 9069: exact robust ranking frontier

Download [Georgia_R32_Public_FrozenProof.zip](Georgia_R32_Public_FrozenProof.zip) (241,551 bytes; SHA-256 `4d59bf21ae23839f255d2cc53fb41b597e20a8049364b947d6ff8427ed3e522d`). The ZIP contains only public-source-derived frozen Georgia arrays, rational proof records, attribution, and a standard-library verifier. It includes no private Qatar, ATAMOS, Dhaka or other source archive.

Extract into a new folder and run:

```sh
python verify_release.py
```

Python 3.10+; no optimization solver or network access is required. Integrity checks and proof replay run in a temporary copy. Locally verified: 68 fixed-policy certificates, eight daily-oracle certificates, and four frontier reports (byte-identical to the archived proof reports). Exact expanded-family robust counts are 117, 119, 120, 121 for 0, 1, 2, >=3 changes respectively, out of 132 dates, at 2% regret and hypothetical persistent candidate gains of ±0.5%. The illustrative 106-date target needs no change with the expanded family. This is a retrospective certificate on a frozen numerical record; no physical calibration uncertainty, prospective operation, or raw-to-result retraining claim is made.

Source: Deline et al. (2021), PVDAQ Public Datasets, OEDI/NREL, DOI [10.25984/1846021](https://doi.org/10.25984/1846021), system 9069. Dataset-specific upstream license [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); transformed data and attribution are described in the included README and SOURCE.json. No new general software license is assigned. The paper remains an author-review candidate.

## Alternative attaining schedule

[Retained-date block-size witness refinement](alternative_schedule/README.md) reuses the same four archived weights in order and replaces cuts (18,19,65) with (18,24,65). The exact robust count remains 121; the shortest block increases from one to six admitted dates. All 366,145 cut triples were screened within this restricted weight sequence; independent continuous-box proof replay verifies the new witness. No globally optimal dwell length or prospective operating schedule is claimed. The original public ZIP and all its proof records remain unchanged.
