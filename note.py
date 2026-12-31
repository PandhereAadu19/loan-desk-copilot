"""Draft the decision note. Code writes the decision and numbers; AI adds a short summary."""
import os
import re

from dotenv import load_dotenv

load_dotenv()

WORDS = {"Approve": r"\bapprov", "Reject": r"\breject", "Refer": r"\brefer(red|ral)?\b"}


def numbers(text):
    return set(re.findall(r"\d+(?:\.\d+)?", text.replace(",", "")))


def facts_block(result):
    lines = [f"Draft decision: {result['decision'].upper()}", "", "Findings:"]
    lines += [f"- {f['rule']} ({f['check']}): {f['actual']} -> {f['result']}"
              for f in result["findings"]]
    return "\n".join(lines)


def template_summary(result):
    failed = [f for f in result["findings"] if f["result"] != "Pass"]
    if not failed:
        return "All policy checks passed."
    return "Needs attention: " + "; ".join(f"{f['rule']} {f['check']} (found {f['actual']})"
                                           for f in failed) + "."


def ask_ai(facts):
    from groq import Groq
    reply = Groq().chat.completions.create(
        model=os.getenv("GROQ_MODEL") or "openai/gpt-oss-20b",
        temperature=0,
        messages=[{"role": "user", "content":
                   "Write 2 or 3 plain-English sentences for a credit officer explaining this draft "
                   "loan decision. Use only the facts below. Do not add numbers, advice or "
                   "another decision.\n\n" + facts}],
    )
    return reply.choices[0].message.content.strip()


def is_safe(summary, facts, decision):
    """Reject empty text, new numbers or a different decision."""
    other = any(re.search(pattern, summary, re.I)
                for name, pattern in WORDS.items() if name != decision)
    return bool(summary) and numbers(summary) <= numbers(facts) and not other


def write_note(result):
    facts = facts_block(result)
    summary, written_by = template_summary(result), "template"
    try:
        answer = ask_ai(facts)
        if is_safe(answer, facts, result["decision"]):
            summary, written_by = answer, "AI"
    except Exception as error:
        print(f"AI note failed, using template: {error}")
    note = f"{facts}\n\nSummary: {summary}\n\nFinal decision rests with the credit officer."
    return {"note": note, "written_by": written_by}