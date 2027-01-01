import base64
import os
from html import escape

import streamlit as st

from extract import extract
from note import write_note
from report import note_pdf
from rules import evaluate_application

LOGO = "assets/logo.png"
st.set_page_config(page_title="Loan Desk Copilot", page_icon=LOGO, layout="wide")
st.logo(LOGO, size="large")

try:  # on Streamlit Cloud the key comes from Secrets; locally from .env
    for name in ("GROQ_API_KEY", "GROQ_MODEL"):
        if name in st.secrets:
            os.environ[name] = st.secrets[name]
except FileNotFoundError:
    pass

STYLE = """<style>
.hero {background:linear-gradient(120deg,#0f2a6b,#2563eb);color:white;padding:24px 28px;border-radius:16px;margin-bottom:18px}
.hero img {height:42px;vertical-align:middle;margin-right:12px}
.hero h1 {color:white;margin:0;padding:0;font-size:30px}
.hero p {margin:6px 0 0;opacity:.85}
.banner {padding:18px 24px;border-radius:14px;font-size:24px;font-weight:700;border-left:8px solid;margin-bottom:16px}
.Approve,.Pass {background:#dcfce7;color:#166534}
.Refer {background:#fef3c7;color:#92400e}
.Reject {background:#fee2e2;color:#991b1b}
.card {background:#94a3b814;border:1px solid #94a3b855;border-radius:14px;padding:16px;box-shadow:0 2px 8px #0f172a0f}
.card span {opacity:.7;font-size:14px}
.card b {display:block;font-size:24px}
.checks {width:100%;border-collapse:collapse;background:#94a3b814;border-radius:12px;overflow:hidden}
.checks td,.checks th {padding:10px 14px;text-align:left;border-bottom:1px solid #94a3b855}
.pill {padding:3px 12px;border-radius:20px;font-weight:600;font-size:13px}
</style>"""
st.markdown(STYLE, unsafe_allow_html=True)
with open(LOGO, "rb") as f:
    logo_data = base64.b64encode(f.read()).decode()
st.markdown(f'<div class="hero"><h1><img src="data:image/png;base64,{logo_data}">Loan Desk Copilot</h1>'
            '<p>Drafts a decision note. The credit officer makes the final call.</p></div>',
            unsafe_allow_html=True)

with st.sidebar:
    st.header("Application")
    sample = st.selectbox("Sample applicant", ["Upload my own"] + [f"A{i:02d}" for i in range(1, 11)])
    if sample == "Upload my own":
        slip = st.file_uploader("Salary slip (PDF)", type="pdf")
        statement = st.file_uploader("Bank statement (PDF)", type="pdf")
    else:
        slip = f"data/{sample}_salary_slip.pdf"
        statement = f"data/{sample}_bank_statement.pdf"
    amount = st.number_input("Loan amount (Rs)", 10000, 5000000, 300000, 10000)
    months = st.number_input("Tenure (months)", 6, 84, 36, 6)
    analyse = st.button("Analyse", type="primary")

inputs = (sample, getattr(slip, "file_id", slip), getattr(statement, "file_id", statement), amount, months)
if st.session_state.get("inputs") != inputs:  # never show a result for old inputs
    st.session_state.pop("result", None)
    st.session_state["inputs"] = inputs

if analyse:
    if not (slip and statement):
        st.warning("Please upload both PDFs.")
    else:
        try:
            with st.spinner("Reading documents..."):
                facts = extract(slip, statement)
                result = evaluate_application(facts, amount, months)
                st.session_state["result"] = (facts, result, write_note(result))
        except Exception as error:
            st.error(f"Could not read these documents: {error}")

if "result" not in st.session_state:
    st.info("Choose a sample applicant or upload two PDFs, then click Analyse.")
    st.stop()

facts, result, note = st.session_state["result"]
decision = result["decision"]
icon = {"Approve": "✅", "Refer": "⚠️", "Reject": "⛔"}[decision]
st.markdown(f'<div class="banner {decision}">{icon} Draft decision: {decision.upper()}</div>',
            unsafe_allow_html=True)


def money(value):
    return "Not found" if value is None else f"Rs {value:,.0f}"


def card(column, label, value):
    column.markdown(f'<div class="card"><span>{label}</span><b>{escape(str(value))}</b></div>',
                    unsafe_allow_html=True)


cards = st.columns(4)
card(cards[0], "Income used", money(result.get("income")))
card(cards[1], "FOIR", f"{result['foir']}%" if "foir" in result else "Not calculated")
card(cards[2], "Average balance", money(facts.get("avg_balance")))
card(cards[3], "Bounced payments", facts.get("bounces", "Not found"))

st.subheader("Policy checks")
rows = "".join(
    f'<tr><td><b>{f["rule"]}</b></td><td>{escape(f["check"])}</td><td>{escape(f["actual"])}</td>'
    f'<td><span class="pill {f["result"]}">{f["result"]}</span></td></tr>'
    for f in result["findings"])
st.markdown(f'<table class="checks"><tr><th>Rule</th><th>Check</th><th>Actual</th><th>Result</th></tr>{rows}</table>',
            unsafe_allow_html=True)
st.write("")

with st.expander("Where the numbers come from"):
    st.write(f"Salary slip net pay: {money(facts.get('slip_net'))} (read by {facts['read_by']})")
    st.write(f"New EMI: {money(result.get('new_emi'))} at 14% per year, calculated in code")
    st.write("Bank statement lines:")
    st.code("\n".join(facts["evidence"]) or "No matching lines", language=None)

st.subheader("Decision note")
with st.container(border=True):
    st.markdown(note["note"])
remarks = st.text_area("Officer's remarks (optional)", key=f"remarks-{hash(inputs)}")
text = note["note"] + (f"\n\nOfficer's remarks: {remarks}" if remarks else "")
final = st.radio("Officer's final decision", ["Approve", "Refer", "Reject"], index=None,
                 horizontal=True, key=f"final-{hash(inputs)}")
if final:
    st.markdown(f'<div class="banner {final}">Officer\'s final decision: {final.upper()}</div>',
                unsafe_allow_html=True)
    st.download_button("📄 Download PDF", note_pdf(text, final), "decision_note.pdf", "application/pdf",
                       type="primary")
else:
    st.caption("Select a final decision to download the note.")
