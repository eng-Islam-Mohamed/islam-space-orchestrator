from dataclasses import replace

import pytest

from islam_space_orchestrator.pipeline_display import PipelineReadout, render
from islam_space_orchestrator.terminal import PIPELINE_LABELS


@pytest.mark.parametrize("message", [
    "**Review**\n\n- First\r\n- Second\tpoint" + "\nLong message" * 100,
    "\u0645\u0631\u0627\u062c\u0639\u0629\r\nStatus \u2705\nReady",
    "\n\r\n\t",
])
def test_multiline_agent_event_renders_as_single_line_without_mutation(message):
    data = PipelineReadout(("completed", "running") + ("pending",) * 5,
                           "running", message, 29, 23, 0, 0, 3)
    expected = replace(data, message=" ".join(message.split()))
    frame = render(PIPELINE_LABELS, data, fill=14, stripe_offset=15)
    assert frame.tobytes() == render(PIPELINE_LABELS, expected, fill=14, stripe_offset=15).tobytes()
    assert data.message == message
