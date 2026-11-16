# Copyright 2026 Google LLC
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#     http://www.apache.org/licenses/LICENSE-2.0
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Model-free Siri Remote driver for tvOS simulator tests.

Authored from an Artemis exploration: the agent found the path once, this
replays it deterministically with no LLM. tvOS has no touch or coordinates, so
the locating strategy is *focus-based*: read the focused element, compare its
position with the target's label, press the matching D-pad direction, and
verify that focus really moved. Waits are explicit polls on screen content.
"""

from __future__ import annotations

import asyncio
import time
from typing import Any, Callable

from artemis.drivers.base import ScreenData
from artemis.drivers.ios.xcode_driver import XcodeSimulatorDriver

Element = dict[str, Any]
_OPPOSITE = {"left": "right", "right": "left", "up": "down", "down": "up"}


def _center(element: Element) -> tuple[float, float]:
    b = element["parsed_bounds"]
    return (b["left"] + b["right"]) / 2, (b["top"] + b["bottom"]) / 2


def _contains(outer: Element, inner: Element) -> bool:
    x, y = _center(inner)
    b = outer["parsed_bounds"]
    return b["left"] <= x <= b["right"] and b["top"] <= y <= b["bottom"]


class TvosRemote:
    """Deterministic remote-control helper over an already-connected driver."""

    def __init__(self, driver: XcodeSimulatorDriver):
        self.driver = driver

    # --- observation -----------------------------------------------------------------

    async def screen(self) -> ScreenData:
        return await self.driver.get_screen_data()

    @staticmethod
    def texts(data: ScreenData) -> list[str]:
        return [e["text"] for e in data.ui_elements if e.get("text")]

    @staticmethod
    def focused(data: ScreenData) -> Element | None:
        return next((e for e in data.ui_elements if e.get("focused") == "true"), None)

    @staticmethod
    def find(data: ScreenData, text: str) -> Element | None:
        """Exact (case-insensitive) label match, else the first substring match."""
        wanted = text.casefold()
        exact = [e for e in data.ui_elements if e.get("text", "").casefold() == wanted]
        loose = [e for e in data.ui_elements if wanted in e.get("text", "").casefold()]
        return (exact or loose or [None])[0]

    # --- explicit waits ----------------------------------------------------------------

    async def wait_until(
        self,
        predicate: Callable[[ScreenData], bool],
        description: str,
        *,
        timeout: float = 20.0,
        poll: float = 0.5,
    ) -> ScreenData:
        deadline = time.monotonic() + timeout
        data = await self.screen()
        while not predicate(data):
            if time.monotonic() >= deadline:
                raise AssertionError(
                    f"Timed out after {timeout:.0f}s waiting for {description}. "
                    f"Screen shows: {self.texts(data)[:25]}"
                )
            await asyncio.sleep(poll)
            data = await self.screen()
        return data

    async def wait_for_text(self, text: str, **kwargs: Any) -> ScreenData:
        return await self.wait_until(
            lambda d: self.find(d, text) is not None, f"text {text!r}", **kwargs
        )

    # --- input ---------------------------------------------------------------------------

    async def press(self, key: str, times: int = 1) -> None:
        for _ in range(times):
            await self.driver.press_key(key)

    async def focus(self, text: str, *, scan: str = "right", max_steps: int = 30) -> ScreenData:
        """Move focus onto the element labelled *text*, verifying every step.

        If the label is not on screen yet (e.g. an off-screen carousel tile) the
        D-pad is pressed in *scan* direction until it appears.
        """
        blocked: set[str] = set()
        previous: tuple[Element | None, str | None] = (None, None)
        for _ in range(max_steps):
            data = await self.screen()
            focus = self.focused(data)
            if focus is None:
                raise AssertionError(f"No focused element while seeking {text!r}.")
            target = self.find(data, text)
            if target is not None and (target is focus or _contains(focus, target)):
                return data
            signature = (focus["parsed_bounds"], focus.get("text"))
            if previous[1] is not None and signature == previous[0]:
                blocked.add(previous[1])  # last press did not move focus
            elif previous[1] is not None:
                blocked.clear()
            if target is None:
                options = [scan]
            else:
                (fx, fy), (tx, ty) = _center(focus), _center(target)
                dx, dy = tx - fx, ty - fy
                horizontal = ("right" if dx > 0 else "left", abs(dx))
                vertical = ("down" if dy > 0 else "up", abs(dy))
                options = [d for d, _ in sorted((horizontal, vertical), key=lambda o: -o[1])]
            options = [d for d in options if d not in blocked]
            if not options:
                raise AssertionError(
                    f"Cannot reach {text!r}: every direction toward it is blocked. "
                    f"Focused: {focus.get('text')!r}."
                )
            await self.driver.press_key(options[0])
            previous = (signature[0], options[0])
        raise AssertionError(f"Did not reach {text!r} within {max_steps} presses.")

    async def select(self, text: str, **kwargs: Any) -> None:
        await self.focus(text, **kwargs)
        await self.driver.press_key("select")
