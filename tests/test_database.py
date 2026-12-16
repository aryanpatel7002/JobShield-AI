from src import database as db
from src.risk_engine import assess, indicators


def test_storage(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB", tmp_path / "test.db")
    result = dict(assess(indicators("send your otp to abc@gmail.com"), False),
                  ml="Rules only", version="test")
    db.save("PDF", result)
    df = db.history(level="High")
    assert len(df) == 1 and "abc@gmail.com" not in df.to_csv()
    assert db.history(end="2000-01-01").empty
    db.delete(int(df.id.iloc[0]))
    assert db.history().empty
    db.save("Text", result)
    db.clear()
    assert db.history().empty
