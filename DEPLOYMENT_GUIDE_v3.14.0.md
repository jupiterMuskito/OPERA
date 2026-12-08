# OPERA-X v3.14.0 Deployment Guide — DDF Server

## Files delivered separately

1. `OPERA-X_v3.14.0_Code_Only_Update.zip` — safe code-only repository update; no live data.
2. `OPERA-X_v3.14.0_OkpellaRA_Temporary_Credentials.csv` — confidential; do not commit to Git.
3. `CHANGE_MANIFEST_v3.14.0_vs_v3.13.2.md` — exact changed/added file list.
4. `TEST_RESULTS_v3.14.0.md` — verification results.

## 1. Back up the two live files that may receive new rows

```bash
stamp=$(date +%Y%m%d-%H%M%S)
mkdir -p /home/ddf_john.akukuata/opera_data_backups/v3.14.0-$stamp
cp -a /home/ddf_john.akukuata/opera_data/shared/users.csv \
  /home/ddf_john.akukuata/opera_data_backups/v3.14.0-$stamp/users.csv
cp -a /home/ddf_john.akukuata/opera_data/business_units/cement/risk_assessments.csv \
  /home/ddf_john.akukuata/opera_data_backups/v3.14.0-$stamp/risk_assessments.csv
```

The assessment log is backed up for rollback; deployment itself does not rewrite it.

## 2. Apply through Git

Extract the code-only ZIP at the root of the Git working copy used to publish OPERA-X, then review, commit, and push:

```bash
unzip -o OPERA-X_v3.14.0_Code_Only_Update.zip -d /path/to/OPERA-repository
cd /path/to/OPERA-repository
git status --short
git add -A
git commit -m "Release OPERA-X v3.14.0 Okpella risk assessment access"
git push
```

On the DDF server:

```bash
cd /home/ddf_john.akukuata/OPERA
git status --short
git pull --ff-only
cat VERSION
```

Expected version: `3.14.0`.

Do **not** copy any `data/` folder into `/home/ddf_john.akukuata/opera_data`, and do not run the seed script.

## 3. Place the confidential credentials CSV outside the repository

Upload the separately delivered credentials CSV to:

```text
/home/ddf_john.akukuata/OkpellaRA_Temporary_Credentials_v3.14.0.csv
```

Then restrict it:

```bash
chmod 600 /home/ddf_john.akukuata/OkpellaRA_Temporary_Credentials_v3.14.0.csv
```

## 4. Provision the eight accounts in live data

```bash
cd /home/ddf_john.akukuata/OPERA
.venv/bin/python scripts/provision_okpella_risk_users.py \
  --data-root /home/ddf_john.akukuata/opera_data \
  --credentials /home/ddf_john.akukuata/OkpellaRA_Temporary_Credentials_v3.14.0.csv
```

Expected result on the first run: `Created 8 account(s)` and `Updated 0 existing account(s)`.

The normal command is idempotent: if rerun, it preserves passwords for matching accounts. Use `--reset-existing-passwords` only when intentionally resetting all matching accounts to the delivered temporary passwords.

## 5. Verify account metadata without exposing password hashes

```bash
cd /home/ddf_john.akukuata/OPERA
OPERA_DATA_DIR=/home/ddf_john.akukuata/opera_data .venv/bin/python - <<'PY'
from opera import storage
u = storage.read_csv(storage.DATA_ROOT / "shared" / "users.csv")
view = u[u["username"].str.startswith("okpellara_")][
    ["username", "display_name", "role", "business_units", "department", "start_page", "active", "must_change_password"]
]
print(view.to_string(index=False))
assert len(view) == 8
assert set(view["department"]) == {"Production", "Mines", "MIPS", "Electrical", "Mechanical", "Instrumentation", "Civil", "General"}
assert set(view["role"]) == {"Risk Assessor"}
assert set(view["business_units"]) == {"cement"}
assert set(view["start_page"]) == {"Job Risk Assessment"}
assert set(view["must_change_password"]) == {"true"}
assert not u["username"].str.startswith("okpella_").any()
PY
```

## 6. Restart the Streamlit application

```bash
bash /home/ddf_john.akukuata/OPERA/start_opera.sh
```

The pipeline scheduler is unchanged; do not restart it.

## 7. Acceptance checks

1. Sign in with one delivered temporary credential.
2. Change the password when prompted, then sign in again.
3. Confirm the app opens Cement directly on Risk Assessment.
4. Confirm other navigation items remain visible but show the restriction message.
5. Confirm `Assessed By *` is empty and generation is blocked until it is filled.
6. Generate an assessment and confirm the register row has the mapped department.
7. Filter the Risk Assessment Register by that department.
8. Download the PDF and confirm both authorization labels, values, signature lines, and captions align.
9. Repeat a quick login check for `OkpellaRA_General`; its department must be `General`.

After account hand-off, remove the server copy of the credentials file:

```bash
shred -u /home/ddf_john.akukuata/OkpellaRA_Temporary_Credentials_v3.14.0.csv 2>/dev/null || \
  rm -f /home/ddf_john.akukuata/OkpellaRA_Temporary_Credentials_v3.14.0.csv
```

## Rollback

```bash
cd /home/ddf_john.akukuata/OPERA
git log --oneline -5
git revert <v3.14.0-commit-sha>
cp -a /home/ddf_john.akukuata/opera_data_backups/v3.14.0-<timestamp>/users.csv \
  /home/ddf_john.akukuata/opera_data/shared/users.csv
bash /home/ddf_john.akukuata/OPERA/start_opera.sh
```

Restore the backed-up assessment log only if a post-deployment assessment must also be discarded.
