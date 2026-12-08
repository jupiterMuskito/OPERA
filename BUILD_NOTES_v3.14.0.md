# OPERA-X v3.14.0 Build Notes

Base: `OPERA-X_Streamlit_Deployment_v3.13.2_Final.zip`

## Summary

v3.14.0 enables controlled Okpella use of the Job Risk Assessment workflow. It adds a dedicated Risk Assessor role, direct Cement business-unit and Risk Assessment landing, automatic department tagging, a filterable assessment register, compulsory assessor identification, and corrected PDF authorization alignment.

## Eight Okpella Risk Assessor accounts

The one-time provisioning utility creates only these requested accounts:

- `OkpellaRA_Production` — Production
- `OkpellaRA_Mines` — Mines
- `OkpellaRA_MIPS` — MIPS
- `OkpellaRA_Electrical` — Electrical
- `OkpellaRA_Mechanical` — Mechanical
- `OkpellaRA_Instrumentation` — Instrumentation
- `OkpellaRA_Civil` — Civil
- `OkpellaRA_General` — General

Usernames are case-insensitive in authentication and are normalized to lower case in `users.csv`. Display names preserve the requested form. No previous `Okpella_*` account names are provisioned.

Each account:

- has role `Risk Assessor`;
- is fixed to business unit `cement` (Okpella / Cement);
- lands on `Job Risk Assessment` after login and required first-login password change;
- sees the normal navigation, but every non-risk page displays an access restriction instead of page content;
- can create and download risk assessments, but has no operational-data or administration privileges;
- automatically writes its mapped department to every new assessment.

## Assessed By

- The field is now labelled `Assessed By *`.
- It deliberately starts empty; the logged-in account name is not used as a default.
- Generation is blocked until the assessor enters a name or staff ID.
- The entered value is saved to `risk_assessments.csv`, included in stale-result detection, audit details, and the PDF authorization section.

## Department register filtering

The live `risk_assessments.csv` schema grows backward-compatibly on the first new write with `department` and `account` columns. Existing rows remain intact. The Risk Assessment page includes a register expander with a Department filter; department accounts default to their own department when matching rows exist.

## PDF authorization alignment

The authorization block now uses one shared fixed-row table for both signatory columns. Both labels and values share the same top row, both signature lines share the same row, and both `Signature / Date` captions share the same row. A wrapped label can no longer push the right signature area below the left.

## Live-data impact

- Do **not** copy the package `data/` directory to the server.
- Do **not** run `scripts/seed_data.py` against live data.
- The code-only ZIP contains no `opera_data` content.
- `scripts/provision_okpella_risk_users.py` updates only `opera_data/shared/users.csv` and preserves every unrelated user and file.
- New risk assessment rows add department/account columns automatically; no destructive migration is required.

## Restart impact

Restart only the Streamlit application:

```bash
bash /home/ddf_john.akukuata/OPERA/start_opera.sh
```

The data-pipeline scheduler is unchanged and does not need a restart.
