# OPERA-X v3.14.0 Test Results

Base: `OPERA-X_Streamlit_Deployment_v3.13.2_Final.zip`

## Automated regression suite

Commands:

```bash
python3 -m compileall -q app.py opera scripts tests
pytest -q
```

Result: **102 passed, 1 skipped, 0 failed** (103 collected).

The skipped test is the existing opt-in real-browser wrapper. No test failed.

## Focused v3.14.0 verification

Command:

```bash
pytest -q tests/test_v3140_okpella_risk.py tests/test_roles.py tests/test_cement_register.py
```

Result: **10 passed, 0 failed**.

New coverage verifies:

- Risk Assessor grants only Risk Assessment creation/PDF export, not operational view or administration capabilities.
- Cement is selected directly and Job Risk Assessment is the default page.
- All other named pages fail the page-access check while remaining available to the navigation layer.
- Risk Assessor creation requires a department and persists `must_change_password=true`.
- The provisioning utility creates exactly eight `OkpellaRA_*` accounts and creates no previous `Okpella_*` usernames.
- The eight departments are Production, Mines, MIPS, Electrical, Mechanical, Instrumentation, Civil, and General.
- Provisioning changes only the live users file, preserves an unrelated live-data file, and is idempotent without password resets.
- Assessed By and Department participate in stale-result detection.
- Legacy assessment logs without department/account columns continue to load.
- Department filtering returns the expected assessment rows.
- Assessed By starts empty, is required, is persisted as the entered person name, and no longer defaults to the logged-in display name.
- The authorization block uses a single fixed shared grid with equal signature-row geometry.

## PDF visual verification

A four-page Cement P23 sample assessment was generated and its final page rendered to PNG. The rendered authorization section showed:

- both labels and values on the same top baseline;
- both signature lines at the same vertical position;
- both `Signature / Date` captions at the same vertical position;
- the placeholder `-` aligned with the assessed-by value.

The original reported offset was not present.
