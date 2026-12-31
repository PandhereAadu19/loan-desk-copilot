"""Exact maths, done in code and never by the AI."""

ANNUAL_RATE = 0.14


def emi(principal, months, annual_rate=ANNUAL_RATE):
    r = annual_rate / 12
    growth = (1 + r) ** months
    return principal * r * growth / (growth - 1)


def foir(existing_emi, new_emi, income):
    """Fixed obligations as a percentage of monthly income."""
    return (existing_emi + new_emi) / income * 100