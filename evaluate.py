"""Run the full pipeline on the test applicants and save the results."""
import csv
import time
from pathlib import Path

from extract import extract
from generate_data import make_pdf, statement_rows
from note import write_note
from rules import evaluate_application

FIELDS = ("slip_net", "bank_salary", "existing_emi", "avg_balance", "bounces")
# Hard cases: same applicant, but the bank words a transaction differently.
HARD = [("H01", "A04", "LOAN EMI DEBIT", "NACH D- FINANCE CO"),
        ("H02", "A01", "SALARY CREDIT", "NEFT SAL NOV"),
        ("H03", "A07", "ECS RETURN - PAYMENT BOUNCED", "ECS REVERSAL - INSUFFICIENT FUNDS")]


def run(case_id, slip, statement, expected):
    start = time.perf_counter()
    facts = extract(slip, statement)
    result = evaluate_application(facts, int(expected["loan_amount"]), int(expected["tenure_months"]))
    note = write_note(result)
    seconds = time.perf_counter() - start
    wrong = [f"{k}: got {facts[k]}, expected {expected[k]}" for k in FIELDS if facts[k] != int(expected[k])]
    return {"id": case_id, "expected": expected["decision"], "got": result["decision"], "wrong": wrong,
            "seconds": seconds, "slip_ai": facts["read_by"] == "AI", "note_ai": note["written_by"] == "AI"}


def hard_statement(case_id, expected, old, new):
    rows = statement_rows(*(int(expected[k]) for k in ("bank_salary", "existing_emi", "avg_balance", "bounces")))
    rows = [[new if cell == old else cell for cell in row] for row in rows]
    path = Path("data/hard") / f"{case_id}_bank_statement.pdf"
    make_pdf(path, "Bank Statement - Sep to Nov 2026", "Demo Bank (synthetic)", rows)
    return path


def summary(name, results):
    total = len(results)
    lines = [f"## {name}", "",
             f"- Correct decisions: {sum(r['got'] == r['expected'] for r in results)}/{total}",
             f"- Wrong approvals: {sum(r['got'] == 'Approve' != r['expected'] for r in results)}",
             f"- Correct fields: {total * len(FIELDS) - sum(len(r['wrong']) for r in results)}/{total * len(FIELDS)}",
             f"- Salary slips read by AI: {sum(r['slip_ai'] for r in results)}/{total}",
             f"- Note summaries written by AI: {sum(r['note_ai'] for r in results)}/{total}",
             f"- Average time per file: {sum(r['seconds'] for r in results) / total:.1f} s", "",
             "| Case | Expected | Got | Wrong fields |", "|---|---|---|---|"]
    lines += [f"| {r['id']} | {r['expected']} | {r['got']} | {'; '.join(r['wrong']) or '-'} |" for r in results]
    return "\n".join(lines) + "\n"


def main():
    with open("data/expected.csv") as f:
        cases = {c["id"]: c for c in csv.DictReader(f)}
    main_results = [run(i, f"data/{i}_salary_slip.pdf", f"data/{i}_bank_statement.pdf", c)
                    for i, c in cases.items()]

    Path("data/hard").mkdir(exist_ok=True)
    hard_results = [run(case_id, f"data/{base}_salary_slip.pdf",
                        hard_statement(case_id, cases[base], old, new), cases[base])
                    for case_id, base, old, new in HARD]

    report = (summary("Standard applicants", main_results) + "\n"
              + summary("Hard cases: different bank wording", hard_results))
    Path("RESULTS.md").write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
