import pytest
from streamlit.testing.v1 import AppTest

from src.assistant import answer, language, REASONS
from src.config import ROOT, WEIGHTS
from src.ui import SAMPLES
from src.predict import predict


@pytest.mark.parametrize("question,hi", [
    ("Kya ye job safe hai?", True), ("Why is this risky?", False),
    ("Ye fake hai ya nahi?", True), ("Ab kya karun?", True),
    ("Is this job safe?", False), ("Fees du?", True),
])
def test_language(question, hi):
    assert language(question) == hi
    assert language(question, "English") is False
    assert language(question, "Hinglish") is True


def test_grounded_chat():
    assert set(REASONS) == set(WEIGHTS)
    assert "Analyze Job" in answer("Is this real?")
    high = predict(**SAMPLES["Suspicious"])
    low = predict(**SAMPLES["Fraud disclaimer"])
    vague = predict(**SAMPLES["Vague message"])
    assert high["score"] == 100 and "Critical risk" in answer("Why?", high)
    assert "OTP" in answer("safe hai?", high, True)
    assert "Safety ki guarantee nahi" in answer("safe hai?", low, True)
    assert "Payment request" not in answer("Why?", low)
    assert "specific responsibilities" in answer("Why?", vague)
    assert "/100" not in answer("Why?", vague)
    assert "OTP" in answer("should I pay?")
    assert "Don’t pay" in answer("Is it safe to pay a fee?", low)
    assert "paise mat do" in answer("Fees du?", hi=True)


def test_open_chat():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    app.button(key="ask_home").click().run()
    assert not app.exception
    assert app.chat_input


def test_reset_on_edit():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    app.switch_page("pages/1_Scan_Job.py").run()
    app.button[0].click().run()
    app.button[2].click().run()
    app.session_state["shield_messages"] = [("Why?", "Previous explanation", False)]
    app.text_area[0].set_value("A different offer").run()
    assert not app.exception and "result" not in app.session_state
    assert "shield_messages" not in app.session_state
