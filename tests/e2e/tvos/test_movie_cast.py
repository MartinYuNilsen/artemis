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

"""tvOS: open a film in TV 2 Play and read its cast, with no LLM at run time.

Generated from an Artemis exploration (Home -> Film tab -> Interstellar ->
"Medvirkende"). Needs a booted Apple TV simulator with the app installed and
Xcode 27 agent approval. Run explicitly:

    ARTEMIS_TVOS_UDID=<simulator UDID> uv run pytest tests/e2e/tvos -m e2e

or as a script: uv run python tests/e2e/tvos/test_movie_cast.py.
"""

import asyncio
import json
import os
import subprocess

import pytest

from artemis.drivers.ios.xcode_driver import XcodeSimulatorDriver
from tests.e2e.tvos.remote import TvosRemote

APP_BUNDLE = os.environ.get("TVOS_APP_BUNDLE", "no.tv2.sumo.qa")
MOVIE = os.environ.get("TVOS_MOVIE", "Interstellar")
EXPECTED_ACTORS = ("Matthew McConaughey", "Anne Hathaway", "Jessica Chastain")


def _booted_tvos_udid() -> str | None:
    udid = os.environ.get("ARTEMIS_TVOS_UDID")
    if udid:
        return udid
    out = subprocess.run(
        ["xcrun", "simctl", "list", "devices", "booted", "--json"],
        capture_output=True,
        text=True,
        check=False,
    ).stdout
    for runtime, devices in json.loads(out or "{}").get("devices", {}).items():
        if ".tvOS-" in runtime and devices:
            return devices[0]["udid"]
    return None


async def read_cast(udid: str) -> tuple[str, str]:
    driver = XcodeSimulatorDriver(device_id=udid)
    await driver.connect()
    try:
        remote = TvosRemote(driver)
        # Fresh app state, then wait for the home screen's menu to take focus.
        try:
            await driver.stop_app(APP_BUNDLE)
        except RuntimeError as error:
            if "found nothing to terminate" not in str(error):
                raise  # not running is fine; any other failure is real
        await driver.launch_app(APP_BUNDLE)
        await remote.wait_until(
            lambda d: (remote.focused(d) or {}).get("text") == "Hjem",
            "Home tab focused after launch",
            timeout=45,
        )
        # Top menu: focus lands on the Film tab and the page loads without ENTER.
        await remote.focus("Film", scan="right")
        await remote.wait_for_text("Film", timeout=20)
        await remote.press("down")  # menu bar -> first content row
        await remote.select(MOVIE, scan="right")
        data = await remote.wait_for_text("Medvirkende", timeout=30)
        texts = remote.texts(data)
        cast = texts[texts.index("Medvirkende") + 1]
        # The app uses non-breaking spaces inside names; normalize before asserting.
        return " ".join(cast.split()), MOVIE
    finally:
        await driver.disconnect()


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_movie_detail_lists_cast():
    udid = _booted_tvos_udid()
    if not udid:
        pytest.skip("No booted tvOS simulator (set ARTEMIS_TVOS_UDID).")
    cast, title = await read_cast(udid)
    for actor in EXPECTED_ACTORS:
        assert actor in cast, f"{actor!r} missing from {title} cast: {cast!r}"


if __name__ == "__main__":
    target = _booted_tvos_udid()
    assert target, "Boot a tvOS simulator first."
    print(asyncio.run(read_cast(target)))
