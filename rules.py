"""Lending policy R1 to R6. Any Reject wins, then Refer, otherwise Approve."""
from calculate import emi, foir

REQUIRED = ("slip_net", "bank_salary", "existing_emi", "avg_balance", "bounces")


def evaluate_application(facts, loan_amount, months):
    missing = [k for k in REQUIRED if facts.get(k) is None]
    if missing:
        findings = [finding("Data", "Required values", ", ".join(missing) + " missing", "Refer")]
        if facts.get("unrecognised"):
            findings.append(finding("R6", "All bank transactions recognised",
                                    f"{facts['unrecognised']} unrecognised", "Refer"))
        return {"decision": "Refer", "findings": findings}

    income = min(facts["slip_net"], facts["bank_salary"])
    if income <= 0:
        return {"decision": "Refer",
                "findings": [finding("Data", "Income", "zero or negative", "Refer")]}

    new_emi = emi(loan_amount, months)
    ratio = foir(facts["existing_emi"], new_emi, income)
    gap = abs(facts["slip_net"] - facts["bank_salary"]) / facts["slip_net"] * 100
    bounces = facts["bounces"]
    unknown = facts.get("unrecognised", 0)

    findings = [
        finding("R1", "Income at least Rs 25,000", f"Rs {income:,.0f}",
                "Pass" if income >= 25000 else "Reject"),
        finding("R2", "FOIR up to 50%", f"{ratio:.1f}%",
                "Reject" if ratio > 60 else "Refer" if ratio > 50 else "Pass"),
        finding("R3", "Average balance at least Rs 10,000", f"Rs {facts['avg_balance']:,.0f}",
                "Pass" if facts["avg_balance"] >= 10000 else "Refer"),
        finding("R4", "No bounced payments", str(bounces),
                "Reject" if bounces >= 3 else "Refer" if bounces else "Pass"),
        finding("R5", "Slip and bank salary within 10%", f"{gap:.1f}% gap",
                "Pass" if gap <= 10 else "Refer"),
        finding("R6", "All bank transactions recognised", f"{unknown} unrecognised",
                "Refer" if unknown else "Pass"),
    ]
    results = {f["result"] for f in findings}
    decision = "Reject" if "Reject" in results else "Refer" if "Refer" in results else "Approve"
    return {"decision": decision, "income": income, "new_emi": round(new_emi),
            "foir": round(ratio, 1), "findings": findings}


def finding(rule, check, actual, result):
    return {"rule": rule, "check": check, "actual": actual, "result": result}
