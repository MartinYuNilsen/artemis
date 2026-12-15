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
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""App knowledge that grows with every run: a navigation map and a findings inbox.

Next to the app guides (``app_guidance.py``) live two more folders of the same knowledge base::

    <knowledge>/guides/   hand-written and generated guides (read into every prompt)
    <knowledge>/maps/     <platform>.json: focus moves seen on real runs ("A --DPAD_RIGHT--> B")
    <knowledge>/inbox/    <platform>.jsonl: findings the agent noted, waiting to be checked

The map is built from traces outside ARTEMIS (play-apps-testing-artemis/knowledge/tools/build_map.py); here it is
only read, by the ``route`` tool. Findings are written by the ``note_finding`` tool and never go straight into a
guide: a separate process checks each one first.

Both tools are offered only when a knowledge base exists: ``maps/`` next to ``ARTEMIS_APP_GUIDES_DIR``, or the explicit
``ARTEMIS_APP_MAPS_DIR`` / ``ARTEMIS_APP_INBOX_DIR``. Other apps and setups see no change.
"""

from __future__ import annotations

import datetime as dt
import heapq
import json
import os
import re
from pathlib import Path
from typing import Any

from artemis.core.tool_declaration import ToolDeclaration
from artemis.core.trace_export import focused_label, screen_texts

MAPS_DIR_ENV = "ARTEMIS_APP_MAPS_DIR"
INBOX_DIR_ENV = "ARTEMIS_APP_INBOX_DIR"
GUIDES_DIR_ENV = "ARTEMIS_APP_GUIDES_DIR"
MAX_ROUTE_KEYS = 20
MAX_FINDING_CHARS = 1000

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
_CUSTOMER_NO = re.compile(r"(kunde(?:nummer|nr)\.?:?\s*)\d+", re.I)
_LONG_NUMBER = re.compile(r"\b\d{7,}\b")


def redact(text: str) -> str:
    """Personal data the app shows (the account's e-mail, customer number) never goes into the knowledge base."""
    return _LONG_NUMBER.sub("<number>", _CUSTOMER_NO.sub(r"\1<number>", _EMAIL.sub("<e-mail>", text)))


def _knowledge_dir(env: str, name: str) -> Path | None:
    """The folder from its own variable, or next to the guides when that knowledge base has a map (``maps/``,
    created by the map builder). A guides folder alone does not switch the tools on."""
    explicit = os.environ.get(env)
    if explicit:
        return Path(explicit)
    guides = os.environ.get(GUIDES_DIR_ENV)
    if not guides or not (Path(guides).parent / "maps").is_dir():
        return None
    return Path(guides).parent / name


def maps_dir() -> Path | None:
    return _knowledge_dir(MAPS_DIR_ENV, "maps")


def inbox_dir() -> Path | None:
    return _knowledge_dir(INBOX_DIR_ENV, "inbox")


def knowledge_tools_enabled() -> bool:
    return maps_dir() is not None or inbox_dir() is not None


def knowledge_platform(ctx: Any) -> str:
    """``android``, ``ios`` or ``tvos``: the platform the knowledge files are keyed by."""
    from artemis.agents.platform_guidance import _is_tvos_target

    platform = getattr(getattr(ctx, "device", None), "mobile_platform", None)
    platform = str(getattr(platform, "value", platform) or "")
    if platform == "ios" and _is_tvos_target(ctx):
        return "tvos"
    return platform or "android"


def load_map(platform: str) -> dict[str, Any] | None:
    folder = maps_dir()
    path = folder / f"{platform}.json" if folder else None
    if not path or not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _norm(label: str) -> str:
    return " ".join(label.replace(" ", " ").split()).casefold()


def find_route(graph: dict[str, Any], start: str, target: str) -> list[tuple[str, str]] | None:
    """Fewest key presses from ``start`` to ``target`` over moves seen on real runs.

    Only stable UI elements are used as stepping stones (catalog titles change), but the target itself may be any
    element the map knows. Among equally short routes the most travelled moves win. Returns [(key, label after)].
    """
    nodes = graph.get("nodes") or {}
    by_norm = {_norm(n): n for n in nodes}
    s, t = by_norm.get(_norm(start)), by_norm.get(_norm(target))
    if not s or not t:
        return None
    if s == t:
        return []
    out: dict[str, list[tuple[str, str, int]]] = {}
    for e in graph.get("edges") or []:
        out.setdefault(e["from"], []).append((e["key"], e["to"], int(e.get("count") or 1)))
    # Cost: presses first, then prefer well-travelled moves (1/count as a tie-breaker).
    queue: list[tuple[int, float, str, list[tuple[str, str]]]] = [(0, 0.0, s, [])]
    best: dict[str, tuple[int, float]] = {}
    while queue:
        presses, rarity, node, path = heapq.heappop(queue)
        if node == t:
            return path
        if best.get(node, (1 << 30, 0.0)) <= (presses, rarity) or presses >= MAX_ROUTE_KEYS:
            continue
        best[node] = (presses, rarity)
        for key, to, count in out.get(node, []):
            if to != t and not (nodes.get(to) or {}).get("stable"):
                continue
            heapq.heappush(queue, (presses + 1, rarity + 1.0 / count, to, path + [(key, to)]))
    return None


def route_text(ctx: Any, elements: list[dict[str, Any]] | None, target: str, start: str | None = None) -> str:
    platform = knowledge_platform(ctx)
    graph = load_map(platform)
    if not graph:
        return f"No map for {platform} yet. Navigate step by step and look at the screen after each key."
    here = start or focused_label(elements or [])
    if not here:
        return (
            "The element list reports no focused element right now, so no route can start from here. "
            "Press one key, look where focus went, then ask again (or pass start=<label>)."
        )
    path = find_route(graph, here, target)
    if path is None:
        return (
            f'No known route from "{here}" to "{target}" in the map. It may be on another screen or never '
            "visited; navigate step by step, and note_finding the way once you have found it."
        )
    if not path:
        return f'Focus is already on "{target}".'
    keys = ", ".join(k for k, _ in path)
    steps = " -> ".join([here] + [to for _, to in path])
    return (
        f"Route from \"{here}\" to \"{target}\" ({len(path)} keys, seen on earlier runs): {keys}. "
        f"Expected focus along the way: {steps}. Press them one at a time and check the focus after each; "
        "if it differs, stop and continue from where focus actually is."
    )


def note_finding_text(ctx: Any, elements: list[dict[str, Any]] | None, finding: str, kind: str = "fact") -> str:
    folder = inbox_dir()
    if not folder:
        return "Findings are not configured for this run; mention it in your final report instead."
    finding = " ".join((finding or "").split())
    if len(finding) < 10:
        return "A finding needs a sentence that says what you saw, where, and how to get there."
    platform = knowledge_platform(ctx)
    engine = getattr(ctx, "data_engine", None)
    record = {
        "at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "platform": platform,
        "session_id": str(getattr(engine, "current_session_id", "") or ""),
        "kind": kind if kind in {"fact", "trap", "route", "dialog", "bug"} else "fact",
        "finding": redact(finding)[:MAX_FINDING_CHARS],
        # No automatic screen text: on account and profile screens it holds account holders' names, which redact()
        # does not remove. Curation reads the screen from the trace instead (review on #6).
        "focus": None,
        "screen_texts": [],
        "status": "new",
    }
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / f"{platform}.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    return "Noted. It will be checked against this screen before it is added to the app guide."


ROUTE_TOOL = ToolDeclaration(
    name="route",
    description=(
        "[APP MAP] Returns the key presses that reach a known element from where focus is now, from moves seen on "
        "earlier runs of this app (TV apps: DPAD keys and ENTER). Use it before searching for a tab, button or "
        "setting by trial and error. The route is a strong hint, not a guarantee: press one key at a time and check "
        "the focus after each."
    ),
    parameters={
        "type": "object",
        "properties": {
            "target": {"type": "string", "description": 'The exact label of the element to reach, e.g. "Mine filmer".'},
            "start": {
                "type": "string",
                "description": "Optional: the label focus is on, when the element list reports none.",
            },
        },
        "required": ["target"],
    },
)

NOTE_FINDING_TOOL = ToolDeclaration(
    name="note_finding",
    description=(
        "[APP KNOWLEDGE] Writes down something about this app that the app guide and the map do not already say, so "
        "later runs know it: a screen or dialog and what is on it, the way to reach a place, where focus lands, a "
        "trap (something that looks like one thing but is another), or a bug. One finding per call, in one or two "
        "sentences with the exact on-screen labels. Call it while that screen is shown, before you move on, not "
        "at the end of the task. Do not note catalog content (titles, rows), things the guide already says, or "
        "personal data (e-mail addresses, customer numbers, account holders' names)."
    ),
    parameters={
        "type": "object",
        "properties": {
            "finding": {"type": "string", "description": "What you found, with exact on-screen labels."},
            "kind": {
                "type": "string",
                "enum": ["fact", "trap", "route", "dialog", "bug"],
                "description": "fact (default), trap, route, dialog, or bug.",
            },
        },
        "required": ["finding"],
    },
)

GUIDE_TOOL = ToolDeclaration(
    name="guide",
    description=(
        "[APP GUIDE] Returns the part of this app's guide about a topic (a screen, a type of detail page, the player, "
        "profiles, settings, test pages, the app's structure): verified facts and the way through. The prompt lists "
        "the topics. Read the topic before you explore that part of the app: it is faster than finding out by trying."
    ),
    parameters={
        "type": "object",
        "properties": {"topic": {"type": "string", "description": 'A topic from the list, or a few words, e.g. "player subtitles".'}},
        "required": ["topic"],
    },
)

KNOWLEDGE_TOOL_NAMES = frozenset({"route", "note_finding", "guide"})


def knowledge_tool_declarations() -> list[ToolDeclaration]:
    tools = []
    if maps_dir() is not None:
        tools.append(ROUTE_TOOL)
    if inbox_dir() is not None:
        tools.append(NOTE_FINDING_TOOL)
    from artemis.agents.app_guidance import guide_mode

    if guide_mode() == "ondemand":
        tools.append(GUIDE_TOOL)
    return tools
