"""Translate a hosted recommendation into an allow-listed, reviewable mission."""

import json
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from .hosted import Hosted, SECRET, SENSITIVE
from .plans import REVIEWS, compile_plan
from .sources import language, safe_name, test_file
from .decisions import guidance, protect, records


class Advice(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    agents: list[str] = Field(min_length=4, max_length=7)
    focus: list[str] = Field(min_length=1)
    outputs: list[str]
    reason: str = Field(min_length=1, max_length=900)
    criteria: str = Field(min_length=1, max_length=1200)


def propose_ai(store, p, item, calls):
    if calls is not None and calls < 5:
        raise ValueError("Allow at least five requests for autonomous mode.")
    state = dict(
        goal=item["goal"],
        focus=[x for x in item["focus"] if language(x)],
        findings=[],
        model_calls=0,
        limits={"calls": calls},
    )
    with store.connection() as db:
        state.update(guidance(records(db, p["id"], "memory")))
    if not state["focus"]:
        raise ValueError("Select a project with supported source files.")
    ai = Hosted(state)
    answer = ai.ask(
        "planner", p["files"], json.dumps(item["evidence"], ensure_ascii=False)
    )
    try:
        idea = Advice.model_validate(answer)
    except ValidationError:
        raise ValueError(
            "Invalid planner schema. Review usage before retrying."
        ) from None
    required = {"repair", "tests", "judge"}
    selected = set(idea.agents)
    if (
        not required <= selected
        or not selected.intersection(REVIEWS)
        or not selected <= required.union(REVIEWS)
    ):
        raise ValueError("Invalid planner stages.")
    if not set(idea.focus) <= set(state["sent"]):
        raise ValueError("Planner exceeded the submitted source scope.")
    outputs = [safe_name(x) for x in idea.outputs]
    if not any(test_file(x) for x in outputs):
        raise ValueError("Plan must include a new regression suite in a tests folder.")
    reserved = {x.casefold() for x in p["files"]}
    for x in outputs:
        if (
            not language(x)
            or x.casefold() in reserved
            or x.startswith(".")
            or "/." in x
        ):
            raise ValueError("Invalid or conflicting planned file.")
        reserved.add(x.casefold())
    with store.connection() as db:
        protect(db, p["id"], outputs)
    if SECRET.search(str(answer)) or SENSITIVE.search(str(answer)):
        raise ValueError("Sensitive planner response rejected.")
    if calls is not None and len(idea.agents) + state["model_calls"] > calls:
        raise ValueError("Plan needs more calls than allowed. No execution started.")
    plan = compile_plan(agents=",".join(idea.agents), hosted=True)
    item.update(
        plan=plan,
        reason=idea.reason,
        criteria=idea.criteria,
        focus=idea.focus,
        outputs=outputs,
        scope="Approved source and listed outputs only",
        planner=dict(job=ai.job, cost=state["ai_cost"], tokens=state["ai_tokens"]),
        calls_used=state["model_calls"],
        actual_cost=state["ai_cost"],
        stage_reasons={n["stage"]: idea.reason for n in plan["nodes"]},
    )
