"""App knowledge: the route tool over the trace-built map, and the findings inbox."""

import json
from types import SimpleNamespace

import pytest

from artemis.agents import app_knowledge as ak

GRAPH = {
    "nodes": {
        "Hjem": {"stable": True},
        "Søk": {"stable": True},
        "Test": {"stable": True},
        "Bytt bruker": {"stable": True},
        "Innstillinger": {"stable": True},
        "Konto": {"stable": True},
        "Interstellar": {"stable": False, "kind": "(feed)"},
        "Film": {"stable": True},
    },
    "edges": [
        {"from": "Hjem", "key": "DPAD_LEFT", "to": "Søk", "count": 20},
        {"from": "Søk", "key": "DPAD_LEFT", "to": "Test", "count": 9},
        {"from": "Test", "key": "DPAD_DOWN", "to": "Bytt bruker", "count": 5},
        {"from": "Bytt bruker", "key": "DPAD_RIGHT", "to": "Innstillinger", "count": 3},
        {"from": "Innstillinger", "key": "ENTER", "to": "Konto", "count": 3},
        # A shortcut through feed content must never be used as a stepping stone.
        {"from": "Hjem", "key": "DPAD_DOWN", "to": "Interstellar", "count": 50},
        {"from": "Interstellar", "key": "ENTER", "to": "Konto", "count": 1},
        {"from": "Hjem", "key": "DPAD_RIGHT", "to": "Film", "count": 4},
    ],
}


def test_route_takes_the_fewest_presses_through_stable_ui_only():
    path = ak.find_route(GRAPH, "hjem", "Konto")
    assert path == [
        ("DPAD_LEFT", "Søk"),
        ("DPAD_LEFT", "Test"),
        ("DPAD_DOWN", "Bytt bruker"),
        ("DPAD_RIGHT", "Innstillinger"),
        ("ENTER", "Konto"),
    ]


def test_route_unknown_and_same_place():
    assert ak.find_route(GRAPH, "Hjem", "Nowhere") is None
    assert ak.find_route(GRAPH, "Film", "Hjem") is None  # no move back was ever seen
    assert ak.find_route(GRAPH, "Hjem", "Hjem") == []


@pytest.fixture
def knowledge(tmp_path, monkeypatch):
    (tmp_path / "guides").mkdir()
    (tmp_path / "maps").mkdir()
    (tmp_path / "maps" / "tvos.json").write_text(json.dumps(GRAPH))
    monkeypatch.setenv(ak.GUIDES_DIR_ENV, str(tmp_path / "guides"))
    monkeypatch.delenv(ak.MAPS_DIR_ENV, raising=False)
    monkeypatch.delenv(ak.INBOX_DIR_ENV, raising=False)
    monkeypatch.setattr(ak, "knowledge_platform", lambda ctx: "tvos")
    return tmp_path


def _ctx():
    return SimpleNamespace(data_engine=SimpleNamespace(current_session_id="sess-1"))


ELEMENTS = [{"text": "Hjem", "focused": "true"}, {"text": "Sport"}, {"text": "Hjem"}]


def test_route_text_starts_from_the_focused_element(knowledge):
    text = ak.route_text(_ctx(), ELEMENTS, "Konto")
    assert "5 keys" in text and "DPAD_LEFT, DPAD_LEFT, DPAD_DOWN, DPAD_RIGHT, ENTER" in text
    assert "no focused element" in ak.route_text(_ctx(), [{"text": "Hjem"}], "Konto")
    assert "already on" in ak.route_text(_ctx(), ELEMENTS, "Hjem")


def test_note_finding_appends_to_the_inbox_without_screen_text(knowledge):
    reply = ak.note_finding_text(_ctx(), ELEMENTS, "In Konto, Foreldrekontroll asks for a four digit PIN.", "dialog")
    assert reply.startswith("Noted")
    record = json.loads((knowledge / "inbox" / "tvos.jsonl").read_text().splitlines()[0])
    assert record["session_id"] == "sess-1"
    assert record["kind"] == "dialog"
    # No automatic screen text or focus: on account screens it can hold account holders' names (review on #6).
    assert record["focus"] is None
    assert record["screen_texts"] == []
    assert record["status"] == "new"
    assert "needs a sentence" in ak.note_finding_text(_ctx(), ELEMENTS, "PIN")


def test_tools_only_when_configured(monkeypatch):
    for env in (ak.GUIDES_DIR_ENV, ak.MAPS_DIR_ENV, ak.INBOX_DIR_ENV):
        monkeypatch.delenv(env, raising=False)
    assert ak.knowledge_tool_declarations() == []
    monkeypatch.setenv(ak.MAPS_DIR_ENV, "/tmp/maps")
    assert [t.name for t in ak.knowledge_tool_declarations()] == ["route"]


def test_a_guides_folder_alone_does_not_switch_the_tools_on(tmp_path, monkeypatch):
    for env in (ak.MAPS_DIR_ENV, ak.INBOX_DIR_ENV):
        monkeypatch.delenv(env, raising=False)
    (tmp_path / "guides").mkdir()
    monkeypatch.setenv(ak.GUIDES_DIR_ENV, str(tmp_path / "guides"))
    assert ak.knowledge_tool_declarations() == []
    (tmp_path / "maps").mkdir()
    assert [t.name for t in ak.knowledge_tool_declarations()] == ["route", "note_finding"]
