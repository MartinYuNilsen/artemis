"""On-demand app guide: core files in the prompt, a table of contents for the rest, guide(topic) returns sections."""
from artemis.agents import app_guidance as g
from artemis.agents.app_knowledge import knowledge_tool_declarations

CORE = "<!-- platforms: tvos; load: always -->\n## Core\n- Never press Kjøp.\n"
MORE = "<!-- platforms: tvos -->\n## Details\n**Player**\n- DPAD_UP shows the controls.\n**Profiles**\n- Rediger edits a profile.\n"


def _guides(tmp_path, monkeypatch, mode):
    (tmp_path / "a-core.md").write_text(CORE, encoding="utf-8")
    (tmp_path / "b-more.md").write_text(MORE, encoding="utf-8")
    monkeypatch.setenv("ARTEMIS_APP_GUIDES_DIR", str(tmp_path))
    if mode:
        monkeypatch.setenv("ARTEMIS_GUIDE_MODE", mode)
    else:
        monkeypatch.delenv("ARTEMIS_GUIDE_MODE", raising=False)


def test_full_mode_puts_every_guide_in_the_prompt(tmp_path, monkeypatch):
    _guides(tmp_path, monkeypatch, None)
    text = g.app_guidance("tvos", lookup_tool=True)
    assert "Never press Kjøp" in text and "DPAD_UP shows the controls" in text
    assert "guide" not in [t.name for t in knowledge_tool_declarations()]


def test_ondemand_keeps_core_and_lists_the_rest(tmp_path, monkeypatch):
    _guides(tmp_path, monkeypatch, "ondemand")
    text = g.app_guidance("tvos", lookup_tool=True)
    assert "Never press Kjøp" in text                     # core (load: always) stays in full
    assert "DPAD_UP shows the controls" not in text       # the rest only as contents
    assert "- Details: Player" in text and "- Details: Profiles" in text
    assert "guide" in [t.name for t in knowledge_tool_declarations()]


def test_guide_text_returns_the_matching_section_only(tmp_path, monkeypatch):
    _guides(tmp_path, monkeypatch, "ondemand")
    out = g.guide_text("tvos", None, "player controls")
    assert "DPAD_UP shows the controls" in out and "Rediger" not in out
    assert "Topics:" in g.guide_text("tvos", None, "weather forecast")  # no match: the list of topics


PAGE_A = "<!-- platforms: tvos; kind: page -->\n## Player (films)\nKeywords: player subtitles undertekster\n- DPAD_UP shows the controls.\n"
PAGE_B = "<!-- platforms: tvos; kind: page -->\n## Settings\nKeywords: settings app version appversjon\n- Om appen shows Appversjon.\n"


def test_wiki_pages_return_the_one_best_page(tmp_path, monkeypatch):
    for n, t in (("w1.md", PAGE_A), ("w2.md", PAGE_B), ("a-core.md", CORE)):
        (tmp_path / n).write_text(t, encoding="utf-8")
    monkeypatch.setenv("ARTEMIS_APP_GUIDES_DIR", str(tmp_path))
    monkeypatch.setenv("ARTEMIS_GUIDE_MODE", "ondemand")
    out = g.guide_text("tvos", None, "how do I change the subtitles")
    assert out.startswith("## Player") and "Appversjon" not in out
    assert g.guide_text("tvos", None, "app version").startswith("## Settings")
    assert g.guide_text("tvos", None, "download offline").startswith("No page matches")


def _wiki(tmp_path, monkeypatch):
    for n, t in (("w1.md", PAGE_A), ("w2.md", PAGE_B), ("a-core.md", CORE)):
        (tmp_path / n).write_text(t, encoding="utf-8")
    monkeypatch.setenv("ARTEMIS_APP_GUIDES_DIR", str(tmp_path))
    monkeypatch.setenv("ARTEMIS_GUIDE_MODE", "ondemand")
    monkeypatch.delenv("ARTEMIS_GUIDE_TASK_TEXT", raising=False)
    monkeypatch.delenv("ARTEMIS_GUIDE_PRELOAD", raising=False)


def test_the_task_preloads_its_page_and_drops_it_from_the_contents(tmp_path, monkeypatch):
    _wiki(tmp_path, monkeypatch)
    text = g.app_guidance("tvos", None, "Turn the subtitles on in the player, then off again.", lookup_tool=True)
    assert "Guide pages for this task" in text and "DPAD_UP shows the controls" in text
    assert "Om appen" not in text                       # the other page stays behind guide(topic)
    assert "- Settings" in text and "- Player (films)" not in text
    assert "Never press Kjøp" in text                   # core still in full


def test_no_preload_without_a_good_match_or_when_switched_off(tmp_path, monkeypatch):
    _wiki(tmp_path, monkeypatch)
    assert "Guide pages for this task" not in g.app_guidance("tvos", None, "Check the weather forecast.", lookup_tool=True)
    assert "Guide pages for this task" not in g.app_guidance("tvos", lookup_tool=True)   # no task given: as before
    monkeypatch.setenv("ARTEMIS_GUIDE_PRELOAD", "0")
    assert "Guide pages for this task" not in g.app_guidance("tvos", None, "subtitles in the player", lookup_tool=True)


def test_task_text_env_overrides_the_goal(tmp_path, monkeypatch):
    _wiki(tmp_path, monkeypatch)
    monkeypatch.setenv("ARTEMIS_GUIDE_TASK_TEXT", "What app version is installed? Check Om appen in settings.")
    text = g.app_guidance("tvos", None, "a long shared context about the player and subtitles ... then the task", lookup_tool=True)
    assert "Om appen shows Appversjon" in text and "DPAD_UP shows the controls" not in text


def test_without_the_lookup_tool_ondemand_falls_back_to_the_full_guide(tmp_path, monkeypatch):
    # Pro's Operator binds no guide() tool: a table of contents alone would hide the guide (review on #6).
    _guides(tmp_path, monkeypatch, "ondemand")
    text = g.app_guidance("tvos")
    assert "DPAD_UP shows the controls" in text and "guide(topic)" not in text


def test_sections_of_ordinary_guides_stay_reachable_next_to_wiki_pages(tmp_path, monkeypatch):
    # One wiki page next to an ordinary guide: the guide's own sections must still be found by guide(topic).
    for n, t in (("w1.md", PAGE_B), ("b-more.md", MORE), ("a-core.md", CORE)):
        (tmp_path / n).write_text(t, encoding="utf-8")
    monkeypatch.setenv("ARTEMIS_APP_GUIDES_DIR", str(tmp_path))
    monkeypatch.setenv("ARTEMIS_GUIDE_MODE", "ondemand")
    assert "Rediger edits a profile" in g.guide_text("tvos", None, "profiles rediger")
    assert g.guide_text("tvos", None, "app version").startswith("## Settings")
