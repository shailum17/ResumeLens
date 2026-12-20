from pathlib import Path

from streamlit.testing.v1 import AppTest


def start():
    app = AppTest.from_file(str(Path(__file__).parents[1] / "app.py"), default_timeout=60).run()
    assert not app.exception
    return app


def test_sample_edit_reanalyze_clear():
    app = start()
    app.button(key="sample").click().run()
    original = app.text_area(key="preview").value
    assert "FastAPI" in original
    assert len(app.multiselect(key="required").value) == 7
    app.button(key="analyze").click().run()
    assert not app.exception
    first = app.session_state["result"]
    assert first.health["words"] == app.session_state["word_count"]
    assert first.required["missing"] == ["AWS", "Docker"]
    assert len(app.tabs) == 6 and len(app.get("download_button")) == 1
    # Editing should restore the count even after a live reload of the UI.
    del app.session_state["word_count"]
    app.button(key="edit").click().run()
    assert app.session_state["word_count"] == first.health["words"]
    assert app.text_area(key="preview").value == original
    app.text_area(key="preview").set_value(original + "\nDeployed on AWS with Docker.").run()
    app.button(key="analyze").click().run()
    assert app.session_state["result"].score > first.score
    app.button(key="clear").click().run()
    assert app.text_area(key="posting").value == ""
    assert all(key not in app.session_state for key in ("document", "draft", "result", "preview", "filename"))
    assert not app.exception


def test_input_errors_and_custom_job():
    app = start()
    app.button(key="analyze").click().run()
    assert app.error
    app.text_area(key="posting").set_value("Required: Python\nPreferred: AWS").run()
    app.button(key="sample").click().run()
    assert app.multiselect(key="required").value == ["Python"]
    assert app.multiselect(key="preferred").value == ["AWS"]
    app.button(key="clear_job").click().run()
    app.button(key="analyze").click().run()
    assert app.error and not app.exception


def test_upload_replace_and_clear():
    app = start()
    app.file_uploader[0].set_value(("wrong.pdf", b"bad", "application/pdf")).run()
    assert app.error and "document" not in app.session_state
    app.file_uploader[0].set_value(("developer.txt", b"Skills: Python, React", "text/plain")).run()
    assert not app.error and app.text_area(key="preview").value == "Skills: Python, React"
    app.text_area(key="posting").set_value("Python and SQL").run()
    app.multiselect(key="required").set_value(["Python", "SQL"]).run()
    app.button(key="analyze").click().run()
    assert app.session_state["result"].required["score"] == 50
    app.button(key="clear").click().run()
    assert not app.file_uploader[0].value and "word_count" not in app.session_state
    assert not app.exception
