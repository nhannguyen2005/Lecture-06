"""Automated tests for Lecture 06 — Gifford Quorum Key-Value Store."""

import unittest

from quorum_kv import (
    QuorumConfigError,
    QuorumKVStore,
    QuorumUnavailableError,
    validate_gifford_quorum,
)


class TestLecture06(unittest.TestCase):
    def test_gifford_inequality_validation(self) -> None:
        self.assertTrue(validate_gifford_quorum(5, 1, 5).valid)
        self.assertTrue(validate_gifford_quorum(5, 2, 4).valid)
        self.assertTrue(validate_gifford_quorum(5, 3, 3).valid)
        self.assertTrue(validate_gifford_quorum(6, 3, 4).valid)

        # NR + NW <= N fails read-write overlap
        bad_rw = validate_gifford_quorum(5, 2, 3)
        self.assertFalse(bad_rw.valid)
        self.assertFalse(bad_rw.rw_overlap_ok)
        self.assertTrue(bad_rw.ww_overlap_ok)

        # NW <= N/2 fails write-write overlap
        bad_ww = validate_gifford_quorum(6, 4, 3)
        self.assertFalse(bad_ww.valid)
        self.assertTrue(bad_ww.rw_overlap_ok)
        self.assertFalse(bad_ww.ww_overlap_ok)

        with self.assertRaises(QuorumConfigError):
            QuorumKVStore(n=5, nr=2, nw=2)

    def test_read_heavy_and_balanced_overlap(self) -> None:
        rh = QuorumKVStore(n=5, nr=1, nw=5)
        rh.write("k", "v1")
        for i in range(1, 6):
            res = rh.read("k", subset=[f"R{i}"])
            self.assertEqual(res["value"], "v1")
            self.assertEqual(res["version"], 1)

        bal = QuorumKVStore(n=5, nr=3, nw=3)
        bal.write("k", "v1", subset=["R1", "R2", "R3"])
        bal.write("k", "v2", subset=["R3", "R4", "R5"])
        # Any 3-node read must overlap {R3, R4, R5} and return v2
        res = bal.read("k", subset=["R1", "R2", "R5"], read_repair=True)
        self.assertEqual(res["value"], "v2")
        self.assertEqual(res["version"], 2)
        self.assertEqual(set(res["repaired"]), {"R1", "R2"})

    def test_crash_tolerance_bounds(self) -> None:
        store = QuorumKVStore(n=5, nr=3, nw=3)
        store.write("x", 10)
        store.crash_node("R1")
        store.crash_node("R2")
        w = store.write("x", 20)
        self.assertEqual(w["version"], 2)
        self.assertEqual(store.read("x")["value"], 20)

        # 3rd crash breaks quorum (only 2 alive < 3)
        store.crash_node("R3")
        with self.assertRaises(QuorumUnavailableError):
            store.write("x", 30)
        with self.assertRaises(QuorumUnavailableError):
            store.read("x")

        # Recovering 1 stale node restores quorum while still returning fresh v2
        store.recover_node("R1")
        r = store.read("x")
        self.assertEqual(r["value"], 20)
        self.assertEqual(r["version"], 2)

    def test_invalid_quorum_causes_stale_read_when_unenforced(self) -> None:
        broken = QuorumKVStore(n=5, nr=2, nw=2, enforce_quorum=False)
        broken.write("order", "PAID", subset=["R1", "R2"])
        stale = broken.read("order", subset=["R4", "R5"])
        self.assertIsNone(stale["value"])
        self.assertEqual(stale["version"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)

