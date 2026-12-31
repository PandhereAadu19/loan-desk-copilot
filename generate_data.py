"""Create 10 synthetic applicants: salary slip and bank statement PDFs, plus expected.csv."""
import csv
from datetime import date, timedelta
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table

OUT = Path("data")
STYLE = getSampleStyleSheet()
GRID = [("GRID", (0, 0), (-1, -1), 0.5, colors.black), ("FONTSIZE", (0, 0), (-1, -1), 8)]

# id, name, case, slip_net, bank_salary, emi, avg_balance, bounces, loan, months, decision, rules
APPLICANTS = [
    ("A01", "Asha Rao", "Clean salaried", 80000, 80000, 5000, 60000, 0, 300000, 36, "Approve", ""),
    ("A02", "Vikram Sen", "No loans", 55000, 55000, 0, 30000, 0, 200000, 24, "Approve", ""),
    ("A03", "Neha Kale", "Low income", 22000, 22000, 0, 15000, 0, 100000, 24, "Reject", "R1"),
    ("A04", "Rohan Das", "High EMIs", 60000, 60000, 28000, 25000, 0, 500000, 36, "Reject", "R2"),
    ("A05", "Meera Iyer", "Borderline FOIR", 50000, 50000, 17000, 20000, 0, 300000, 36, "Refer", "R2"),
    ("A06", "Imran Shaikh", "One bounce", 70000, 70000, 8000, 35000, 1, 300000, 36, "Refer", "R4"),
    ("A07", "Kiran Patil", "Many bounces", 65000, 65000, 10000, 18000, 4, 200000, 24, "Reject", "R4"),
    ("A08", "Sana Mirza", "Low balance", 45000, 45000, 5000, 4000, 0, 150000, 24, "Refer", "R3"),
    ("A09", "Arjun Nair", "Salary mismatch", 90000, 62000, 10000, 40000, 0, 400000, 48, "Refer", "R5"),
    ("A10", "Pooja Shah", "EMI and bounces", 40000, 40000, 12000, 14000, 2, 300000, 24, "Reject", "R2;R4"),
]


def make_pdf(path, title, info, rows):
    story = [Paragraph(title, STYLE["Title"]), Paragraph(info, STYLE["Normal"]),
             Spacer(1, 12), Table(rows, style=GRID, repeatRows=1)]
    SimpleDocTemplate(str(path)).build(story)


def statement_rows(salary, emi, avg_balance, bounces):
    """Three months of transactions whose average end-of-day balance equals avg_balance."""
    spend = max(300, avg_balance // 10 // 3 * 3)
    txns = []
    for month in (9, 10, 11):
        txns.append((date(2026, month, 1), "SALARY CREDIT", salary))
        if emi:
            txns.append((date(2026, month, 1), "LOAN EMI DEBIT", -emi))
        txns.append((date(2026, month, 1), "RENT AND HOUSEHOLD TRANSFER", -(salary - emi - spend)))
        for day in (8, 15, 22):
            txns.append((date(2026, month, day), "UPI PAYMENT", -(spend // 3)))
    for i in range(bounces):
        day = date(2026, 9 + i % 3, 10 + i)
        txns.append((day, "ECS DEBIT", -1500))
        txns.append((day, "ECS RETURN - PAYMENT BOUNCED", 1500))
    txns.sort(key=lambda t: t[0])

    days = [date(2026, 9, 1) + timedelta(n) for n in range(91)]
    change = [sum(a for d, _, a in txns if d <= day) for day in days]
    balance = round(avg_balance - sum(change) / len(days), 2)

    rows = [["Date", "Description", "Debit", "Credit", "Balance"],
            ["2026-09-01", "OPENING BALANCE", "", "", f"{balance:.2f}"]]
    for d, text, amount in txns:
        balance += amount
        rows.append([d.isoformat(), text, f"{-amount:.2f}" if amount < 0 else "",
                     f"{amount:.2f}" if amount > 0 else "", f"{balance:.2f}"])
    return rows


def main():
    OUT.mkdir(exist_ok=True)
    header = ["id", "case", "slip_net", "bank_salary", "existing_emi", "avg_balance",
              "bounces", "loan_amount", "tenure_months", "decision", "rules"]
    with open(OUT / "expected.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        for aid, name, case, slip, bank, emi, bal, bounce, loan, months, decision, rules in APPLICANTS:
            make_pdf(OUT / f"{aid}_salary_slip.pdf", "Salary Slip - November 2026",
                     f"Employee: {name} | Employer: Demo Tech Pvt Ltd (synthetic)",
                     [["Item", "Amount (Rs)"], ["Gross Pay", str(round(slip * 1.15))],
                      ["Deductions", str(round(slip * 1.15) - slip)], ["Net Pay", str(slip)]])
            make_pdf(OUT / f"{aid}_bank_statement.pdf", "Bank Statement - Sep to Nov 2026",
                     f"Account holder: {name} | Demo Bank (synthetic)",
                     statement_rows(bank, emi, bal, bounce))
            writer.writerow([aid, case, slip, bank, emi, bal, bounce, loan, months, decision, rules])
    print("Created 20 PDFs and expected.csv in data/")


if __name__ == "__main__":
    main()