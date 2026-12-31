from note import is_safe

FACTS = "Draft decision: REFER\n- R4 (No bounced payments): 1 -> Refer"


def test_accepts_faithful_summary():
    assert is_safe("Refer this file because of 1 bounced payment.", FACTS, "Refer")


def test_blocks_new_number():
    assert not is_safe("There were 7 bounced payments.", FACTS, "Refer")


def test_blocks_other_decision():
    assert not is_safe("This loan can be approved.", FACTS, "Refer")