from pathlib import Path
from tempfile import TemporaryDirectory
from islam_space_orchestrator.engine import Engine
from islam_space_orchestrator.missions import transact
from islam_space_orchestrator.decisions import remember
from islam_space_orchestrator.runners import verify
import subprocess, json

print(
    "Docker Engine",
    subprocess.check_output(
        ["docker", "version", "--format", "{{.Server.Version}}"], text=True
    ).strip(),
    "/ Ubuntu / Python 3.12",
)
files = {
    "payment.py": "def amount(n): return n*3\n",
    "tests/test_payment.py": """import unittest
from payment import amount
class TestPayment(unittest.TestCase):
    def test_payment(self): self.assertEqual(amount(3),9)
""",
}
bad = verify({**files, "payment.py": "def amount(n): return 0\n"}, True)[-1]
print("Intentional regression", bad["status"], bad["output"][-140:])
assert bad["status"] == "failed" and "AssertionError" in bad["output"]
with TemporaryDirectory() as d:
    e = Engine(Path(d), seed=False)
    p = e.store.add_project("Store", "editor", files, "fixture")["id"]
    remember(e.store, p, "add", "payment.py", kind="protect")
    m = transact(
        e,
        p,
        "create",
        goal="add notifications",
        recipe="notifications",
        tests=True,
        pause=True,
    )
    k = m["id"]
    r = transact(e, p, "approve", k)["run_id"]
    e.executor.shutdown()
    assert e.store.run(r)["status"] == "paused"
    print("Durable checkpoint", e.store.run(r)["status"])
    e = Engine(Path(d), seed=False)
    s = transact(e, p, "resume", k)
    result = e.store.run(r)
    for name, items in result["checks"].items():
        print(name, items[-1]["status"], items[-1]["output"])
    assert (
        s["status"] == "review" and result["checks"]["after"][-1]["status"] == "passed"
    )
    e.store.apply(r)
    candidate = e.store.project(p)["files"]
    assert candidate["payment.py"] == files["payment.py"]
    external = """import unittest
from notifications import Inbox
class Acceptance(unittest.TestCase):
    def test_isolation(self):
        box=Inbox()
        box.send('a','first')
        box.send('b','private')
        box.send('a','second')
        self.assertEqual(box.read('a'),('first','second'))
        self.assertEqual(box.read('b'),('private',))
        self.assertEqual(box.read('c'),())
        with self.assertRaises(ValueError): box.send('a',' ')
"""
    report = verify({**candidate, "tests/test_acceptance.py": external}, True)[-1]
    print("Independent acceptance", report["output"])
    assert report["status"] == "passed" and "Ran 3 tests" in report["output"]
    e.store.rollback(r)
    assert e.store.project(p)["files"] == files
    print("Payment unchanged / apply + rollback verified")
    Path("docker.json").write_text(
        json.dumps(
            dict(checks=result["checks"], acceptance=report, negative=bad), indent=2
        )
    )
    e.executor.shutdown()
