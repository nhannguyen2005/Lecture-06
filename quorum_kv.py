"""Gifford's Quorum-Based Key-Value Store (Voting Rules: NR + NW > N and NW > N/2)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


class QuorumConfigError(ValueError):
    """Raised when (N, NR, NW) violates Gifford's quorum inequalities."""


class QuorumUnavailableError(RuntimeError):
    """Raised when too many nodes crashed to gather NR or NW votes."""


@dataclass(frozen=True)
class QuorumCheckResult:
    n: int
    nr: int
    nw: int
    rw_overlap_ok: bool  # NR + NW > N
    ww_overlap_ok: bool  # NW > N / 2
    bounds_ok: bool
    valid: bool
    reason: str


def validate_gifford_quorum(n: int, nr: int, nw: int) -> QuorumCheckResult:
    bounds_ok = n >= 1 and 1 <= nr <= n and 1 <= nw <= n
    rw_overlap_ok = (nr + nw) > n
    ww_overlap_ok = (2 * nw) > n  # exact integer check for NW > N/2
    valid = bounds_ok and rw_overlap_ok and ww_overlap_ok

    reasons: list[str] = []
    if not bounds_ok:
        reasons.append(f"Bounds violated: require 1 <= NR, NW <= N (got N={n}, NR={nr}, NW={nw})")
    if not rw_overlap_ok:
        reasons.append(f"Read-Write overlap violated: NR + NW = {nr + nw} <= N ({n}) -> stale reads possible")
    if not ww_overlap_ok:
        reasons.append(f"Write-Write overlap violated: NW = {nw} <= N/2 ({n / 2:.1f}) -> concurrent write conflict possible")
    return QuorumCheckResult(
        n=n,
        nr=nr,
        nw=nw,
        rw_overlap_ok=rw_overlap_ok,
        ww_overlap_ok=ww_overlap_ok,
        bounds_ok=bounds_ok,
        valid=valid,
        reason="OK (satisfies NR+NW>N and NW>N/2)" if valid else "; ".join(reasons),
    )


@dataclass
class ReplicaEntry:
    value: Any
    version: int


class ReplicaNode:
    def __init__(self, node_id: str) -> None:
        self.node_id = node_id
        self.alive = True
        self.data: dict[str, ReplicaEntry] = {}

    def get(self, key: str) -> ReplicaEntry:
        return self.data.get(key, ReplicaEntry(value=None, version=0))

    def put(self, key: str, value: Any, version: int) -> None:
        cur = self.data.get(key)
        if cur is None or version >= cur.version:
            self.data[key] = ReplicaEntry(value=value, version=version)


class QuorumKVStore:
    """Simulated N-replica key-value store enforcing Gifford voting rules."""

    def __init__(self, n: int, nr: int, nw: int, enforce_quorum: bool = True) -> None:
        self.check = validate_gifford_quorum(n, nr, nw)
        if enforce_quorum and not self.check.valid:
            raise QuorumConfigError(self.check.reason)
        self.n = n
        self.nr = nr
        self.nw = nw
        self.nodes = [ReplicaNode(f"R{i}") for i in range(1, n + 1)]

    def alive_nodes(self) -> list[ReplicaNode]:
        return [node for node in self.nodes if node.alive]

    def crash_node(self, node_id: str) -> None:
        for node in self.nodes:
            if node.node_id == node_id:
                node.alive = False
                return
        raise KeyError(node_id)

    def recover_node(self, node_id: str) -> None:
        for node in self.nodes:
            if node.node_id == node_id:
                node.alive = True
                return
        raise KeyError(node_id)

    def write(self, key: str, value: Any, subset: list[str] | None = None) -> dict[str, Any]:
        pool = self._select_nodes(self.nw, subset, op="WRITE")
        max_ver = max(node.get(key).version for node in pool)
        new_ver = max_ver + 1
        for node in pool:
            node.put(key, value, new_ver)
        return {
            "op": "WRITE",
            "key": key,
            "value": value,
            "version": new_ver,
            "quorum": [n.node_id for n in pool],
        }

    def read(self, key: str, subset: list[str] | None = None, read_repair: bool = False) -> dict[str, Any]:
        pool = self._select_nodes(self.nr, subset, op="READ")
        votes = [(node, node.get(key)) for node in pool]
        winner_node, winner_entry = max(votes, key=lambda item: item[1].version)

        repaired: list[str] = []
        if read_repair and winner_entry.version > 0:
            for node, entry in votes:
                if entry.version < winner_entry.version:
                    node.put(key, winner_entry.value, winner_entry.version)
                    repaired.append(node.node_id)

        return {
            "op": "READ",
            "key": key,
            "value": winner_entry.value,
            "version": winner_entry.version,
            "winner": winner_node.node_id,
            "quorum": [(n.node_id, e.version, e.value) for n, e in votes],
            "repaired": repaired,
        }

    def _select_nodes(self, needed: int, subset: list[str] | None, op: str) -> list[ReplicaNode]:
        alive = self.alive_nodes()
        if subset is not None:
            by_id = {n.node_id: n for n in alive}
            chosen = [by_id[nid] for nid in subset if nid in by_id]
        else:
            chosen = alive[:needed]
        if len(chosen) < needed:
            raise QuorumUnavailableError(
                f"{op} failed: need {needed} alive votes, only {len(chosen)} available "
                f"(alive={[n.node_id for n in alive]})"
            )
        return chosen[:needed]

