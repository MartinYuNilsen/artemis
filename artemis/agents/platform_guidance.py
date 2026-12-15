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

"""Shared platform constraints for the Flash and Pro device-action prompts."""


def _is_tvos_target(ctx) -> bool:
    """Whether the iOS-platform target is an Apple TV (tvOS) simulator."""
    driver = getattr(ctx, "_active_driver", None)
    if driver is not None and getattr(driver, "is_tvos", False) is True:
        return True
    device_id = getattr(getattr(ctx, "device", None), "device_id", None)
    if not isinstance(device_id, str) or not device_id:
        return False
    from artemis.drivers.ios.discovery import device_matches_identifier, list_ios_simulators_sync

    return any(
        device.get("os_family") == "tvos" and device_matches_identifier(device, device_id)
        for device in list_ios_simulators_sync() or []
    )


_TVOS_GUIDANCE = (
    "Target platform: tvOS (Apple TV). There is no touchscreen: tap, swipe, "
    "long_press, and coordinate input are unavailable. The UI is focus-based and "
    "exactly one element is focused (marked focused=true in the element list). "
    "Move focus with press_key DPAD_UP/DPAD_DOWN/DPAD_LEFT/DPAD_RIGHT, activate the "
    "focused element with ENTER (or DPAD_CENTER), go back with BACK (the Siri "
    "Remote Menu button), go to the Home screen with HOME, and toggle playback "
    "with MEDIA_PLAY_PAUSE. Read the focused element after every move; count the "
    "steps from it to the target using the element positions and repeat the "
    "directional press that many times. Text entry only works while a text field "
    "or the on-screen keyboard has focus; call input_text with clear_exist=false. "
    "Android keycodes, ADB commands, power/volume keys, and app locking are "
    "unavailable. manage_app accepts installed app display names or bundle "
    "identifiers.\n\n"
)


def device_action_guidance(ctx, goal: str | None = None, knowledge_tools: bool = False) -> str:
    """Platform constraints, then any app guide that applies to this target."""
    from artemis.agents.app_guidance import app_guidance

    platform = getattr(getattr(ctx, "device", None), "mobile_platform", None)
    platform = str(getattr(platform, "value", platform)) if isinstance(getattr(platform, "value", platform), str) else ""
    if platform == "ios" and _is_tvos_target(ctx):
        platform = "tvos"
    locked = getattr(getattr(ctx, "agent_config", None), "locked_app_package", None)
    return (
        _platform_guidance(ctx, platform)
        + app_guidance(platform, locked if isinstance(locked, str) else None, goal, lookup_tool=knowledge_tools)
        # The route / note_finding instructions only where those tools are bound (Flash; not Pro's Operator).
        + (_knowledge_tools_guidance() if knowledge_tools else "")
    )


def guide_lookup_text(ctx, topic: str) -> str:
    """The ``guide`` tool: the on-demand guide sections for this run's platform and app."""
    from artemis.agents.app_guidance import guide_text

    platform = getattr(getattr(ctx, "device", None), "mobile_platform", None)
    platform = str(getattr(platform, "value", platform)) if isinstance(getattr(platform, "value", platform), str) else ""
    if platform == "ios" and _is_tvos_target(ctx):
        platform = "tvos"
    locked = getattr(getattr(ctx, "agent_config", None), "locked_app_package", None)
    return guide_text(platform, locked if isinstance(locked, str) else None, topic)


def _knowledge_tools_guidance() -> str:
    """How to use route and note_finding, when the app's knowledge folders are configured."""
    from artemis.agents.app_knowledge import inbox_dir, maps_dir

    parts = []
    if maps_dir() is not None:
        parts.append(
            "Use route(target) for the keys to a menu, tab, button or setting of the app instead of searching for it; "
            "check the focus after each key."
        )
    if inbox_dir() is not None:
        parts.append(
            "When you find something about the app that the guides do not say (a screen, menu, dialog, where focus "
            "lands, a trap, a bug, or what a type of detail page shows), call note_finding once for it, on that screen. "
            "Name the part of the app (the shell, a feed, or a detail page type), never a title as if it were fixed: "
            "feed content changes daily."
        )
    return ("App knowledge tools: " + " ".join(parts) + "\n\n") if parts else ""


def _platform_guidance(ctx, platform) -> str:
    if platform == "tvos":
        return _TVOS_GUIDANCE
    if platform != "ios":
        return ""
    return (
        "Target platform: iOS. For input_text, explicitly set clear_exist=false; "
        "type into an empty field or at its existing cursor. After typing into a URL "
        "or search field, submit it with press_key(enter) or by tapping the "
        "keyboard's Go/Search button; typing alone does not navigate. Whole-field "
        "clearing, Android keycodes, Back/Delete keys, ADB commands, and app "
        "locking are unavailable. iOS has no Back button: never call press_key "
        "with BACK; return to the previous screen with the app's back chevron "
        "(top-left) instead. press_key supports enter, home, power, volume_up, "
        "volume_down, and app_switch. manage_app accepts installed iOS display "
        "names or bundle identifiers. Action coordinates use the screenshot's "
        "normalized 0-1000 space.\n\n"
    )
