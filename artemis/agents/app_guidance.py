# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,

"""App-specific knowledge for the Flash and Pro prompts.

A general agent re-discovers the same facts about an app on every run: which tab does what, where
focus lands, which dialogs appear, which buttons must never be pressed. Runs that discover them
differently behave differently. An *app guide* writes those facts down once.

Guides are markdown files in ``config/app_guides/`` (override the folder with
``ARTEMIS_APP_GUIDES_DIR``). An optional first line selects where a guide applies::

    <!-- platforms: tvos; apps: com.example.app, com.example.app.dev -->

``platforms`` is any of ``android``, ``ios``, ``tvos``; ``apps`` (optional) restricts the guide to
those package or bundle ids when the run is locked to an app. Without a header a guide applies
everywhere. Matching guides are appended to the platform guidance, in file-name order.
"""

from __future__ import annotations

import math
import os
import re
from pathlib import Path

from artemis.config.paths import CONFIG_DIR

GUIDES_DIR_ENV = "ARTEMIS_APP_GUIDES_DIR"
MAX_GUIDE_CHARS = 8000
_HEADER = re.compile(r"^\s*<!--(?P<body>.*?)-->\s*", re.DOTALL)


def guides_dir() -> Path:
    override = os.environ.get(GUIDES_DIR_ENV)
    return Path(override) if override else CONFIG_DIR / "app_guides"


def _split_list(value: str) -> set[str]:
    return {item.strip().casefold() for item in value.split(",") if item.strip()}


def parse_guide(text: str) -> tuple[set[str], set[str], str]:
    """``(platforms, apps, body)``; empty sets mean "no restriction"."""
    platforms: set[str] = set()
    apps: set[str] = set()
    match = _HEADER.match(text)
    if match:
        for part in match.group("body").split(";"):
            key, _, value = part.partition(":")
            if key.strip().casefold() == "platforms":
                platforms = _split_list(value)
            elif key.strip().casefold() == "apps":
                apps = _split_list(value)
        text = text[match.end() :]
    return platforms, apps, text.strip()


GUIDE_MODE_ENV = "ARTEMIS_GUIDE_MODE"  # "full" (default): every applicable guide in the prompt; "ondemand": see below
MAX_LOOKUP_CHARS = 4000
_BOLD_HEADING = re.compile(r"^\*\*(?P<title>[^*]+)\*\*\s*$")
_WORD = re.compile(r"[\wæøåÆØÅ]+", re.UNICODE)


def guide_mode() -> str:
    return "ondemand" if os.environ.get(GUIDE_MODE_ENV, "").strip().casefold() == "ondemand" else "full"


def _header_value(text: str, wanted: str) -> str:
    match = _HEADER.match(text)
    for part in (match.group("body").split(";") if match else []):
        key, _, value = part.partition(":")
        if key.strip().casefold() == wanted:
            return value.strip().casefold()
    return ""


_STOP = set("how do does i the a an to can what where which is are of on in for and or my me this that it with from "
            "change find show get see open go want need there any hvordan hva hvor er en et og på i til av med".split())


def _terms(text: str) -> set[str]:
    """Words for page lookup: lower case, no filler words, a plural "s" dropped (subtitles = subtitle)."""
    out = set()
    for w in _WORD.findall(text.casefold()):
        if len(w) < 2 or w in _STOP:
            continue
        out.add(w[:-1] if len(w) > 4 and w.endswith("s") else w)
    return out


def guide_pages(platform: str, locked_app: str | None = None) -> list[tuple[str, str, str]]:
    """``(title, keywords, body)`` of the on-demand guides marked ``kind: page`` (a small wiki: one place per page)."""
    out = []
    for path, always, body in applicable_guides(platform, locked_app):
        if always:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except OSError:
            continue
        if _header_value(text, "kind") != "page":
            continue
        title = next((l[3:].strip() for l in body.splitlines() if l.startswith("## ")), path.stem)
        keywords = next((l.split(":", 1)[1] for l in body.splitlines() if l.startswith("Keywords:")), "")
        out.append((title, keywords, body))
    return out


def _loads_always(text: str) -> bool:
    """A guide whose header says ``load: always`` is always in the prompt, also in on-demand mode (rules, safety)."""
    match = _HEADER.match(text)
    if not match:
        return False
    for part in match.group("body").split(";"):
        key, _, value = part.partition(":")
        if key.strip().casefold() == "load" and value.strip().casefold() == "always":
            return True
    return False


def applicable_guides(platform: str, locked_app: str | None = None) -> list[tuple[Path, bool, str]]:
    """``(path, loads_always, body)`` of every guide that applies to this platform (and locked app), in name order."""
    folder = guides_dir()
    if not folder.is_dir():
        return []
    out = []
    for path in sorted(folder.glob("*.md")):
        try:
            text = path.read_text(encoding="utf-8")
        except OSError:
            continue
        platforms, apps, body = parse_guide(text)
        if not body:
            continue
        if platforms and platform.casefold() not in platforms:
            continue
        if apps and locked_app and locked_app.casefold() not in apps:
            continue
        out.append((path, _loads_always(text), body[:MAX_GUIDE_CHARS]))
    return out


def guide_sections(body: str) -> list[tuple[str, str]]:
    """``(heading, text)`` per section of a guide: its ``## `` title, then each ``**Bold**`` heading starts a section."""
    title, heading, lines, out = "", "", [], []
    for line in body.splitlines():
        if line.startswith("## "):
            title = line[3:].strip()
            continue
        bold = _BOLD_HEADING.match(line.strip())
        if bold:
            if any(l.strip() for l in lines):
                out.append((f"{title}: {heading}" if heading else title, "\n".join(lines).strip()))
            heading, lines = bold.group("title").strip(), []
            continue
        lines.append(line)
    if any(l.strip() for l in lines):
        out.append((f"{title}: {heading}" if heading else title, "\n".join(lines).strip()))
    return out


PRELOAD_ENV = "ARTEMIS_GUIDE_PRELOAD"            # on-demand mode: how many wiki pages to load up front for the task (0 = off)
TASK_TEXT_ENV = "ARTEMIS_GUIDE_TASK_TEXT"       # the task alone, when the goal also carries a long shared test context
MIN_PRELOAD_SCORE = 6                           # at least two title/keyword words in common (3 each)


def _page_score(want: set[str], page: tuple[str, str, str]) -> float:
    """Title and keyword words count 3 each; body words count less on long pages (normalised to a 100-word page), so
    a long page does not win on incidental overlap."""
    title, keywords, body = page
    words = _terms(body)
    norm = math.sqrt(max(len(words), 1) / 100)
    return 3 * len(want & _terms(title)) + 3 * len(want & _terms(keywords)) + len(want & words) / norm


def preload_pages(platform: str, locked_app: str | None, task: str) -> list[tuple[str, str, str]]:
    """The wiki pages (``kind: page``) that best match the task, loaded up front so the agent does not spend turns
    looking them up: at most ARTEMIS_GUIDE_PRELOAD pages (default 2), each scoring at least MIN_PRELOAD_SCORE, and a
    second page only when it scores at least 70% of the best."""
    try:
        limit = int(os.environ.get(PRELOAD_ENV, "2"))
    except ValueError:
        limit = 2
    want = _terms(os.environ.get(TASK_TEXT_ENV) or task or "")
    if limit <= 0 or not want:
        return []
    ranked = sorted(((p, _page_score(want, p)) for p in guide_pages(platform, locked_app)), key=lambda x: -x[1])
    out = []
    for page, score in ranked[:limit]:
        if score < MIN_PRELOAD_SCORE or (out and score < 0.7 * ranked[0][1]):
            break
        out.append(page)
    return out


def app_guidance(platform: str, locked_app: str | None = None, task: str | None = None, lookup_tool: bool = False) -> str:
    """The guides that apply to this platform (and locked app, when there is one).

    On-demand mode (``ARTEMIS_GUIDE_MODE=ondemand``): only guides with ``load: always`` in their header go into the
    prompt in full; of the others the prompt gets a table of contents, and the ``guide(topic)`` tool returns the
    matching sections when the agent needs them. Keeps the prompt short without taking the knowledge away.
    """
    guides = applicable_guides(platform, locked_app)
    if not guides:
        return ""
    # On demand only where the agent can call guide(): Flash binds it, Pro's Operator does not (review on #6), and a
    # table of contents without the tool would hide the guide.
    if guide_mode() != "ondemand" or not lookup_tool:
        return ("App guide (facts about this app, verified on real runs; trust them over guessing):\n"
                + "\n\n".join(body for _, _, body in guides) + "\n\n")
    core = [body for _, always, body in guides if always]
    loaded = preload_pages(platform, locked_app, task) if task is not None else []
    loaded_titles = {t for t, _, _ in loaded}
    contents = [heading for _, always, body in guides if not always for heading, _ in guide_sections(body)
                if heading not in loaded_titles]
    text = ""
    if core:
        text += "App guide (facts about this app, verified on real runs; trust them over guessing):\n" + "\n\n".join(core) + "\n\n"
    if loaded:
        text += ("Guide pages for this task (already loaded: no need to look them up):\n"
                 + "\n\n".join(body for _, _, body in loaded) + "\n\n")
    if contents:
        text += ("More of the app guide, read with guide(topic) before you explore one of these parts of the app "
                 "(it is faster than finding out by trying):\n" + "\n".join(f"- {c}" for c in contents) + "\n\n")
    return text


def guide_text(platform: str, locked_app: str | None, topic: str) -> str:
    """The guide content that best matches ``topic`` (by shared words), up to MAX_LOOKUP_CHARS. Wiki pages
    (``kind: page``) and the sections of ordinary on-demand guides are both candidates, so every topic the prompt's
    contents advertises can be looked up: the best page comes whole (a second one only if nearly as good), sections
    come in order of their score."""
    want = _terms(topic)
    pages = guide_pages(platform, locked_app)
    page_titles = {t for t, _, _ in pages}
    sections = [s for path, always, body in applicable_guides(platform, locked_app) if not always
                for s in guide_sections(body) if s[0] not in page_titles and _header_value(path.read_text(encoding="utf-8"), "kind") != "page"]

    def section_score(section: tuple[str, str]) -> float:
        heading, body = section
        return 3 * len(want & _terms(heading)) + len(want & _terms(body))

    ranked_pages = sorted(pages, key=lambda p: _page_score(want, p), reverse=True)
    best_page = _page_score(want, ranked_pages[0]) if ranked_pages and want else 0
    ranked_sections = sorted(sections, key=section_score, reverse=True)
    best_section = section_score(ranked_sections[0]) if ranked_sections and want else 0
    if best_page == 0 and best_section == 0:
        topics = [t for t, _, _ in pages] + [h for h, _ in sections]
        return ("No page matches. Pages: " if pages else "No section matches. Topics: ") + "; ".join(topics)
    if best_page >= best_section:
        out = [ranked_pages[0][2]]
        if len(ranked_pages) > 1 and _page_score(want, ranked_pages[1]) >= 0.8 * best_page:
            out.append(ranked_pages[1][2])
        return "\n\n".join(out)[:MAX_LOOKUP_CHARS]
    out, used = [], 0
    for heading, body in ranked_sections:
        if section_score((heading, body)) == 0 or used >= MAX_LOOKUP_CHARS:
            break
        chunk = f"## {heading}\n{body}"
        out.append(chunk[: MAX_LOOKUP_CHARS - used])
        used += len(out[-1])
    return "\n\n".join(out)