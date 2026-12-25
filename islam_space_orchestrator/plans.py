"""Validate a constrained DAG. Never interpret user-supplied expressions."""

from concurrent.futures import ThreadPoolExecutor
from typing import Literal
from .checked import Field, Invalid, Model

REVIEWS = ("review", "security", "performance", "architecture")
ORDER = ("intake", *REVIEWS, "repair", "tests", "verify", "judge")
POOL = ThreadPoolExecutor(max_workers=4, thread_name_prefix="iso-review")


class Node(Model, strict=True):
    id: str = Field(pattern=r"[a-zA-Z][a-zA-Z0-9_-]{0,39}")
    stage: str
    needs: list[str] = Field(max_length=9)
    when: Literal["always", "findings", "clean", "tests_failed", "quality_below"] = (
        "always"
    )
    optional: bool = False


class Plan(Model, strict=True):
    schema_version: Literal[1]
    name: str = Field(min_length=1, max_length=70)
    mode: Literal["local", "hosted"] = "local"
    max_parallel: int = Field(4, ge=1, le=4)
    max_attempts: int = Field(3, ge=1, le=3)
    nodes: list[Node] = Field(min_length=2, max_length=9)


def validate(raw, hosted=False):
    try:
        plan = Plan.check(raw)
    except Invalid as exc:
        raise ValueError("This plan has a wrong field: " + ".".join(map(str, exc.loc))) from None
    if (plan.mode == "hosted") != hosted:
        raise ValueError("The plan and your choice about AI do not agree. Turn AI on or off to match the plan.")
    by_id = {n.id: n for n in plan.nodes}
    stages = {n.stage: n for n in plan.nodes}
    if (
        len(by_id) != len(plan.nodes)
        or len(stages) != len(plan.nodes)
        or not set(stages) <= set(ORDER)
    ):
        raise ValueError("An agent in this plan is unknown or used twice.")
    if not {"intake", "verify"} <= stages.keys():
        raise ValueError("Every plan needs Reading first and the Tester.")
    done = set()
    sorted_nodes = []
    ancestors = {}
    while len(done) < len(by_id):
        n = next(
            (v for v in plan.nodes if v.id not in done and set(v.needs) <= done), None
        )
        if not n:
            raise ValueError("An agent waits for one that is missing or that comes after it.")
        if len(set(n.needs)) != len(n.needs):
            raise ValueError("An agent waits for the same agent twice.")
        ancestors[n.stage] = set().union(
            *({by_id[k].stage} | ancestors[by_id[k].stage] for k in n.needs)
        )
        done.add(n.id)
        sorted_nodes.append(n)
    for n in sorted_nodes:
        deps = ancestors[n.stage]
        rank = lambda s: 1 if s in REVIEWS else ORDER.index(s)
        required = {s for s in stages if rank(s) < rank(n.stage)}
        if not required <= deps or (n.optional and n.stage not in REVIEWS):
            raise ValueError(
                "Connect intake, all reviews, changes, verify and judge in that order."
            )
        if n.when in ("findings", "clean") and (
            n.stage not in ("repair", "tests") or not deps.intersection(REVIEWS)
        ):
            raise ValueError("The condition on findings needs a reviewing agent before it.")
        if n.when in ("tests_failed", "quality_below") and n.stage != "judge":
            raise ValueError("A condition on check results works only after the Tester.")
        if n.stage in ("intake", "verify") and n.when != "always":
            raise ValueError("Reading and the Tester always run. They cannot have a condition.")
    plan.nodes = sorted_nodes
    return plan.dump()


def compile_plan(workflow="repair", agents="", raw=None, hosted=False):
    if raw is not None:
        return validate(raw, hosted)
    if agents:
        chosen = [x.strip() for x in agents.split(",")]
        if len(set(chosen)) != len(chosen) or not set(chosen) <= set(ORDER) - {
            "intake",
            "verify",
        }:
            raise ValueError("Use unique names: " + ", ".join(ORDER[1:-2] + ("judge",)))
    elif workflow == "repair":
        chosen = [*REVIEWS, "repair", "tests", "judge"]
    elif workflow == "review":
        chosen = list(REVIEWS)
    else:
        chosen = [workflow]
    nodes = [dict(id="intake", stage="intake", needs=[])]
    prev = []
    for s in chosen:
        if s in REVIEWS:
            nodes.append(dict(id=s, stage=s, needs=["intake"]))
            prev.append(s)
    prev = prev or ["intake"]
    for s in ("repair", "tests", "verify", "judge"):
        if s in chosen or s == "verify":
            nodes.append(dict(id=s, stage=s, needs=prev))
            prev = [s]
    return validate(
        dict(
            schema_version=1,
            name="custom" if agents else workflow,
            mode="hosted" if hosted else "local",
            nodes=nodes,
        ),
        hosted,
    )


def waves(plan):
    pending = [n for n in plan["nodes"] if n["stage"] in REVIEWS]
    done = {n["id"] for n in plan["nodes"] if n["stage"] == "intake"}
    while pending:
        batch = [n for n in pending if set(n["needs"]) <= done][: plan["max_parallel"]]
        if not batch:
            raise ValueError("No later agent uses the result of one of the reviews.")
        yield batch
        done.update(n["id"] for n in batch)
        pending = [n for n in pending if n not in batch]


def enabled(node, findings, failed=None, score=None):
    return bool(
        node
        and {
            "always": True,
            "findings": bool(findings),
            "clean": not findings,
            "tests_failed": bool(failed),
            "quality_below": score is not None and score < 80,
        }[node["when"]]
    )
