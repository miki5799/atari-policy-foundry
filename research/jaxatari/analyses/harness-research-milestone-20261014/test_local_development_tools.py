"""Local synthetic tests for replay, deterministic cache and capability reuse."""
import json
from pathlib import Path
import tempfile
import unittest

import capability_library
import deterministic_cache
import replay_diagnosis


class FakeEnvironment:
    total_steps = 0
    def reset(self, seed, max_decisions):
        self.target = seed % 2
        self.observation = {"target": self.target}
        self.maximum = max_decisions
        self.steps = 0
        self.done = False
        return self.observation
    def step(self, action):
        type(self).total_steps += 1
        self.steps += 1
        self.done = self.steps >= self.maximum
        return {"observation": self.observation, "reward": float(action == self.target),
                "native_frames": 4, "terminated": False, "truncated": self.done,
                "termination_reason": "decision_guard" if self.done else None}
    def close(self): pass


class AdaptiveToyPolicy:
    def reset(self): pass
    def act(self, obs): return obs["target"]
    def close(self): pass


def toy_replay_factory(source):
    # Authored toy source only in this local synthetic test; real execution uses
    # the original frozen native sandboxed PolicyProcess for both modes.
    namespace = {}
    exec(source, namespace)
    class Replay(namespace["Policy"]):
        def close(self): pass
    return Replay


def cache_inputs():
    request = {"game": "kangaroo", "policy_sha256": "1"*64, "source_commit": "2"*40,
               "runtime_manifest_sha256": "3"*64, "evaluator_sha256": "4"*64,
               "observation_projection_sha256": "5"*64,
               "action_contract": {"action_repeat": 4, "sticky_probability": 0, "startup_noop_frames": 0,
                                   "action_map_sha256": "6"*64},
               "native_frame_horizon": 40, "max_decisions": 10, "operational_timeout_seconds": 60,
               "termination_contract": "bounded-natural-or-frame-horizon-v1", "requested_seed": 0,
               "effective_start_identity": "effective-fixed-start-root-proof", "access_partition": "exploration",
               "variant_id": "control", "run_id": "run-control", "fold_or_panel_claimed_before_lookup": True}
    proof = {"status": "qualified", "proof_kind": "effective-native-start-and-all-randomness-equivalence",
             **{k: request[k] for k in ("game", "source_commit", "runtime_manifest_sha256", "effective_start_identity", "policy_sha256")},
             "qualified_seed_labels": [0, 1], "policy_determinism_assured": True,
             "proof_record_sha256": "a"*64, "policy_assurance_record_sha256": "b"*64}
    result = {"technical_status": "completed", "episode_end": "decision_guard", "bounded_return": 100,
              "native_frames": 40, "decisions": 10, "source_episode_record_sha256": "c"*64, "public_trace_sha256": "d"*64}
    return request, proof, result


class LocalDevelopmentToolsTest(unittest.TestCase):
    def test_replay_is_frozen_before_any_novel_start(self):
        FakeEnvironment.total_steps = 0
        frozen = []
        binding = {"max_native_frames": 144, "policy_sha256": "1"*64, "reference_seed": 0,
                   "test_seeds": [0, 1, 2, 3], "max_decisions": 4, "action_repeat": 4, "padding_action": 0,
                   "mode_order_by_test": [["policy", "replay"], ["replay", "policy"],
                                          ["policy", "replay"], ["replay", "policy"]]}
        def freeze(value):
            self.assertEqual(FakeEnvironment.total_steps, 4)
            frozen.append(value)
        result = replay_diagnosis.collect_diagnosis(FakeEnvironment, AdaptiveToyPolicy,
                                                    toy_replay_factory, binding, freeze)
        self.assertEqual(len(frozen), 1)
        self.assertEqual(result["native_frames_used"], 144)
        self.assertTrue(result["pairs"][0]["public_traces_equal"])
        self.assertEqual(result["pairs"][1]["return_difference"], 4)

    def test_replay_frame_cap_prevents_next_step(self):
        FakeEnvironment.total_steps = 0
        with self.assertRaises(ValueError):
            replay_diagnosis.collect_episode(FakeEnvironment, AdaptiveToyPolicy, 0, "policy", 4, 4,
                                             {"used": 0, "maximum": 4})
        self.assertEqual(FakeEnvironment.total_steps, 1)

    def test_replay_refuses_unqualified_start_variation(self):
        with self.assertRaises(ValueError):
            replay_diagnosis.validate_binding({"status": "frozen", "execution_authorized": True,
                                              "seed_variation_status": "identical-in-finite-scope"}, {})

    def test_cache_canonicalizes_only_proven_seed_labels(self):
        request, proof, result = cache_inputs()
        with tempfile.TemporaryDirectory() as d:
            cache = deterministic_cache.DeterministicEpisodeCache(d, charge_mode="actual-frames")
            cache.put(request, proof, result)
            equivalent = {**request, "requested_seed": 1}
            hit = cache.lookup(equivalent, proof)
            self.assertEqual(hit["executed_native_frames_this_call"], 0)
            self.assertEqual(hit["source_actor"]["seed"], 0)
            with self.assertRaises(ValueError): cache.lookup({**request, "requested_seed": 2}, proof)

    def test_cache_identity_separates_policy_runtime_horizon_action_and_partition(self):
        request, proof, _ = cache_inputs()
        original, _ = deterministic_cache.cache_identity(request, proof)
        for field, value in (("evaluator_sha256", "9"*64), ("access_partition", "private-final"),
                             ("variant_id", "journal"), ("run_id", "second-run")):
            other, _ = deterministic_cache.cache_identity({**request, field: value}, proof)
            self.assertNotEqual(original, other)
        for field, value in (("policy_sha256", "9"*64), ("runtime_manifest_sha256", "9"*64)):
            with self.assertRaises(ValueError): deterministic_cache.cache_identity({**request, field: value}, proof)
        action = {**request["action_contract"], "action_map_sha256": "9"*64}
        self.assertNotEqual(original, deterministic_cache.cache_identity({**request, "action_contract": action}, proof)[0])
        longer = {**request, "native_frame_horizon": 80, "max_decisions": 20}
        self.assertNotEqual(original, deterministic_cache.cache_identity(longer, proof)[0])

    def test_cache_finite_public_equality_or_unclaimed_fold_is_insufficient(self):
        request, proof, _ = cache_inputs()
        with self.assertRaises(ValueError):
            deterministic_cache.cache_identity(request, {**proof, "proof_kind": "finite-public-traces-identical"})
        with self.assertRaises(ValueError):
            deterministic_cache.cache_identity({**request, "fold_or_panel_claimed_before_lookup": False}, proof)

    def test_cache_shared_panel_reuse_requires_predeclared_owners(self):
        request, proof, result = cache_inputs()
        shared = {"id": "pair-panel", "declared_before_execution": True, "root_reservation_record_sha256": "e"*64,
                  "participant_run_ids": ["run-control", "run-journal"], "participant_variants": ["control", "journal"],
                  "seeds": [0, 1], "access_partition": "private-final"}
        first = {**request, "access_partition": "private-final", "shared_panel": shared}
        second = {**first, "run_id": "run-journal", "variant_id": "journal", "requested_seed": 1}
        with tempfile.TemporaryDirectory() as d:
            cache = deterministic_cache.DeterministicEpisodeCache(d, charge_mode="actual-frames")
            cache.put(first, proof, result)
            self.assertIsNotNone(cache.lookup(second, proof))
            self.assertIsNone(cache.lookup({**second, "shared_panel": None}, proof))
            with self.assertRaises(ValueError): cache.lookup({**second, "run_id": "unreserved-third"}, proof)

    def test_cache_virtual_charge_and_corruption_are_visible(self):
        request, proof, result = cache_inputs()
        with tempfile.TemporaryDirectory() as d:
            cache = deterministic_cache.DeterministicEpisodeCache(d, charge_mode="equivalent-frame-charge")
            key = cache.put(request, proof, result)
            self.assertEqual(cache.lookup(request, proof)["charged_native_frames_this_call"], 40)
            with self.assertRaises(ValueError): cache.lookup({**request, "remaining_frame_budget": 39}, proof)
            path = Path(d) / (key + ".json")
            data = json.loads(path.read_text())
            data["result"]["bounded_return"] = 999
            path.write_text(json.dumps(data))
            with self.assertRaises(ValueError): cache.lookup(request, proof)

    def test_cache_does_not_store_operational_failure(self):
        request, proof, result = cache_inputs()
        with tempfile.TemporaryDirectory() as d:
            cache = deterministic_cache.DeterministicEpisodeCache(d, charge_mode="actual-frames")
            with self.assertRaises(ValueError): cache.put(request, proof, {**result, "technical_status": "failed"})

    def test_cache_rejects_invalid_budget_and_incomplete_guard(self):
        request, proof, result = cache_inputs()
        for field, invalid in (("max_decisions", True), ("max_decisions", -1), ("native_frame_horizon", 0),
                               ("operational_timeout_seconds", float("inf")), ("operational_timeout_seconds", True),
                               ("remaining_frame_budget", -1)):
            with self.subTest(field=field, invalid=invalid):
                with self.assertRaises(ValueError): deterministic_cache.cache_identity({**request, field: invalid}, proof)
        with tempfile.TemporaryDirectory() as d:
            cache = deterministic_cache.DeterministicEpisodeCache(d, charge_mode="actual-frames")
            for invalid in ({**result, "native_frames": 4, "decisions": 1},
                            {**result, "source_episode_record_sha256": "not-a-sha"},
                            {**result, "public_trace_sha256": True}):
                with self.assertRaises(ValueError): cache.put(request, proof, invalid)
            self.assertEqual(list(Path(d).iterdir()), [])

    def test_own_empty_registry_packs_and_reuses_a_bounded_driver(self):
        source = "class Policy:\n def act(self, observation): return 1\n"
        with tempfile.TemporaryDirectory() as d:
            registry = capability_library.CapabilityRegistry(Path(d)/"skills", "own-run", require_empty=True)
            version = registry.register("own_driver", source, max_decisions=2, evidence_record_ids=["own-public-case-1"])
            packed, metadata = registry.compose([version, version], fallback_action=0)
            namespace = {}
            exec(packed, namespace)
            controller = namespace["Policy"]()
            self.assertEqual([controller.act({}) for _ in range(5)], [1, 1, 1, 1, 0])
            self.assertEqual(len(controller.transitions), 2)
            self.assertEqual(metadata["owner_run_id"], "own-run")
            with self.assertRaises(ValueError): capability_library.CapabilityRegistry(Path(d)/"skills", "different-run")
            with self.assertRaises(ValueError): capability_library.CapabilityRegistry(Path(d)/"skills", "own-run", require_empty=True)

    def test_capability_postcondition_and_source_integrity(self):
        source = "class Policy:\n def finished(self, observation): return observation.get('done', False)\n def act(self, observation): return 2\n"
        with tempfile.TemporaryDirectory() as d:
            registry = capability_library.CapabilityRegistry(d, "own-run")
            version = registry.register("phase", source, max_decisions=5, evidence_record_ids=["own-case"])
            packed, _ = registry.compose([version])
            namespace = {}
            exec(packed, namespace)
            policy = namespace["Policy"]()
            self.assertEqual(policy.act({"done": False}), 2)
            self.assertEqual(policy.act({"done": True}), 0)
            record = registry.manifest["capabilities"][0]
            (Path(d)/record["source_file"]).write_text(source + "\n# changed\n")
            with self.assertRaises(ValueError): registry.compose([version])


if __name__ == "__main__": unittest.main()
