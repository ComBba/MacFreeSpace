import hashlib
import json
from dataclasses import asdict, dataclass
from typing import Literal

from policy import evaluate


@dataclass(frozen=True)
class Candidate:
    device: int
    inode: int
    modified_ns: int
    private: int
    action: Literal["cache", "archive"]
    facts: dict[str, object]

    @property
    def identity(self) -> str:
        return f"{self.device}:{self.inode}"

    def benefit(self) -> int:
        if self.action not in {"cache", "archive"} or any(type(n) is not int or n < 0
                for n in (self.device, self.inode, self.modified_ns, self.private)):
            raise ValueError("지원하지 않는 후보")
        facts = self.facts
        if (facts.get("evidenceComplete") is not True
                or facts.get("privateSizeSupported") is not True
                or facts.get("shared") is not False or type(facts.get("linkCount")) is not int
                or facts.get("linkCount") != 1 or facts.get("inUse") is not False
                or facts.get("activeReference") is not False
                or facts.get("rollbackReference") is not False
                or facts.get("indirectReference") is not False):
            return 0
        outcome = evaluate(self.action, {**facts, "privateBytes": self.private})
        if outcome["decision"] != "select":
            return 0
        if self.action == "cache":
            if facts.get("frequentReuse") is False and facts.get("jobCanStart") is False:
                return self.private
            return 0
        if (not all(facts.get(key) is True for key in
                    ("restoreVerified", "hashMatches", "metadataRestored"))
                or facts.get("originalFormatRequired") is not False
                or facts.get("archiveCostAlreadyPaid") is not False
                or facts.get("originalRetained") is not False
                or "available" not in facts or "peakRequired" not in facts):
            return 0
        net = outcome.get("archiveNet")
        return net if type(net) is int and net > 0 else 0


def project(free: int, items: list[Candidate], selected: tuple[str, ...] = ()) -> dict[str, int]:
    if type(free) is not int or free < 0 or len({item.device for item in items}) > 1:
        raise ValueError("같은 볼륨과 유효한 기준점 필요")
    eligible: dict[str, int] = {}
    seen: set[str] = set()
    ids: dict[str, list[str]] = {"cache": [], "archive": []}
    for item in items:
        if item.identity in seen:
            raise ValueError("원본 중복")
        seen.add(item.identity)
        benefit = item.benefit()
        if benefit:
            if item.action == "archive":
                peak = item.facts["peakRequired"]
                if item.facts["available"] != free or type(peak) is not int or peak < 1:
                    continue
            eligible[item.identity] = benefit
            ids[item.action].append(item.identity)
    if len(set(selected)) != len(selected) or not set(selected) <= eligible.keys():
        raise ValueError("선택할 수 없는 항목")
    result = evaluate("projection", {
        "free": free, "removeIds": ids["cache"], "archiveIds": ids["archive"],
        "removeNet": sum(eligible[i] for i in ids["cache"]),
        "archiveNet": sum(eligible[i] for i in ids["archive"]),
        "selectedNet": sum(eligible[i] for i in selected),
    })
    target, chosen = result.get("projectedFree"), result.get("selectedFree")
    if type(target) is not int or type(chosen) is not int:
        raise ValueError("예상량 검증 실패")
    return {"eligibleCount": len(eligible), "projectedFree": target,
            "selectedFree": chosen, "selectedCount": len(selected)}


def fingerprint(scope: str, free: int, items: list[Candidate], selected: tuple[str, ...],
                expires: int) -> str:
    if not scope or not selected or type(expires) is not int:
        raise ValueError("범위·선택·만료 확인 필요")
    result = project(free, items, selected)
    body = [1, scope, free, [asdict(i) for i in items], selected, expires, result]
    return hashlib.sha256(json.dumps(body, sort_keys=True, allow_nan=False).encode()).hexdigest()


def rehearse(expected: str, scope: str, free: int, items: list[Candidate], selected: tuple[str, ...],
             expires: int, now: int, consumed: set[str]) -> dict[str, object]:
    if (type(now) is not int or now >= expires or expected in consumed
            or expected != fingerprint(scope, free, items, selected, expires)):
        raise ValueError("만료·재사용 또는 상태 변경")
    consumed.add(expected)
    return {"simulation": True, "changed": 0, "planned": len(selected)}
