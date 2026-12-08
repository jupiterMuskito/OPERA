# OPERA-X v3.14.0 Change Manifest

Comparison base: `OPERA-X_Streamlit_Deployment_v3.13.2_Final.zip`

- Modified: **11**
- Added: **8**
- Deleted: **0**

## Modified files

1. `VERSION`
2. `app.py`
3. `opera/auth.py`
4. `opera/risk_pdf.py`
5. `scripts/seed_data.py`
6. `scripts/verify_header_browser.py`
7. `tests/test_v3101_mapping_regressions.py`
8. `tests/test_v3110_header.py`
9. `tests/test_v380_features.py`
10. `tests/test_v390_features.py`
11. `tests/test_version_consistency.py`

## Added files

1. `BUILD_NOTES_v3.14.0.md`
2. `CHANGE_MANIFEST_v3.14.0_vs_v3.13.2.md`
3. `CODE_ONLY_DELETE_INSTRUCTIONS_v3.14.0.txt`
4. `DEPLOYMENT_GUIDE_v3.14.0.md`
5. `SHA256SUMS_v3.14.0_CODE_ONLY.txt`
6. `TEST_RESULTS_v3.14.0.md`
7. `scripts/provision_okpella_risk_users.py`
8. `tests/test_v3140_okpella_risk.py`

## Deleted files

None.

## Account scope

The provisioning utility creates exactly these eight display names (authentication is case-insensitive and stored usernames are normalized to lower case):

- `OkpellaRA_Production`
- `OkpellaRA_Mines`
- `OkpellaRA_MIPS`
- `OkpellaRA_Electrical`
- `OkpellaRA_Mechanical`
- `OkpellaRA_Instrumentation`
- `OkpellaRA_Civil`
- `OkpellaRA_General`

It does not create the superseded `Okpella_*` usernames.

## Live-data boundary

- No file under `data/` is included in the code-only ZIP.
- No file under `/home/ddf_john.akukuata/opera_data` is overwritten by the code update.
- The separate provisioning step updates only `/home/ddf_john.akukuata/opera_data/shared/users.csv`.
- Normal assessment use appends to the existing Cement `risk_assessments.csv` and adds `department`/`account` columns backward-compatibly.
