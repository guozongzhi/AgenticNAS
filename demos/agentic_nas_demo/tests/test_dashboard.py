import json
from pathlib import Path
import tempfile
import unittest

from agentic_nas_demo.dashboard import dashboard_snapshot
from agentic_nas_demo.pareto import Evaluation
from agentic_nas_demo.search import AgentAFacts, SteppableHybridSession


class DashboardSnapshotTests(unittest.TestCase):
    def test_snapshot_shows_host_events_without_advancing_committed_budget(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            run_dir = Path(directory)
            session = SteppableHybridSession(run_dir)
            initial = session.init(initial_population=1, iterations=1, proposals_per_iteration=1)
            first = initial["candidates"][0]["arch_id"]
            session.record_evaluations([Evaluation(first, 0.5, 1.0, 0.2)])
            proposing = dashboard_snapshot(run_dir)
            self.assertEqual(proposing["current_iteration"], 1)
            self.assertEqual(proposing["rounds"][1]["stages"]["proposal"], "等待")
            batch = session.commit_actions([])
            second = batch["candidates"][0]["arch_id"]

            events = run_dir / "run_events.jsonl"
            start = {
                "seq": 1, "event_id": "start", "iteration": 1, "event_type": "started",
                "stage": "evaluation", "attempt_no": 1, "ts": "2026-12-02T12:00:00Z",
            }
            retry = {**start, "seq": 2, "event_id": "retry", "event_type": "retrying", "attempt_no": 2}
            events.write_text("\n".join(map(json.dumps, [start, start, retry])) + '\n{"seq":')
            active = dashboard_snapshot(run_dir)
            self.assertEqual(active["rounds"][1]["stages"]["evaluation"], "重试中")
            self.assertEqual(len(active["rounds"][1]["events"]), 2)
            self.assertEqual((active["attempted"], active["planned"], active["pending"]), (1, 2, 1))

            session.record_evaluations(
                [Evaluation(second, 0.6, 1.2, 0.3)],
                facts=AgentAFacts(iteration=1, infra_flake_retries=1),
            )
            finished = dashboard_snapshot(run_dir)
            self.assertEqual(finished["status"], "completed")
            self.assertEqual(finished["rounds"][1]["stages"]["record"], "已回填")
            self.assertEqual((finished["attempted"], finished["infra_flake_retries"]), (2, 1))
            self.assertEqual(finished["rounds"][1]["candidates"][0]["parent_id"], first)

    def test_baseline_uses_attempted_count_and_requires_matched_configuration(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            run_dir = Path(directory) / "hybrid"
            baseline_dir = Path(directory) / "native"
            SteppableHybridSession(run_dir).init(initial_population=2, iterations=0)
            native = SteppableHybridSession(baseline_dir)
            batch = native.init(initial_population=2, iterations=0, llm_ratio=0.0)
            first, second = [candidate["arch_id"] for candidate in batch["candidates"]]
            native.record_evaluations([Evaluation(first, 0.5, 1.0, 0.2)], failed={second: "oom"})
            self.assertEqual(dashboard_snapshot(run_dir, baseline_dir)["baseline"][0]["attempted"], 2)
            SteppableHybridSession(run_dir).init(seed=11, initial_population=2, iterations=0)
            with self.assertRaisesRegex(ValueError, "原生基线需要匹配"):
                dashboard_snapshot(run_dir, baseline_dir)
