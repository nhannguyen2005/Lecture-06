"""Lecture 06 — Gifford Quorum-Based Key-Value Store (Voting Rules Demo)."""

from __future__ import annotations

from quorum_kv import QuorumKVStore, QuorumUnavailableError, validate_gifford_quorum


def main() -> None:
    print("=" * 82)
    print("INT1405 Lecture 06 — Quorum-Based Key-Value Store (Gifford's Voting Rules)")
    print("=" * 82)

    # 1. Validate Gifford Inequalities across common configs
    print("\n[1] GIFFORD QUORUM INEQUALITY VALIDATION (NR + NW > N  and  NW > N/2)")
    configs = [
        ("Read-Heavy (ROWA)", 5, 1, 5),
        ("Read-Optimized", 5, 2, 4),
        ("Balanced", 5, 3, 3),
        ("Write-Heavy (N=6)", 6, 3, 4),
        ("INVALID: NR+NW<=N", 5, 2, 3),
        ("INVALID: NW<=N/2", 5, 4, 2),
        ("INVALID: Both fail", 5, 2, 2),
    ]
    print(f"{'Profile':<22} {'N':<3} {'NR':<3} {'NW':<3} {'Valid':<6} Reason")
    print("-" * 82)
    for name, n, nr, nw in configs:
        res = validate_gifford_quorum(n, nr, nw)
        print(f"{name:<22} {n:<3} {nr:<3} {nw:<3} {str(res.valid):<6} {res.reason}")

    # 2. Read-Heavy vs Balanced Config Trace
    print("\n[2] READ-HEAVY (N=5, NR=1, NW=5) vs BALANCED (N=5, NR=3, NW=3)")
    rh = QuorumKVStore(n=5, nr=1, nw=5)
    w1 = rh.write("price", 100)
    r1 = rh.read("price", subset=["R5"])
    print(f"  Read-Heavy WRITE -> v{w1['version']} on {w1['quorum']}")
    print(f"  Read-Heavy READ (1 node only!) -> value={r1['value']} v{r1['version']} from {r1['quorum']}")

    bal = QuorumKVStore(n=5, nr=3, nw=3)
    w2 = bal.write("balance", 500, subset=["R1", "R2", "R3"])
    r2 = bal.read("balance", subset=["R3", "R4", "R5"], read_repair=True)
    print(f"  Balanced   WRITE -> v{w2['version']} on {w2['quorum']}")
    print(f"  Balanced   READ  -> value={r2['value']} v{r2['version']} overlap={r2['winner']} votes={r2['quorum']} repaired={r2['repaired']}")

    # 3. Crash-Tolerance & Recovery Scenario (N=5, NR=3, NW=3 survives up to 2 crashes)
    print("\n[3] CRASH-TOLERANCE & STALE-NODE RECOVERY (N=5, NR=3, NW=3)")
    bal.crash_node("R1")
    bal.crash_node("R2")
    w3 = bal.write("balance", 750)
    print(f"  After crashing R1 & R2 (2 failures): WRITE succeeded -> v{w3['version']} on {w3['quorum']}")
    r3 = bal.read("balance")
    print(f"  After crashing R1 & R2 (2 failures): READ  succeeded -> value={r3['value']} v{r3['version']}")

    bal.crash_node("R3")
    try:
        bal.write("balance", 999)
    except QuorumUnavailableError as err:
        print(f"  After crashing R3 (3 failures > tolerance 2): {err}")

    bal.recover_node("R1")
    bal.recover_node("R2")
    # R1 & R2 are stale (v1), R4 & R5 are fresh (v2) — any 3-node read MUST intersect fresh set!
    r4 = bal.read("balance", subset=["R1", "R2", "R4"], read_repair=True)
    print(f"  After R1 & R2 recover (stale v1): READ(R1,R2,R4) -> fresh value={r4['value']} v{r4['version']} | repaired={r4['repaired']}")

    # 4. Why Violating Gifford's Rule Breaks Consistency (Stale Read Anomaly)
    print("\n[4] ANOMALY DEMO WHEN GIFFORD RULE IS VIOLATED (N=5, NR=2, NW=2, enforce=False)")
    broken = QuorumKVStore(n=5, nr=2, nw=2, enforce_quorum=False)
    broken.write("status", "PAID", subset=["R1", "R2"])
    stale = broken.read("status", subset=["R4", "R5"])
    print(f"  Wrote status='PAID' to [R1, R2], then READ from disjoint [R4, R5] -> STALE value={stale['value']} (v{stale['version']})!")


if __name__ == "__main__":
    main()

