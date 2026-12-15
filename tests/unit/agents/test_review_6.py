"""Review fixes on MartinYuNilsen/artemis#6: no screen text in findings, focus kept on indexed elements."""
import json

from artemis.agents import app_knowledge as k
from artemis.utils import visualization as v


def test_a_finding_stores_no_automatic_screen_text_or_focus(tmp_path, monkeypatch):
    monkeypatch.setenv("ARTEMIS_APP_INBOX_DIR", str(tmp_path))
    monkeypatch.setattr(k, "knowledge_platform", lambda ctx: "tvos")
    elements = [{"text": "Ola Nordmann (deg)", "focused": "true"}, {"text": "Familiemedlemmer"}]
    k.note_finding_text(object(), elements, "The family page lists every member with the active one marked.")
    record = json.loads((tmp_path / "tvos.jsonl").read_text(encoding="utf-8").strip())
    assert record["focus"] is None and record["screen_texts"] == []
    assert "Ola" not in json.dumps(record)


def test_indexed_elements_keep_the_native_focus_flag():
    nodes = [{"text": "Hjem", "bounds": "[0,0][100,50]", "class": "Button", "focused": "true", "clickable": "true"},
             {"text": "Sport", "bounds": "[100,0][200,50]", "class": "Button", "clickable": "true"}]
    _, elements, _ = v.format_minimal_list_with_elements(nodes, 1920, 1080)
    focused = [e for e in elements if e.get("focused") == "true"]
    assert [e["text"] for e in focused] == ["Hjem"]
