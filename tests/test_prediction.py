import pytest

from src import predict as engine
from src.config import MODEL


def test_invalid():
    with pytest.raises(ValueError):
        engine.predict(" ")


def test_demo(tmp_path, monkeypatch):
    monkeypatch.setattr(engine, "MODEL", tmp_path / "absent")
    engine.load_model.cache_clear()
    try:
        result = engine.predict("Review quarterly reports and prepare dashboards for the finance team.", company="Example Labs")
        assert result["ml"] == "Rules only" and result["level"] == "Low"
    finally:
        engine.load_model.cache_clear()


@pytest.mark.skipif(not MODEL.exists(), reason="Requires trained artifacts")
def test_model():
    assert engine.load_model()
    result = engine.predict("Pay a registration fee for this job opportunity.")
    assert result["terms"] and result["level"] == "High"
    assert result["ml"] != "Rules only"

