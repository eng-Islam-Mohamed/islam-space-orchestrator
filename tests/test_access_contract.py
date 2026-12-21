"""Offline executable specification for next gateway policies. No production networking."""

from dataclasses import dataclass, field
from threading import Lock
from concurrent.futures import ThreadPoolExecutor
import pytest


@dataclass
class SamplePolicy:
    day_limit: int = 20
    monthly: int = 30
    lifetime: int = 40
    devices: int = 1
    expires: str = "2030-01-01"
    approved: bool = False
    generation: int = 1
    sessions: set = field(default_factory=set)
    ledger: list = field(default_factory=list)
    lock: Lock = field(default_factory=Lock)

    def open(self, device, generation):
        if (
            self.generation != generation
            or not self.approved
            or len(self.sessions | {device}) > self.devices
        ):
            raise PermissionError
        self.sessions.add(device)

    def reserve(self, device, day, job, stage, amount):
        with self.lock:
            if device not in self.sessions or day >= self.expires:
                return False
            for d, j, s, cost in self.ledger:
                if j == job and (day != d or stage == s):
                    return False
            for length, limit in [
                (10, self.day_limit),
                (7, self.monthly),
                (0, self.lifetime),
            ]:
                jobs = {j for d, j, _, _ in self.ledger if d[:length] == day[:length]}
                if len(jobs | {job}) > limit:
                    return False
            if amount + sum(c for d, _, _, c in self.ledger if d == day) > 20:
                return False
            self.ledger.append((day, job, stage, amount))
            return True


def test_contract_concurrent_holds():
    p = SamplePolicy(approved=True)
    p.open("a", 1)
    with ThreadPoolExecutor(2) as pool:
        assert (
            sum(
                pool.map(
                    lambda n: p.reserve("a", "2027-01-01", n, "review", 11), range(2)
                )
            )
            == 1
        )


def test_contract_sessions_utc_and_rotation():
    p = SamplePolicy()
    with pytest.raises(PermissionError):
        p.open("a", 1)
    p.approved = True
    p.open("a", 1)
    with pytest.raises(PermissionError):
        p.open("b", 1)
    for i in range(5):
        assert p.reserve("a", "2027-01-01", i, "review", 1)
    assert p.day_limit == 20
    p.day_limit = 30
    p.sessions.clear()
    p.open("a", 1)
    assert len(p.ledger) == 5
    p.generation += 1
    p.sessions.clear()
    with pytest.raises(PermissionError):
        p.open("a", 1)
    p.open("a", 2)
    assert not p.reserve("a", "2027-01-01", 6, "review", 20)
    assert p.reserve("a", "2027-01-02", 7, "review", 20)
    assert not p.reserve("a", "2030-01-01", 8, "review", 1)
    p.monthly = 6
    assert not p.reserve("a", "2027-01-03", 8, "review", 1)
    assert p.reserve("a", "2027-02-01", 8, "review", 1)
    p.lifetime = 7
    assert not p.reserve("a", "2027-03-01", 9, "review", 1)
