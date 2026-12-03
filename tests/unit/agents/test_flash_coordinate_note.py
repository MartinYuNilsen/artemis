"""The Flash tail reminds the model that coordinates are 0-1000 when the screenshot is small (iPhone 402x874)."""

from io import BytesIO
from unittest.mock import patch

from PIL import Image

import pytest

from artemis.agents.flash.runner import FlashRunner, _coordinate_note
from artemis.context import ArtemisContext
from artemis.memory.transcript import EPHEMERAL_BLOCKS_KEY, TranscriptLedger


@pytest.fixture
def mock_context():
    from unittest.mock import Mock

    ctx = Mock(spec=ArtemisContext)
    ctx.llm_config = Mock()
    cfg = Mock()
    cfg.model = "gemini-2.5-flash"
    cfg.temperature = 0.1
    ctx.llm_config.get_agent.return_value = cfg
    ctx.device = Mock()
    ctx.device.device_width = 1080
    ctx.device.device_height = 2400
    ctx.data_engine = None
    ctx.adb_client = None
    ctx.driver = Mock()
    return ctx


def _png(width: int, height: int) -> bytes:
    out = BytesIO()
    Image.new("RGB", (width, height)).save(out, "PNG")
    return out.getvalue()


def test_note_for_small_screenshot():
    note = _coordinate_note(_png(402, 874))
    assert note and "402x874" in note and "0-1000" in note


def test_no_note_for_large_or_unreadable_screenshot():
    assert _coordinate_note(_png(1920, 1080)) is None
    assert _coordinate_note(_png(1080, 2400)) is None
    assert _coordinate_note(b"IMG") is None


def test_tail_keeps_heading_and_marks_note_ephemeral(mock_context):
    with patch("artemis.controllers.unified_controller.get_driver"):
        runner = FlashRunner(mock_context, goal="Open Settings")
        tail = runner._build_tail(TranscriptLedger(), 1, _png(402, 874), "[1] Settings")
    texts = [b["text"] for b in tail.content if b["type"] == "text"]
    assert texts[1] == "--- Current Screenshot ---"
    assert any(t.startswith("Coordinate note:") for t in texts)
    note_index = next(
        i for i, b in enumerate(tail.content) if b.get("text", "").startswith("Coordinate note:")
    )
    assert note_index in tail.additional_kwargs[EPHEMERAL_BLOCKS_KEY]
