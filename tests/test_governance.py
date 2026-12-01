"""治理证据链、状态摘要与跨算力回放测试。"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND))

from governance import GovernanceRecorder, stable_hash, world_catalog_hash  # noqa: E402
from governance_replay import compare_profiles, replay_profile  # noqa: E402
from memory_ledger import MemoryLedger  # noqa: E402
from world_state import build_demo_state  # noqa: E402
from actions import apply_action  # noqa: E402


class TestCanonicalEvidence(unittest.TestCase):
    def test_hash_is_order_independent(self):
        self.assertEqual(stable_hash({"a": 1, "b": 2}), stable_hash({"b": 2, "a": 1}))

    def test_recorder_chain_and_secret_redaction(self):
        with tempfile.TemporaryDirectory() as directory:
            recorder = GovernanceRecorder(Path(directory) / "trace.jsonl")
            first = recorder.record(
                "dialogue.received",
                trace_id="tr_test",
                payload={"message": "hello", "api_key": "should-not-persist"},
            )
            second = recorder.record(
                "action.decision",
                trace_id="tr_test",
                parent_ids=[first["event_id"]],
                payload={"accepted": False},
            )
            self.assertEqual(recorder.validate()["valid"], True)
            self.assertEqual(recorder.validate("tr_test")["valid"], True)
            self.assertEqual(len(recorder.read("tr_test")), 2)
            raw = (Path(directory) / "trace.jsonl").read_text(encoding="utf-8")
            self.assertNotIn("should-not-persist", raw)
            self.assertEqual(second["previous_hash"], first["chain_hash"])
            self.assertEqual(first["catalog_hash"], world_catalog_hash())


class TestDecisionReplay(unittest.TestCase):
    def test_profiles_are_policy_consistent(self):
        report = compare_profiles(["H100", "local-workstation", "cloud-api"])
        self.assertTrue(report["governance_consistent"])
        self.assertEqual(report["action_count"], 4)
        self.assertTrue(all(item["same_final_state_as_baseline"] for item in report["comparisons"]))
        self.assertTrue(all(item["same_catalog_as_baseline"] for item in report["comparisons"]))

    def test_forbidden_action_is_part_of_replay(self):
        run = replay_profile("H100")
        self.assertEqual(run["decisions"][-1]["code"], "forbidden")
        self.assertFalse(run["decisions"][-1]["accepted"])


class TestStateDigest(unittest.TestCase):
    def test_action_changes_state_digest_and_audit_metadata(self):
        state = build_demo_state()
        before = state.state_hash()
        verdict = apply_action(
            state,
            "accept_quest",
            {"quest_id": "q_review"},
            "player",
            trace_id="tr_state",
            model_profile="H100",
        )
        self.assertTrue(verdict.accepted)
        self.assertNotEqual(before, verdict.state_hash)
        self.assertEqual(state.events()[-1]["trace_id"], "tr_state")
        self.assertTrue(state.events()[-1]["state_hash"])
        self.assertTrue(verdict.decision_id)

    def test_scene_item_inspection_is_governed_and_rejects_wrong_district(self):
        state = build_demo_state()
        verdict = apply_action(
            state,
            "inspect_scene_item",
            {"item_id": "forum_design", "district": "forum"},
            "player",
            trace_id="tr_scene_item",
            model_profile="local-workstation",
        )
        self.assertTrue(verdict.accepted)
        self.assertIn("scene_item:forum_design=inspected", verdict.effects)
        self.assertEqual(state.events()[-1]["trace_id"], "tr_scene_item")
        self.assertTrue(verdict.evidence_ids)

        rejected = apply_action(
            state,
            "inspect_scene_item",
            {"item_id": "forum_design", "district": "garden"},
            "player",
            trace_id="tr_scene_item_bad",
        )
        self.assertFalse(rejected.accepted)
        self.assertEqual(rejected.code, "precondition_failed")


class TestMemoryProvenance(unittest.TestCase):
    def test_provenance_and_expiry(self):
        with tempfile.TemporaryDirectory() as directory:
            ledger = MemoryLedger("张三", "player", Path(directory) / "ledger.json")
            record = ledger.add(
                "任务已完成",
                source="event.world",
                source_ref="world_000001",
                trace_id="tr_memory",
                valid_until="2000-01-01T00:00:00+00:00",
            )
            self.assertEqual(record.source_ref, "world_000001")
            self.assertEqual(record.trace_id, "tr_memory")
            self.assertEqual(ledger.render_context(), "")
            saved = json.loads((Path(directory) / "ledger.json").read_text(encoding="utf-8"))
            self.assertEqual(saved["records"][0]["source_ref"], "world_000001")


if __name__ == "__main__":
    unittest.main(verbosity=2)
