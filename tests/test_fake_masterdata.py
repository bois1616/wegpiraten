"""Faker-Daten decken reproduzierbare Fachfälle ohne reale Kundendatensätze ab."""

import pytest

pytest.importorskip("faker")

from tools.create_fake_masterdata import fake_records


def test_faker_seed_and_explicit_report_scenarios() -> None:
    records, cases = fake_records(20261012)
    assert fake_records(20261012) == (records, cases)
    assert fake_records(20261013)[0]["person"][0]["first_name"] != records["person"][0]["first_name"]
    assert len(cases) == 29
    assert len(records["mandate"]) == 26
    assert not any(r["mandate_choice"] == "A26923" for r in records["report"])
    assert sum(r["report_id"] == "R9001" for r in records["report"]) == 2
    assert all(r["last_name"].startswith("TEST ") for r in records["person"])


def test_fake_periods_and_shared_adults_have_distinct_roles() -> None:
    records, _ = fake_records()
    periods = [r for r in records["relation_mandate_emp"] if r["mandate_id"] == "A26906"]
    assert [r["employee_id"] for r in periods] == ["M9001", "M9002", "M9003"]
    assert periods[0]["valid_to"].isoformat()[:10] == "2026-07-31"
    assert periods[1]["valid_from"].isoformat()[:10] == "2026-08-01"
    links = [r for r in records["person_related_person"] if r["related_person_id"] == "BP9001"]
    assert {r["person_id"] for r in links} == {"C9001", "C9002", "C9005"}
    assert {r["role"] for r in links} == {"Mutter", "Bezugsperson"}
