"""Pull facts from the two PDFs. Code reads the bank statement; AI reads the salary slip."""
import json
import os
import re
from datetime import date, timedelta

import pdfplumber
from dotenv import load_dotenv

load_dotenv()

# Transaction wording the reader understands. Anything else goes to the officer.
KNOWN = ("OPENING BALANCE", "SALARY", "EMI", "RETURN", "RENT", "UPI PAYMENT", "ECS DEBIT")


def table_rows(pdf_file):
    """Return (page_number, row) for every table row in the PDF."""
    with pdfplumber.open(pdf_file) as pdf:
        return [(n, row) for n, page in enumerate(pdf.pages, 1)
                for table in page.extract_tables() for row in table]


def number(text):
    return float(str(text).replace(",", "")) if text else 0.0


def read_statement(pdf_file):
    rows = [(n, r) for n, r in table_rows(pdf_file) if r[0] != "Date"]
    if not rows:
        raise ValueError("No transactions found. Is this a text PDF bank statement?")

    closing = {date.fromisoformat(r[0]): number(r[4]) for _, r in rows}  # last row of a day wins
    # The statement covers whole months, so count up to the end of the last month.
    end = (max(closing).replace(day=28) + timedelta(4)).replace(day=1) - timedelta(1)
    day, balance, balances = min(closing), 0.0, []
    while day <= end:
        balance = closing.get(day, balance)
        balances.append(balance)
        day += timedelta(1)

    months = len({(d.year, d.month) for d in closing})
    salary = [(n, r) for n, r in rows if "SALARY" in r[1]]
    emi = [(n, r) for n, r in rows if "EMI" in r[1]]
    bounces = [(n, r) for n, r in rows if "RETURN" in r[1]]
    unknown = [(n, r) for n, r in rows if not any(word in r[1] for word in KNOWN)]
    return {
        "unrecognised": len(unknown),
        "bank_salary": round(sum(number(r[3]) for _, r in salary) / months) if salary else None,
        "existing_emi": round(sum(number(r[2]) for _, r in emi) / months),
        "avg_balance": round(sum(balances) / len(balances)),
        "bounces": len(bounces),
        "evidence": [f"Page {n}: {r[0]} {r[1]} {r[2] or r[3]}" for n, r in salary + emi + bounces]
        + [f"UNRECOGNISED, page {n}: {r[0]} {r[1]} {r[2] or r[3]}" for n, r in unknown],
    }


def ask_ai(text):
    from groq import Groq
    reply = Groq().chat.completions.create(
        model=os.getenv("GROQ_MODEL") or "openai/gpt-oss-20b",
        temperature=0,
        response_format={"type": "json_object"},
        messages=[{"role": "user", "content":
                   'Return JSON {"net_pay": number} with the monthly net pay in this salary slip. '
                   "Use null if it is missing.\n\n" + text}],
    )
    return json.loads(reply.choices[0].message.content)["net_pay"]


def read_salary_slip(pdf_file):
    with pdfplumber.open(pdf_file) as pdf:
        text = "\n".join(page.extract_text() or "" for page in pdf.pages)
    in_document = {float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", text)}

    try:
        value = float(ask_ai(text))
        if value in in_document:  # reject numbers the AI made up
            return {"slip_net": round(value), "read_by": "AI"}
    except Exception as error:
        print(f"AI reading failed, using code instead: {error}")

    match = re.search(r"Net Pay\D*([\d,]+)", text)
    return {"slip_net": round(number(match[1])) if match else None, "read_by": "code"}


def extract(slip_pdf, statement_pdf):
    return {**read_salary_slip(slip_pdf), **read_statement(statement_pdf)}
