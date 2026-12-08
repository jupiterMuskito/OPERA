#!/usr/bin/env python3
"""Provision the seven fixed Okpella Risk Assessor accounts without reseeding data."""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from opera import auth, storage  # noqa: E402

EXPECTED = {
    "okpellara_production": "Production",
    "okpellara_mines": "Mines",
    "okpellara_mips": "MIPS",
    "okpellara_electrical": "Electrical",
    "okpellara_mechanical": "Mechanical",
    "okpellara_instrumentation": "Instrumentation",
    "okpellara_civil": "Civil",
    "okpellara_general": "General",
}


def load_credentials(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    required = {"username", "temporary_password", "department"}
    if not rows or not required.issubset(rows[0]):
        raise ValueError("Credentials CSV must contain username, temporary_password and department columns.")
    normalized: list[dict[str, str]] = []
    seen: set[str] = set()
    for row in rows:
        username = str(row["username"]).strip().lower()
        password = str(row["temporary_password"]).strip()
        department = str(row["department"]).strip()
        if username not in EXPECTED or EXPECTED[username] != department:
            raise ValueError(f"Unexpected Okpella account mapping: {username!r} / {department!r}.")
        if len(password) < 12 or not (any(c.isupper() for c in password) and any(c.islower() for c in password) and any(c.isdigit() for c in password)):
            raise ValueError(f"Temporary password for {username} does not meet the OPERA-X password policy.")
        if username in seen:
            raise ValueError(f"Duplicate credentials row for {username}.")
        seen.add(username)
        normalized.append({"username": username, "temporary_password": password, "department": department})
    missing = set(EXPECTED) - seen
    if missing:
        raise ValueError("Credentials CSV is missing: " + ", ".join(sorted(missing)))
    return normalized


def provision(data_root: Path, credentials_path: Path, reset_existing_passwords: bool = False) -> tuple[list[str], list[str]]:
    previous_root = storage.DATA_ROOT
    try:
        storage.DATA_ROOT = data_root.expanduser().resolve()
        users_path = storage.DATA_ROOT / "shared" / "users.csv"
        if not users_path.is_file():
            raise FileNotFoundError(f"Live users file not found: {users_path}")
        users = storage.read_csv(users_path)
        if "username" not in users:
            raise ValueError(f"Live users file has no username column: {users_path}")

        created: list[str] = []
        updated: list[str] = []
        for item in load_credentials(credentials_path):
            username = item["username"]
            hit = users["username"].astype(str).str.lower() == username
            values = {
                "display_name": f"OkpellaRA_{item['department']}",
                "role": "Risk Assessor",
                "business_units": "cement",
                "active": "true",
                "department": item["department"],
                "start_page": auth.RISK_ASSESSMENT_PAGE,
                "failed_attempts": "0",
                "lock_until": "",
            }
            if hit.any():
                for column, value in values.items():
                    users.loc[hit, column] = value
                if reset_existing_passwords:
                    users.loc[hit, "password_hash"] = auth.hash_password(item["temporary_password"])
                    users.loc[hit, "must_change_password"] = "true"
                updated.append(username)
            else:
                row = {
                    "username": username,
                    **values,
                    "password_hash": auth.hash_password(item["temporary_password"]),
                    "must_change_password": "true",
                }
                users = pd.concat([users, pd.DataFrame([row])], ignore_index=True)
                created.append(username)

        storage.atomic_write_csv(users_path, users)
        return created, updated
    finally:
        storage.DATA_ROOT = previous_root


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, required=True, help="Live OPERA data root, normally /home/ddf_john.akukuata/opera_data")
    parser.add_argument("--credentials", type=Path, required=True, help="Secure CSV delivered separately from the code-only ZIP")
    parser.add_argument(
        "--reset-existing-passwords", action="store_true",
        help="Reset matching existing accounts to the delivered temporary passwords and force a first-login change.",
    )
    args = parser.parse_args()
    created, updated = provision(args.data_root, args.credentials, args.reset_existing_passwords)
    print(f"Created {len(created)} account(s): {', '.join(created) or 'none'}")
    print(f"Updated {len(updated)} existing account(s): {', '.join(updated) or 'none'}")
    print("Temporary passwords were not printed. Keep the credentials CSV secure and delete the server copy after hand-off.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
