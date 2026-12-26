from datetime import datetime, timezone

from islam_space_orchestrator import mesh_art


def run_record(**overrides):
    now = datetime.now(timezone.utc).isoformat()
    record = {
        "id": "abc123abc123", "status": "running", "finished": None, "model_calls": 9, "ai_cost": .0023, "ai_tokens": 6000,
        "stages": {"intake": "completed", "review": "completed", "security": "running", "performance": "running",
                   "architecture": "pending", "repair": "pending", "verify": "pending"},
        "nodes": {"tests": "pending", "judge": "pending"},
        "coverage": {"security": {"completed": 3, "batches": 12}},
        "events": [
            {"stage": "security", "status": "running", "message": "Security batch 4/12", "at": now},
            {"stage": "review", "status": "completed", "message": "Reviewed the 45 highest-priority of 99 source files", "at": now},
            {"stage": "review", "status": "completed", "message": "**src/login/actions.ts:17** open redirect via backslash", "at": now},
            {"stage": "repair", "status": "completed", "message": "Prepared 2 proposed file changes", "at": now},
            {"stage": "verify", "status": "completed", "message": "21 passed, 0 failed, 0 blocked", "at": now},
        ],
    }
    record.update(overrides)
    return record


def test_transmissions_follow_the_agent_conversation():
    messages = [(source, target, label) for _, source, target, label in mesh_art.transmissions(run_record())]
    assert messages[0] == ("core", "security", "batch 4/12")
    assert messages[1][:2] == ("review", "repair") and messages[1][2].startswith("actions.ts:17 open redirect")
    assert ("repair", "tests", "2 file changes") in messages
    assert messages[-1][:2] == ("tests", "judge")


def test_frames_render_at_every_size_and_state():
    live = run_record()
    done = run_record(status="completed", finished="2026-12-21T20:00:00+00:00")
    for record in (None, live, done):
        for width, height in ((132, 24), (96, 20), (64, 15), (50, 10)):
            frame = mesh_art.render(record, width, height, 1000.5)
            lines = frame.plain.split("\n")
            assert all(len(row) <= width for row in lines)
            if width >= 60 and height >= 15:
                assert len(lines) == height and "AGENT MESH" in lines[0]
    text = mesh_art.render(live, 96, 20, 1000.5).plain
    assert "SENTINEL" in text and "03/12" in text and "ORCHESTRATOR" in text


def test_frames_are_deterministic_without_motion():
    record = run_record()
    assert mesh_art.render(record, 96, 20, 10.0, motion=False).plain == mesh_art.render(record, 96, 20, 99.0, motion=False).plain


def test_still_frames_keep_the_eye_open():
    still = mesh_art.render(run_record(), 96, 20, 0.0, motion=False).plain
    blinking = mesh_art.render(run_record(), 96, 20, 6.3 * 100 + .05).plain
    assert sum(still.count(sign) for sign in "▀▄█") > 2 * sum(blinking.count(sign) for sign in "▀▄█")


def test_the_eye_looks_at_the_agent_that_works():
    where = {"review": (18, 3), "judge": (78, 16)}
    assert mesh_art.looking([where["review"]], 48, 9, 96, 17, 5.0)[0] < -.5 < .5 < mesh_art.looking([where["judge"]], 48, 9, 96, 17, 5.0)[0]
    turns = {round(mesh_art.looking(list(where.values()), 48, 9, 96, 17, t / 10)[0]) for t in range(40)}
    assert turns >= {-1, 1}  # With two at work, it looks at each in turn.
    assert mesh_art.looking([], 48, 9, 96, 17, 5.0) == (0, 0)
