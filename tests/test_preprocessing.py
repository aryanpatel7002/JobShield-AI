import pytest

from src.preprocessing import clean, combine, model_text
from src.prepare_data import groups, validate, read_data
from src.config import CSV


def test_normalization():
    assert clean(" <b>ＦＥＥ</b>\n  ₹50 &amp; No interview ") == "fee ₹50 & no interview"
    assert clean(None) == ""
    assert "emailaddress" in model_text("Email user@a.com")
    assert combine({"job_id": 17, "fraudulent": 1, "title": "Dev"}) == "dev"


def test_grouping():
    ids = groups(["one two three four five", "five four three two one six", "other"])
    assert ids[0] == ids[1] != ids[2]


@pytest.mark.skipif(not CSV.exists(), reason="Optional Kaggle dataset")
def test_schema():
    frame = read_data()
    with pytest.raises(ValueError):
        validate(frame.drop(columns="title"))
    with pytest.raises(ValueError):
        validate(frame.assign(fraudulent=2))
