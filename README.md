# 🏦 Loan Desk Copilot

Reads a loan applicant's salary slip and bank statement, checks a lending policy and drafts a decision note for a credit officer.

- **Live app:** https://loan-desk-copilot.streamlit.app
- **Demo video:** [add link]

> If the app is asleep, click **“Yes, get this app back up”** and wait a minute.

## The problem

A mid-sized NBFC processes hundreds of personal-loan applications a week. A credit officer spends about 40 minutes per file, and tired officers make mistakes.

**User:** the credit officer. The app drafts; the officer decides.

## Try it

1. Choose a sample applicant (**A05**), keep ₹3,00,000 and 36 months.
2. Click **Analyse**: the draft is **Refer**, because FOIR is 54.5%.
3. Change the tenure to 24 months: FOIR rises and the draft becomes **Reject**.
4. Pick a final decision and download the PDF.

## How it works

```mermaid
flowchart TD
    A[Salary slip and bank statement PDFs] --> B[pdfplumber reads text and tables]
    B --> C[AI reads net pay from salary slip]
    B --> D[Code reads bank transactions]
    C --> E[Code calculates EMI and FOIR]
    D --> E
    E --> F[Code applies rules R1 to R6]
    F --> G[Note: decision and findings from code, short summary from AI]
    G --> H[Officer adds remarks, decides, downloads PDF]
```

## Lending policy (invented for this project)

| Rule | Check | If it fails |
|---|---|---|
| R1 | Income at least ₹25,000 | Reject |
| R2 | FOIR, including the new EMI, up to 50% | Above 50% to 60%: Refer. Above 60%: Reject |
| R3 | Average bank balance at least ₹10,000 | Refer |
| R4 | No bounced payments | 1–2: Refer. 3 or more: Reject |
| R5 | Salary slip and bank salary differ by 10% or less | Refer |
| R6 | All bank transactions are recognised | Refer |

Any Reject gives **Reject**, otherwise any Refer gives **Refer**, otherwise **Approve**. Missing values give **Refer**.

- **Income:** the lower of the slip's net pay and the bank salary credit
- **EMI:** `P × r × (1 + r)^n / ((1 + r)^n − 1)` at an assumed 14% per year
- **FOIR:** `(existing EMIs + new EMI) / income`

## Key decisions

| Decision | Why |
|---|---|
| Maths and rules in code | Exact, repeatable and testable |
| AI reads the slip; a number not found in the PDF is rejected | Guards against made-up values |
| AI summary is dropped if it adds a number or names another decision | Keeps the note consistent with the rules |
| Unrecognised transactions are referred | Silently ignoring them caused wrong approvals in testing |
| Findings are locked; officer adds remarks | Keeps system output and human input separate |
| No database, RAG or agents | Not needed for this problem |

## Results

10 synthetic applicants, with expected answers written before the app was built.

| Measure | Result |
|---|---|
| Correct decisions | 10/10 |
| Correct extracted fields | 50/50 |
| Wrong approvals | 0 |
| Salary slips read by AI | 10/10 |
| Note summaries written by AI | 9/10 (1 used the template) |
| Average time per file | 7.9 s |

These documents share the layout the app was built for, so **10/10 does not show how it performs on real statements**.

### Where it goes wrong

Three hard cases word one transaction type differently.

| Case | Change | Expected | Got |
|---|---|---|---|
| H01 | Loan EMI shown as `NACH D- FINANCE CO` | Reject | Refer |
| H02 | Salary shown as `NEFT SAL NOV` | Approve | Refer |
| H03 | Bounce shown as `ECS REVERSAL` | Reject | Refer |

**0/3 correct.** The keyword-based reader misses these values. Before R6 was added, H01 and H03 were wrongly **approved**. Now all three are referred to the officer.

A limit of R6: a line containing a known word, such as `EMI` or `RENT` inside another word, can still be counted wrongly.

## Run locally

Needs Python 3.12 and a free [Groq](https://console.groq.com) API key.

```bash
pip install -r requirements.txt
cp .env.example .env        # Windows: copy .env.example .env
# add GROQ_API_KEY, and GROQ_MODEL=openai/gpt-oss-20b
streamlit run app.py
```

```bash
python -m pytest -q         # unit tests
python evaluate.py          # results on all test files
python generate_data.py     # recreate the synthetic documents
```

## Project structure

| File | Purpose |
|---|---|
| `app.py` | Streamlit screen |
| `extract.py` | Reads the two PDFs |
| `calculate.py` | EMI and FOIR |
| `rules.py` | Policy checks and decision |
| `note.py` | Decision note and summary checks |
| `report.py` | PDF export |
| `generate_data.py`, `data/` | Synthetic documents and expected answers |
| `evaluate.py`, `RESULTS.md` | Evaluation |
| `tests/` | Unit tests |

## What doesn't work yet

- Scanned or photographed documents
- Bank statement layouts or wording other than the test format
- Tampered documents, apart from the salary mismatch check
- Hindi or Marathi documents
- Login, saved decisions and an audit log

## What I'd do next

- Let AI label unfamiliar transactions while code still does the totals
- Test on more statement layouts
- OCR for scanned files
- Login and an audit log

## Cost, risk and privacy

- Built and run on free tiers (₹0). Free-tier rate limits would not suit hundreds of files a week without checking them first.
- The main risk is a misread statement. That is why a human makes the final decision.
- Salary slip text and findings are sent to an external AI API. All data here is synthetic; real data would need approval, masking or a self-hosted model.

## AI-use note

- **Claude:** planning, code (app, extraction, rules, note, PDF export), test data generator, tests, evaluation script, logo, UI design and this README.
- **Groq (`openai/gpt-oss-20b`):** used inside the app to read net pay and write the note summary.
- **My work:** set up, ran and checked each part, tested locally and live, committed and deployed.