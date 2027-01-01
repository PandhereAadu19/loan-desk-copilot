import csv

import pytest

from calculate import emi
from rules import evaluate_application

with open("data/expected.csv") as f:
    CASES = list(csv.DictReader(f))

FIELDS = ("slip_net", "bank_salary", "existing_emi", "avg_balance", "bounces")


def test_emi():
    assert round(emi(300000, 36)) == 10253


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_decision(case):
    facts = {k: int(case[k]) for k in FIELDS}
    result = evaluate_application(facts, int(case["loan_amount"]), int(case["tenure_months"]))
    failed = [f["rule"] for f in result["findings"] if f["result"] != "Pass"]
    assert result["decision"] == case["decision"]
    assert failed == [r for r in case["rules"].split(";") if r]


def test_missing_value_is_referred():
    assert evaluate_application({}, 100000, 12)["decision"] == "Refer"


def test_unrecognised_transaction_is_referred():
    facts = {"slip_net": 80000, "bank_salary": 80000, "existing_emi": 0,
             "avg_balance": 60000, "bounces": 0, "unrecognised": 1}
    assert evaluate_application(facts, 100000, 12)["decision"] == "Refer"
