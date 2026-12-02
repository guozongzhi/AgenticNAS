from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import random
import tempfile
import unittest

import torch
from torch import nn

from agentic_nas_demo.__main__ import main as cli_main
from agentic_nas_demo.agent import CallableJsonAgent
from agentic_nas_demo.model import ConvTransformerLM
from agentic_nas_demo.pareto import (
    Evaluation,
    evaluate,
    frontier_crowding_gaps,
    hypervolume_2d,
    pareto_frontier,
)
from agentic_nas_demo.search import (
    AgentAFacts,
    LLMUsageRecord,
    SteppableHybridSession,
    run_search,
)
from agentic_nas_demo.search_space import (
    ArchitectureSpec,
    BlockSpec,
    MAX_DEPTH,
    MIN_DEPTH,
    apply_action,
    random_action,
    random_spec,
)


class ModelTests(unittest.TestCase):
    def test_forward_and_no_linear_layers(self) -> None:
        block = BlockSpec(num_heads=4, ffn_ratio=2, ffn_kernel_size=3, activation="gelu")
        spec = ArchitectureSpec(embed_dim=64, blocks=(block,) * MIN_DEPTH, max_seq_len=16)
        model = ConvTransformerLM(spec)
        tokens = torch.randint(0, spec.vocab_size, (2, 12))
        self.assertEqual(model(tokens).shape, (2, 12, spec.vocab_size))
        self.assertFalse(any(isinstance(module, nn.Linear) for module in model.modules()))


class SearchSpaceTests(unittest.TestCase):
    def test_random_specs_and_actions_stay_valid(self) -> None:
        rng = random.Random(3)
        for _ in range(20):
            spec = random_spec(rng)
            self.assertTrue(MIN_DEPTH <= spec.depth <= MAX_DEPTH)
            child = apply_action(spec, random_action(spec, rng))
            child.validate()
            self.assertNotEqual(spec.arch_id, child.arch_id)

    def test_depth_boundaries_and_json_round_trip(self) -> None:
        block = BlockSpec(num_heads=4, ffn_ratio=2, ffn_kernel_size=3, activation="gelu")
        min_spec = ArchitectureSpec(embed_dim=64, blocks=(block,) * MIN_DEPTH)
        max_spec = ArchitectureSpec(embed_dim=64, blocks=(block,) * MAX_DEPTH)
        min_spec.validate()
        max_spec.validate()
        with self.assertRaises(ValueError):
            ArchitectureSpec(embed_dim=64, blocks=(block,) * (MIN_DEPTH - 1)).validate()
        with self.assertRaises(ValueError):
            ArchitectureSpec(embed_dim=64, blocks=(block,) * (MAX_DEPTH + 1)).validate()

        spec = random_spec(random.Random(11))
        restored = ArchitectureSpec.from_dict(json.loads(json.dumps(spec.to_dict())))
        self.assertEqual(spec, restored)
        self.assertEqual(spec.arch_id, restored.arch_id)


class ParetoTests(unittest.TestCase):
    def test_frontier_removes_dominated_candidate(self) -> None:
        evaluations = [
            Evaluation("a", quality_proxy=0.8, params_m=1.0, latency_proxy_ms=1.0),
            Evaluation("b", quality_proxy=0.7, params_m=1.2, latency_proxy_ms=1.1),
            Evaluation("c", quality_proxy=0.9, params_m=2.0, latency_proxy_ms=1.5),
        ]
        self.assertEqual([item.arch_id for item in pareto_frontier(evaluations)], ["a", "c"])

    def test_hypervolume_2d_exact_and_dominated_invariant(self) -> None:
        p1 = Evaluation("fast", quality_proxy=0.5, params_m=0.5, latency_proxy_ms=0.2)
        p2 = Evaluation("accurate", quality_proxy=0.8, params_m=1.5, latency_proxy_ms=0.6)
        dominated = Evaluation("dom", quality_proxy=0.45, params_m=0.9, latency_proxy_ms=0.5)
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


class SearchAndHybridBridgeTests(unittest.TestCase):
    def test_search_writes_replayable_trace(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            result = run_search(
                seed=5,
                initial_population=3,
                iterations=1,
                proposals_per_iteration=2,
                trace_dir=directory,
            )
            self.assertEqual(result.evaluated_count, 5)
            self.assertTrue(result.frontier_ids)
            self.assertTrue(Path(directory, "iteration_01_observation.json").exists())
            self.assertTrue(Path(directory, "iteration_01_actions.json").exists())
            self.assertTrue(Path(directory, "results.tsv").exists())
            self.assertTrue(Path(directory, "search_result.json").exists())

    def test_callable_json_agent_uses_the_same_search_contract(self) -> None:
        def completion(request: dict) -> str:
            self.assertIn("memory", request)
            self.assertIn("evolution_signals", request)
            self.assertEqual(request["native_evolution_quota"], 0)
            self.assertEqual(request["allowed_action_schema"]["action"]["allowed_values"]["ffn_ratio"], [2, 3, 4])
            parent = request["pareto_frontier"][0]
            block = parent["architecture"]["blocks"][0]
            new_ratio = 3 if block["ffn_ratio"] != 3 else 4
            return json.dumps(
                {
                    "actions": [
                        {
                            "parent_id": parent["evaluation"]["arch_id"],
                            "level": "cell",
                            "target_index": 0,
                            "field": "ffn_ratio",
                            "value": new_ratio,
                        }
                    ]
                }
            )

        result = run_search(
            policy=CallableJsonAgent(completion),
            seed=13,
            initial_population=3,
            iterations=1,
            proposals_per_iteration=1,
        )
        self.assertEqual(result.evaluated_count, 4)
        self.assertEqual(result.rejected_actions, 0)

    def test_heuristic_hybrid_cli_completes_multiple_rounds(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            run_dir = Path(directory)
            with redirect_stdout(io.StringIO()) as output:
                cli_main(["--heuristic-agent", "--iterations", "2", "--trace-dir", directory])

            result = json.loads(output.getvalue())
            state = json.loads((run_dir / "state.json").read_text())
            sources = {item["source"] for item in state["lineage"]}
            self.assertEqual(state["status"], "completed")
            self.assertEqual(result["attempted_count"], 14)
            self.assertEqual(len(result["hv_trajectory"]), 3)
            self.assertTrue({"agent_b", "native_evolution"} <= sources)

    def test_commit_rejects_non_frontier_and_new_batch_parents(self) -> None:
        session = SteppableHybridSession()
        batch = session.init(initial_population=2, iterations=1, proposals_per_iteration=4)
        parent, dominated = [
            ArchitectureSpec.from_dict(candidate["architecture"]) for candidate in batch["candidates"]
        ]
        session.record_evaluations([
            Evaluation(parent.arch_id, 1.0, 1.0, 0.5),
            Evaluation(dominated.arch_id, 0.5, 2.0, 1.0),
        ])
        rng = random.Random(4)
        action = random_action(parent, rng)
        child = apply_action(parent, action)
        with self.assertRaisesRegex(ValueError, "proposal iteration"):
            session.commit_actions(
                [action.to_dict()], agent_b_usage=LLMUsageRecord(0, "agent_b", "mock", 1, 1)
            )
        next_batch = session.commit_actions([
            action.to_dict(),
            random_action(child, rng).to_dict(),
            random_action(dominated, rng).to_dict(),
        ])
        self.assertEqual(len(next_batch["candidates"]), 4)
        self.assertEqual(session.summary().invalid_actions, 2)

    def test_record_rejects_outcomes_outside_current_batch(self) -> None:
        session = SteppableHybridSession()
        initial = session.init(initial_population=1, iterations=1, proposals_per_iteration=1)
        old = evaluate(ArchitectureSpec.from_dict(initial["candidates"][0]["architecture"]))
        session.record_evaluations([old])
        batch = session.commit_actions([])
        current = evaluate(ArchitectureSpec.from_dict(batch["candidates"][0]["architecture"]))
        for evaluations, failed in (
            ([current, old], None),
            ([current, current], None),
            ([current], {"untracked": "oom"}),
            ([], {current.arch_id: "infra_flake"}),
        ):
            with self.subTest(evaluations=evaluations, failed=failed):
                with self.assertRaises(ValueError):
                    session.record_evaluations(evaluations, failed=failed)
                self.assertEqual(session.summary().attempted_count, 1)

        bad_metrics = Evaluation(current.arch_id, float("nan"), 1.0, 0.1)
        with self.assertRaisesRegex(ValueError, "Non-finite evaluation"):
            session.record_evaluations([bad_metrics])
        with self.assertRaisesRegex(ValueError, "evaluation iteration"):
            session.record_evaluations([current], facts=AgentAFacts(iteration=0))
        with self.assertRaisesRegex(ValueError, "evaluation iteration"):
            session.record_evaluations(
                [current], agent_a_usage=LLMUsageRecord(0, "agent_a", "mock", 1, 1)
            )
        self.assertEqual(session.record_evaluations([current]).attempted_count, 2)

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

        classical = run_search(
            seed=11,
            initial_population=4,
            iterations=2,
            proposals_per_iteration=4,
            llm_ratio=0.0,
        )
        self.assertEqual(classical.evaluated_count, 12)

        seen_observations.clear()
        stateless = run_search(
            policy=mock_agent_b,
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
        hybrid = run_search(
            policy=mock_agent_b,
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
        session = SteppableHybridSession()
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
        parent_spec = ArchitectureSpec.from_dict(obs["pareto_frontier"][0]["architecture"])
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
            "value": 99,
        }
        next_batch = session.commit_actions([same_action, same_action, bad_depth_action])
        self.assertEqual(len(next_batch["candidates"]), 4)
        summary = session.record_evaluations(
            evaluate(ArchitectureSpec.from_dict(c["architecture"]))
            for c in next_batch["candidates"]
        )
        self.assertEqual(summary.invalid_actions, 1)
        self.assertEqual(summary.duplicate_actions, 1)
        self.assertEqual(summary.rejected_actions, 2)
        self.assertEqual(summary.evaluated_count, 7)

    def test_agent_a_facts_reject_prescriptive_fields_and_isolate_infra_flakes(self) -> None:
        with self.assertRaises(ValueError):
            AgentAFacts.from_dict({"iteration": 1, "recommended_field": "ffn_kernel_size"})

        facts = AgentAFacts.from_dict(
            {
                "iteration": 1,
                "infra_flake_retries": 2,
                "latency_hotspots": {"abc123def456": "blocks[4..6] k=5 takes 64% latency"},
            }
        )
        self.assertEqual(facts.infra_flake_retries, 2)

    def test_dual_agent_cli_round_trip_and_example_payloads(self) -> None:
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
        self.assertEqual(AgentAFacts.from_dict(record_example["facts_payload"]).infra_flake_retries, 1)
        self.assertEqual(LLMUsageRecord.from_dict(record_example["agent_a_usage"]).total_tokens, 515)
        self.assertIn("frontier_crowding_gaps", obs_example["evolution_signals"])
        self.assertEqual(schema_example["required"], ["actions"])

        loss_evals = [
            Evaluation("low_loss_fast", quality_proxy=-2.1, params_m=1.0, latency_proxy_ms=8.0),
            Evaluation("lower_loss_slow", quality_proxy=-1.8, params_m=2.0, latency_proxy_ms=15.0),
        ]
        self.assertEqual(hypervolume_2d(loss_evals, ref_quality=-3.0, ref_latency_ms=20.0), 12.3)

        with tempfile.TemporaryDirectory() as tmp:
            run_dir = Path(tmp) / "cli_run"

            def run_cli(args: list[str]) -> dict:
                buf = io.StringIO()
                with redirect_stdout(buf):
                    cli_main(args)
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
            obs = run_cli(["export-obs", "--run-dir", str(run_dir)])
            self.assertNotIn("proposal_context", obs)
            state_before = (run_dir / "state.json").read_bytes()
            context_path = Path(tmp) / "proposal_context.json"
            context = {
                "model_context": "Conv1d inference under a tight latency budget.",
                "priors": [{
                    "id": "kernel-cost",
                    "source": "design-note.md#device-profiling",
                    "hypothesis": "Smaller FFN kernels may lower latency.",
                    "applicability": "Use only where the parent has a larger kernel.",
                }],
            }
            context_path.write_text(json.dumps(context), encoding="utf-8")
            observation_path = run_dir / "obs_01.json"
            enriched = run_cli([
                "export-obs", "--run-dir", str(run_dir),
                "--proposal-context", str(context_path), "--out", str(observation_path),
            ])
            self.assertEqual(enriched, {**obs, "proposal_context": context})
            self.assertEqual(json.loads(observation_path.read_text(encoding="utf-8")), enriched)
            self.assertEqual((run_dir / "state.json").read_bytes(), state_before)
            parent = obs["pareto_frontier"][0]
            block0 = parent["architecture"]["blocks"][0]
            actions_payload = {
                "actions": [
                    {
                        "parent_id": parent["evaluation"]["arch_id"],
                        "level": "op",
                        "target_index": 0,
                        "field": "ffn_kernel_size",
                        "value": 5 if block0["ffn_kernel_size"] != 5 else 3,
                    },
                    {
                        "parent_id": parent["evaluation"]["arch_id"],
                        "level": "op",
                        "target_index": 0,
                        "field": "activation",
                        "value": "silu" if block0["activation"] != "silu" else "gelu",
                    },
                ]
            }
            batch_01 = run_cli(
                [
                    "commit-actions",
                    "--run-dir",
                    str(run_dir),
                    "--actions",
                    json.dumps(actions_payload),
                    "--agent-b-usage",
                    json.dumps(
                        LLMUsageRecord(1, "agent_b", "mock-arch", 600, 120).to_dict()
                    ),
                ]
            )
            evals_01 = [
                evaluate(ArchitectureSpec.from_dict(item["architecture"])).to_dict()
                for item in batch_01["candidates"][:2]
            ]
            oom_id = batch_01["candidates"][2]["arch_id"]
            final = run_cli(
                [
                    "record",
                    "--run-dir",
                    str(run_dir),
                    "--evaluations",
                    json.dumps({"evaluations": evals_01, "failed": {oom_id: "oom"}}),
                    "--facts",
                    json.dumps({"iteration": 1, "oom_arch_ids": [oom_id], "infra_flake_retries": 1}),
                    "--gpu-seconds",
                    "18.0",
                    "--agent-a-usage",
                    json.dumps(LLMUsageRecord(1, "agent_a", "mock-ops", 300, 50).to_dict()),
                ]
            )
            self.assertEqual(final["evaluated_count"], 5)
            self.assertEqual(final["attempted_count"], 6)
            self.assertEqual(final["agent_a_tokens_total"], 350)
            self.assertEqual(final["agent_b_tokens_total"], 720)


if __name__ == "__main__":
    unittest.main()
