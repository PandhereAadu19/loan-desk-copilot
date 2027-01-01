## Standard applicants

- Correct decisions: 10/10
- Wrong approvals: 0
- Correct fields: 50/50
- Salary slips read by AI: 10/10
- Note summaries written by AI: 9/10
- Average time per file: 7.9 s

| Case | Expected | Got | Wrong fields |
|---|---|---|---|
| A01 | Approve | Approve | - |
| A02 | Approve | Approve | - |
| A03 | Reject | Reject | - |
| A04 | Reject | Reject | - |
| A05 | Refer | Refer | - |
| A06 | Refer | Refer | - |
| A07 | Reject | Reject | - |
| A08 | Refer | Refer | - |
| A09 | Refer | Refer | - |
| A10 | Reject | Reject | - |

## Hard cases: different bank wording

- Correct decisions: 0/3
- Wrong approvals: 0
- Correct fields: 12/15
- Salary slips read by AI: 3/3
- Note summaries written by AI: 3/3
- Average time per file: 13.9 s

| Case | Expected | Got | Wrong fields |
|---|---|---|---|
| H01 | Reject | Refer | existing_emi: got 0, expected 28000 |
| H02 | Approve | Refer | bank_salary: got None, expected 80000 |
| H03 | Reject | Refer | bounces: got 0, expected 4 |
