import csv
from pathlib import Path

import pandas as pd
import pytest
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm

from app import PAGES, _risk_form_signature, risk_assessment_register
from opera import auth, storage
from opera.risk_pdf import _authorization_table
from scripts.provision_okpella_risk_users import EXPECTED, provision


ROOT = Path(__file__).resolve().parents[1]


def test_risk_assessor_role_is_single_bu_direct_landing_and_risk_only():
    user = auth.User(
        "okpellara_production", "OkpellaRA_Production", "Risk Assessor", ("cement",),
        department="Production",
    )
    assert user.start_page == "Job Risk Assessment"
    assert auth.default_business_unit(user) == "cement"
    assert auth.default_page(user) == "Job Risk Assessment"
    assert auth.allowed(user, "risk") and auth.allowed(user, "export")
    assert not auth.allowed(user, "view") and not auth.allowed(user, "configure")
    assert auth.can_access_page(user, "Job Risk Assessment")
    assert all(not auth.can_access_page(user, page) for page in PAGES if page != "Job Risk Assessment")


def test_create_user_persists_department_and_forces_first_login_password_change(monkeypatch, tmp_path):
    monkeypatch.setattr(storage, "DATA_ROOT", tmp_path)
    users_path = tmp_path / "shared" / "users.csv"
    storage.atomic_write_csv(users_path, pd.DataFrame(columns=[
        "username", "display_name", "password_hash", "role", "business_units", "active",
        "must_change_password", "department", "start_page", "failed_attempts", "lock_until",
    ]))
    created = auth.create_user(
        "OkpellaRA_Mines", "OkpellaRA_Mines", "Risk Assessor", ["cement"],
        "Temporary1234", department="Mines",
    )
    assert created.username == "okpellara_mines"
    assert created.department == "Mines"
    assert created.must_change_password
    assert created.start_page == "Job Risk Assessment"
    saved = storage.read_csv(users_path).iloc[0]
    assert saved["business_units"] == "cement"
    assert saved["department"] == "Mines"
    assert saved["must_change_password"] == "true"
    with pytest.raises(ValueError, match="require a department"):
        auth.create_user("missing-dept", "Missing", "Risk Assessor", ["cement"], "Temporary1234")


def _write_credentials(path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["username", "temporary_password", "department"])
        writer.writeheader()
        for username, department in EXPECTED.items():
            writer.writerow({
                "username": username,
                "temporary_password": f"Ox!{department}Temp2026",
                "department": department,
            })


def test_provision_script_updates_only_live_users_file_and_is_idempotent(tmp_path):
    data_root = tmp_path / "opera_data"
    users_path = data_root / "shared" / "users.csv"
    storage.atomic_write_csv(users_path, pd.DataFrame([{
        "username": "viewer", "display_name": "Viewer", "password_hash": auth.hash_password("ViewerPassword2026"),
        "role": "Viewer", "business_units": "cement", "active": "true", "must_change_password": "false",
        "failed_attempts": "0", "lock_until": "",
    }]))
    untouched = data_root / "business_units" / "cement" / "events.csv"
    untouched.parent.mkdir(parents=True)
    untouched.write_text("event_id,title\nE1,Keep me\n", encoding="utf-8")
    credentials = tmp_path / "credentials.csv"
    _write_credentials(credentials)

    created, updated = provision(data_root, credentials)
    assert len(created) == 8 and not updated
    assert untouched.read_text(encoding="utf-8") == "event_id,title\nE1,Keep me\n"
    users = storage.read_csv(users_path)
    okpella = users[users["username"].str.startswith("okpellara_")]
    assert set(okpella["username"]) == set(EXPECTED)
    assert not users["username"].str.startswith("okpella_").any()
    assert set(okpella["department"]) == set(EXPECTED.values())
    assert set(okpella["role"]) == {"Risk Assessor"}
    assert set(okpella["business_units"]) == {"cement"}
    assert set(okpella["start_page"]) == {"Job Risk Assessment"}
    assert set(okpella["must_change_password"]) == {"true"}
    hashes = dict(zip(okpella["username"], okpella["password_hash"]))

    created_again, updated_again = provision(data_root, credentials)
    assert not created_again and len(updated_again) == 8
    rerun = storage.read_csv(users_path)
    assert hashes == dict(zip(rerun[rerun["username"].str.startswith("okpellara_")]["username"], rerun[rerun["username"].str.startswith("okpellara_")]["password_hash"]))


def test_assessed_by_and_department_participate_in_stale_result_signature():
    values = {
        "mode": "Manual / no preset", "description": "Inspect conveyor", "tags": ["Inspection"],
        "location": "Kiln", "equipment_type": "Conveyor", "equipment": "CV-01",
        "motion": "Static", "status": "Shutdown/Isolated", "assessed_by": "Ada Example / 1234",
        "department": "Production",
    }
    baseline = _risk_form_signature(values)
    for field in ("assessed_by", "department"):
        changed = dict(values)
        changed[field] += " changed"
        assert _risk_form_signature(changed) != baseline


def test_risk_register_is_backward_compatible_and_filterable_by_department(monkeypatch, tmp_path):
    monkeypatch.setattr(storage, "DATA_ROOT", tmp_path)
    path = storage.bu_dir("cement") / "risk_assessments.csv"
    storage.atomic_write_csv(path, pd.DataFrame([
        {"serial": "A", "assessed_by": "A Person", "department": "Production", "account": "okpellara_production"},
        {"serial": "B", "assessed_by": "B Person", "department": "Mines", "account": "okpellara_mines"},
    ]))
    assert list(risk_assessment_register("cement", "Production")["serial"]) == ["A"]
    assert len(risk_assessment_register("cement", "All")) == 2

    legacy = storage.bu_dir("legacy") / "risk_assessments.csv"
    storage.atomic_write_csv(legacy, pd.DataFrame([{"serial": "OLD", "assessed_by": "legacy-user"}]))
    legacy_view = risk_assessment_register("legacy")
    assert "department" in legacy_view and "account" in legacy_view
    assert legacy_view.iloc[0]["department"] == ""


def test_assessed_by_field_starts_empty_is_required_and_is_written_as_the_person_name():
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    risk = source[source.index("def page_risk"):source.index("def page_lessons")]
    assert '"risk_assessed_by": ""' in risk
    assert '"Assessed By *"' in risk
    assert '("Assessed By", form_values["assessed_by"])' in risk
    assert '"assessed_by": form_values["assessed_by"]' in risk
    assert '"department": user.department' in risk
    assert '"assessed_by": user.display_name' not in risk


def test_authorization_layout_uses_one_fixed_shared_grid_for_both_columns():
    width = A4[0] - 28 * mm
    table = _authorization_table("Ada Example", "-", width)
    assert len(table._cellvalues) == 3
    assert all(len(row) == 5 for row in table._cellvalues)
    assert table._rowHeights == [10 * mm, 10 * mm, 5 * mm]
    wrapped_width, wrapped_height = table.wrap(width, 100 * mm)
    assert wrapped_width == pytest.approx(width)
    assert wrapped_height == pytest.approx(25 * mm)
