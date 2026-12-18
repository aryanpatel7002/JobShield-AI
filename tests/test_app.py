from streamlit.testing.v1 import AppTest

from src.config import ROOT
from src import database, ui


def test_app(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB", tmp_path / "test.db")
    monkeypatch.setattr(ui, "LOCAL", True)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    assert not app.exception
    app.switch_page("pages/1_Scan_Job.py").run()
    app.selectbox[0].select("Suspicious").run()
    app.button[0].click().run()
    app.button[2].click().run()
    assert not app.exception and app.session_state["result"][1]["level"] == "High"
    assert database.history().empty
    app.checkbox[0].check().run()
    app.button[2].click().run()
    app.run()
    assert len(database.history()) == 1
    app.button[1].click().run()
    assert not app.text_area[0].value
    for page in sorted((ROOT / "pages").glob("[2-7]*.py")):
        app.switch_page("pages/" + page.name).run()
        assert not app.exception



def test_unscored_workflow(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB", tmp_path / "isolated.db")
    monkeypatch.setattr(ui, "LOCAL", True)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    app.switch_page("pages/1_Scan_Job.py").run()
    app.text_area[0].set_value("Interested in a part time role?").run()
    app.checkbox[0].check().run()
    app.button[2].click().run()
    assert not app.exception
    assert database.history(level="Insufficient information").score.isna().all()
    assert len(database.history()) == 1
    app.switch_page("pages/3_Analytics.py").run()
    assert not app.exception and app.metric[-1].value == "—"
    app.switch_page("pages/4_History.py").run()
    app.selectbox[0].select("Insufficient information").run()
    assert not app.exception and len(app.dataframe[0].value) == 1


def test_disclaimer_and_payment_in_ui(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB", tmp_path / "examples.db")
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    app.switch_page("pages/1_Scan_Job.py").run()
    for sample, outcome in [("Refundable verification", "High"), ("Fraud disclaimer", "Low"),
                            ("Vague message", "Insufficient information")]:
        app.selectbox[0].select(sample).run()
        app.button[0].click().run()
        app.button[2].click().run()
        assert not app.exception
        result = app.session_state["result"][1]
        assert result["level"] == outcome
        assert app.header[0].value == result["headline"]
        assert any(item.value == "What should I do now?" for item in app.subheader)


def test_appearance_across_pages():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    assert not app.toggle[0].value
    app.toggle[0].set_value(True).run()
    for page in sorted((ROOT / "pages").glob("*.py")):
        app.switch_page("pages/" + page.name).run()
        assert not app.exception and app.toggle[0].value
    app.toggle[0].set_value(False).run()
    assert not app.exception and not app.session_state["light_mode"]
