import io
import json
from contextlib import redirect_stdout
from pathlib import Path
import tempfile
import unittest

from agentic_nas_demo.hybrid_bridge import (
    AgentAFacts,
    LLMUsageRecord,
    SteppableHybridSession,
    main as bridge_cli_main,
    run_hybrid_search,
)
from agentic_nas_demo.pareto import Evaluation, evaluate, frontier_crowding_gaps, hypervolume_2d
from agentic_nas_demo.search_space import ArchitectureSpec, BlockSpec


class HybridParetoSignalTests(unittest.TestCase):
    def test_hypervolume_2d_exact_and_dominated_invariant(self) -> None:
        p1 = Evaluation("fast", quality_proxy=0.5, params_m=0.5, latency_proxy_ms=0.2)
        p2 = Evaluation("accurate", quality_proxy=0.8, params_m=1.5, latency_proxy_ms=0.6)
        dominated = Evaluation("dom", quality_proxy=0.45, params_m=0.9, latency_proxy_ms=0.5)
        # (1.0 - 0.2) * 0.5 + (1.0 - 0.6) * (0.8 - 0.5) = 0.40 + 0.12 = 0.52
        hv_clean = hypervolume_2d([p1, p2], ref_quality=0.0, ref_latency_ms=1.0)
        hv_with_dom = hypervolume_2d([p1, dominated, p2], ref_quality=0.0, ref_latency_ms=1.0)
        self.assertEqual(hv_clean, 0.52)
        self.assertEqual(hv_with_dom, 0.52)

    def test_frontier_crowding_gaps_ranks_largest_pocket_first(self) -> None:
        points = [
            Evaluation("a", quality_proxy=0.40, params_m=0.4, latency_proxy_ms=0.10),
            Evaluation("b", quality_proxy=0.45, params_m=0.6, latency_proxy_ms=0.20),
            Evaluation("c", quality_proxy=0.85, params_m=1.8, latency_proxy_ms=0.70),
        ]
        gaps = frontier_crowding_gaps(points)
        self.assertEqual(len(gaps), 2)
        self.assertEqual(gaps[0]["left_arch_id"], "b")
        self.assertEqual(gaps[0]["right_arch_id"], "c")
        self.assertEqual(gaps[0]["hv_pocket_area"], 0.2)


class HybridBridgeTests(unittest.TestCase):
    def test_pure_classical_stateless_memory_and_hybrid_modes(self) -> None:
        seen_observations: list[dict] = []

        def mock_agent_b(obs: dict) -> dict:
            seen_observations.append(obs)
            actions = []
            for idx in range(obs["requested_action_count"]):
                parent = obs["pareto_frontier"][idx % len(obs["pareto_frontier"])]
                parent_id = parent["evaluation"]["arch_id"]
                depth = parent["architecture"]["depth"]
                new_depth = depth + 1 if depth < 10 else depth - 1
                actions.append(
                    {
                        "parent_id": parent_id,
                        "level": "block",
                        "target_index": None,
                        "field": "depth",
                        "value": new_depth,
                    }
                )
            return {"actions": actions}

        with tempfile.TemporaryDirectory() as tmp:
            classical = run_hybrid_search(
                run_dir=Path(tmp) / "classical",
                seed=11,
                initial_population=4,
                iterations=2,
                proposals_per_iteration=4,
                llm_ratio=0.0,
            )
            self.assertEqual(classical.evaluated_count, 12)

            seen_observations.clear()
            stateless = run_hybrid_search(
                run_dir=Path(tmp) / "stateless",
                agent_b=mock_agent_b,
                seed=11,
                initial_population=4,
                iterations=2,
                proposals_per_iteration=4,
                llm_ratio=1.0,
                memory_mode="stateless",
            )
            self.assertEqual(stateless.evaluated_count, 12)
            self.assertNotIn("memory", seen_observations[0])
            self.assertIn("evolution_signals", seen_observations[0])

            seen_observations.clear()
            hybrid = run_hybrid_search(
                run_dir=Path(tmp) / "hybrid",
                agent_b=mock_agent_b,
                seed=11,
                initial_population=4,
                iterations=2,
                proposals_per_iteration=6,
                llm_ratio=0.67,
                memory_mode="memory",
            )
            self.assertEqual(hybrid.evaluated_count, 16)
            self.assertEqual(seen_observations[0]["requested_action_count"], 4)
            self.assertEqual(seen_observations[0]["native_evolution_quota"], 2)
            self.assertIn("memory", seen_observations[0])
            self.assertIn("field_sensitivity", seen_observations[1]["memory"])

    def test_invalid_and_duplicate_actions_counted_and_refilled_by_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            session = SteppableHybridSession(Path(tmp) / "fallback_test")
            init_batch = session.init(
                seed=19,
                initial_population=3,
                iterations=1,
                proposals_per_iteration=4,
                llm_ratio=0.75,
                fallback_to_native=True,
            )
            session.record_evaluations(
                evaluate(ArchitectureSpec.from_dict(c["architecture"]))
                for c in init_batch["candidates"]
            )
            obs = session.export_observation()
            parent = obs["pareto_frontier"][0]
            parent_spec = ArchitectureSpec.from_dict(parent["architecture"])
            # Construct an action that collides with an already-evaluated architecture if duplicated twice
            valid_depth = 5 if parent_spec.depth != 5 else 6
            same_action = {
                "parent_id": parent_spec.arch_id,
                "level": "block",
                "target_index": None,
                "field": "depth",
                "value": valid_depth,
            }
            bad_depth_action = {
                "parent_id": parent_spec.arch_id,
                "level": "block",
                "target_index": None,
                "field": "depth",
                "value": 99,  # violates [4, 10] boundary
            }
            next_batch = session.commit_actions([same_action, same_action, bad_depth_action])
            # All 4 slots remain filled thanks to native fallback + 1 native evolution slot
            self.assertEqual(len(next_batch["candidates"]), 4)
            summary = session.record_evaluations(
                evaluate(ArchitectureSpec.from_dict(c["architecture"]))
                for c in next_batch["candidates"]
            )
            self.assertEqual(summary.invalid_actions, 1)
            self.assertEqual(summary.duplicate_actions, 1)
            self.assertEqual(summary.evaluated_count, 7)

    def test_agent_a_facts_reject_prescriptive_fields_and_isolate_infra_flakes(self) -> None:
        with self.assertRaises(ValueError):
            AgentAFacts.from_dict(
                {
                    "iteration": 1,
                    "recommended_field": "ffn_kernel_size",
                }
            )

        facts = AgentAFacts.from_dict(
            {
                "iteration": 1,
                "infra_flake_retries": 2,
                "latency_hotspots": {"abc123def456": "blocks[4..6] k=5 takes 64% latency"},
            }
        )
        self.assertEqual(facts.infra_flake_retries, 2)

    def test_dual_agent_cli_round_trip_and_separate_token_ledgers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = Path(tmp) / "cli_run"

            def run_cli(args: list[str]) -> dict:
                buf = io.StringIO()
                with redirect_stdout(buf):
                    bridge_cli_main(args)
                return json.loads(buf.getvalue())

            init_out = run_cli(
                [
                    "init",
                    "--run-dir",
                    str(run_dir),
                    "--seed",
                    "23",
                    "--initial-population",
                    "3",
                    "--iterations",
                    "1",
                    "--proposals",
                    "3",
                    "--llm-ratio",
                    "0.67",
                ]
            )
            init_evals = [
                evaluate(ArchitectureSpec.from_dict(item["architecture"])).to_dict()
                for item in init_out["candidates"]
            ]
            run_cli(
                [
                    "record",
                    "--run-dir",
                    str(run_dir),
                    "--evaluations",
                    json.dumps({"evaluations": init_evals}),
                    "--gpu-seconds",
                    "12.5",
                ]
            )

            obs_path = run_dir / "obs_01.json"
            obs = run_cli(["export-obs", "--run-dir", str(run_dir), "--out", str(obs_path)])
            self.assertTrue(obs_path.is_file())
            self.assertEqual(obs["requested_action_count"], 2)

            parent = obs["pareto_frontier"][0]
            block0 = parent["architecture"]["blocks"][0]
            next_kernel = 5 if block0["ffn_kernel_size"] != 5 else 3
            next_act = "silu" if block0["activation"] != "silu" else "gelu"
            actions_payload = {
                "actions": [
                    {
                        "parent_id": parent["evaluation"]["arch_id"],
                        "level": "op",
                        "target_index": 0,
                        "field": "ffn_kernel_size",
                        "value": next_kernel,
                    },
                    {
                        "parent_id": parent["evaluation"]["arch_id"],
                        "level": "op",
                        "target_index": 0,
                        "field": "activation",
                        "value": next_act,
                    },
                ]
            }
            agent_b_usage = LLMUsageRecord(
                iteration=1,
                role="agent_b",
                model="mock-architect-v1",
                prompt_tokens=600,
                completion_tokens=120,
            ).to_dict()
            batch_01 = run_cli(
                [
                    "commit-actions",
                    "--run-dir",
                    str(run_dir),
                    "--actions",
                    json.dumps(actions_payload),
                    "--agent-b-usage",
                    json.dumps(agent_b_usage),
                ]
            )
            self.assertEqual(len(batch_01["candidates"]), 3)

            # Simulate 2 succeeded + 1 OOM failed candidate reported by Agent A
            evals_01 = [
                evaluate(ArchitectureSpec.from_dict(item["architecture"])).to_dict()
                for item in batch_01["candidates"][:2]
            ]
            oom_id = batch_01["candidates"][2]["arch_id"]
            agent_a_usage = LLMUsageRecord(
                iteration=1,
                role="agent_a",
                model="mock-ops-lite",
                prompt_tokens=300,
                completion_tokens=50,
            ).to_dict()
            final = run_cli(
                [
                    "record",
                    "--run-dir",
                    str(run_dir),
                    "--evaluations",
                    json.dumps({"evaluations": evals_01, "failed": {oom_id: "oom"}}),
                    "--facts",
                    json.dumps(
                        {
                            "iteration": 1,
                            "oom_arch_ids": [oom_id],
                            "infra_flake_retries": 1,
                        }
                    ),
                    "--gpu-seconds",
                    "18.0",
                    "--agent-a-usage",
                    json.dumps(agent_a_usage),
                ]
            )
            self.assertEqual(final["evaluated_count"], 5)
            self.assertEqual(final["attempted_count"], 6)
            self.assertEqual(final["failed_evaluations"], 1)
            self.assertEqual(final["infra_flake_retries"], 1)
            self.assertEqual(final["gpu_seconds_total"], 30.5)
            self.assertEqual(final["agent_a_tokens_total"], 350)
            self.assertEqual(final["agent_b_tokens_total"], 720)
            self.assertTrue((run_dir / "results.tsv").is_file())
            self.assertTrue((run_dir / "search_result.json").is_file())

    def test_negative_loss_reference_point_and_example_payloads(self) -> None:
        examples_dir = Path(__file__).resolve().parents[1] / "examples"
        record_example = json.loads(
            (examples_dir / "agent_a_record_payload.json").read_text(encoding="utf-8")
        )
        obs_example = json.loads(
            (examples_dir / "hybrid_observation.json").read_text(encoding="utf-8")
        )
        schema_example = json.loads(
            (examples_dir / "agent_b_actions.schema.json").read_text(encoding="utf-8")
        )

        facts = AgentAFacts.from_dict(record_example["facts_payload"])
        usage = LLMUsageRecord.from_dict(record_example["agent_a_usage"])
        evals = [
            Evaluation.from_dict(item)
            for item in record_example["evaluations_payload"]["evaluations"]
        ]
        self.assertEqual(facts.infra_flake_retries, 1)
        self.assertEqual(usage.total_tokens, 515)
        self.assertEqual(len(evals), 2)
        self.assertIn("frontier_crowding_gaps", obs_example["evolution_signals"])
        self.assertEqual(schema_example["required"], ["actions"])

        # Verify intranet -val_loss direction conversion with negative ref_quality
        loss_evals = [
            Evaluation("low_loss_fast", quality_proxy=-2.1, params_m=1.0, latency_proxy_ms=8.0),
            Evaluation(" lower_loss_slow", quality_proxy=-1.8, params_m=2.0, latency_proxy_ms=15.0),
        ]
        hv = hypervolume_2d(loss_evals, ref_quality=-3.0, ref_latency_ms=20.0)
        # (20 - 8) * (-2.1 - (-3.0)) + (20 - 15) * (-1.8 - (-2.1)) = 12 * 0.9 + 5 * 0.3 = 12.3
        self.assertEqual(hv, 12.3)


if __name__ == "__main__":
    unittest.main()
