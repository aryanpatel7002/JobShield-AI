import csv
import pytest

from src.config import ROOT
from src.risk_engine import assess, indicators, category

with (ROOT/"data/samples/india_synthetic.csv").open(encoding="utf-8-sig") as file:
    cases = list(csv.DictReader(file))


@pytest.mark.parametrize("row", cases)
def test_india(row):
    assert assess(indicators(row["description"]), False)["level"] == row["expected"]


@pytest.mark.parametrize("message", ["pay upfront", "security deposit", "registration fee",
                                     "payment required", "pay a training fee before joining"])
def test_payment(message):
    assert assess(indicators(message), False)["level"] == "High"


def test_email_and_repeat():
    assert assess(indicators("hr@gmail.com"), False)["level"] == "Low"
    flags = indicators("Pay upfront. Pay upfront. Registration fee.", "Company")
    assert len(flags) == 1
    assert assess(indicators("pay upfront and send your password"), True)["score"] == 100


@pytest.mark.parametrize("points,level", [(0,"Low"), (29,"Low"), (30,"Medium"),
                                         (59,"Medium"), (60,"High"), (100,"High")])
def test_boundary(points, level):
    assert category(points) == level


def test_negations_and_missing_employer():
    assert not indicators("Do not pay a registration fee. We never ask for a security deposit.", "Campus Ltd")
    assert "Employer unclear" in [f["name"] for f in indicators("Limited slots available")]
    assert assess(indicators("No registration fee, but pay a security deposit."), False)["level"] == "High"


@pytest.mark.parametrize("text", [
    "Do not share your OTP or pay a registration fee.",
    "Our team never asks you to pay a registration fee or share your OTP.",
    "We will cover all laptop delivery charges.",
    "We do not ask for payment, registration fee or OTP.",
])
def test_scoped_disclaimers(text):
    assert not indicators(text, "Example")


@pytest.mark.parametrize("text", [
    "No application fee, send Rs. 400 for equipment.",
    "No interview and pay Rs 500 to join.",
    "We do not ask for any payment. However, share your OTP for verification.",
    "No application fee but add INR 499 to your wallet.",
])
def test_warning_after_waiver(text):
    assert any(flag["severity"] == "High" for flag in indicators(text))
