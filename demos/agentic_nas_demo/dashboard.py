"""Serve an AgenticNAS run directory through a local, read-only dashboard."""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from typing import Any

from .pareto import Evaluation, pareto_frontier


DASHBOARD_HTML = Path(__file__).with_name("dashboard.html")
STAGES = ("proposal", "validation", "evaluation", "record")
EVENT_FIELDS = ("seq", "ts", "stage", "event_type", "arch_id", "attempt_no", "error_code")


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _run_events(path: Path) -> dict[int, list[dict[str, Any]]]:
    try:
        contents = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return {}
    events: dict[int, list[dict[str, Any]]] = {}
    seen: set[str] = set()
    # The last line may be in flight while the evaluation host appends it.
    for line in contents.split("\n")[:-1]:
        if not line.strip():
            continue
        event = json.loads(line)
        event_id = event["event_id"]
        if event_id in seen:
            continue
        seen.add(event_id)
        events.setdefault(event["iteration"], []).append(
            {key: event[key] for key in EVENT_FIELDS if key in event}
        )
    for entries in events.values():
        entries.sort(key=lambda event: event["seq"])
    return events


def _legacy_retry_events(run_dir: Path, iteration: int) -> list[dict[str, Any]]:
    path = run_dir / f"agent_a_{iteration:02d}_events.jsonl"
    try:
        lines = path.read_text(encoding="utf-8").split("\n")[:-1]
    except FileNotFoundError:
        return []
    receipts = []
    for line in lines:
        if not line.strip():
            continue
        event = json.loads(line)
        item = event.get("item", {})
        if event["type"] != "item.completed" or item.get("type") != "command_execution":
            continue
        output = item.get("aggregated_output", "").strip().splitlines()
        try:
            receipt = json.loads(output[-1]) if output else {}
        except json.JSONDecodeError:
            continue
        if receipt.get("status") not in ("ok", "infra_flake") or receipt.get("iteration") != iteration:
            continue
        receipts.append({
            "stage": "evaluation", "event_type": receipt["status"],
            "attempt_no": len(receipts) + 1, "simulated": receipt.get("simulated", False),
        })
    return receipts


def _stages(
    iteration: int, recorded: bool, candidates: list[dict[str, Any]], events: list[dict[str, Any]],
) -> dict[str, str]:
    stages = dict.fromkeys(STAGES, "等待")
    if iteration == 0:
        stages.update(proposal="初始种群", validation="初始种群")
    elif candidates or recorded:
        stages.update(proposal="已完成", validation="已完成")
    if recorded:
        stages.update(evaluation="已完成", record="已回填")
        return stages

    stage_labels = {
        "queued": "排队中", "started": "进行中", "retrying": "重试中",
        "infra_flake": "等待重试", "failed": "失败", "response_received": "已返回",
        "succeeded": "已完成", "ok": "已返回", "committed": "已提交",
    }
    for event in events:
        stage = event["stage"]
        if stage in stages and event["event_type"] in stage_labels:
            stages[stage] = stage_labels[event["event_type"]]
    if candidates:
        if stages["evaluation"] == "等待":
            stages["evaluation"] = "等待回执"
        if stages["evaluation"] in ("已返回", "已完成") and stages["record"] == "等待":
            stages["record"] = "等待 A 核对"
    return stages


def dashboard_snapshot(run_dir: Path, baseline_dir: Path | None = None) -> dict[str, Any]:
    state = _read_json(run_dir / "state.json")
    config_keys = (
        "seed", "initial_population", "max_iterations", "proposals_per_iteration",
        "ref_latency_ms",
    )
    config = {key: state[key] for key in config_keys}
    config["ref_quality"] = state.get("ref_quality", 0.0)
    planned = config["initial_population"] + config["max_iterations"] * config["proposals_per_iteration"]
    evaluations = state["evaluations"]
    frontier = {point.arch_id for point in pareto_frontier(map(Evaluation.from_dict, evaluations.values()))}
    events = _run_events(run_dir / "run_events.jsonl")
    latest_round = state["current_iteration"] + (state["status"] == "awaiting_proposals")
    facts = {item["iteration"]: item for item in state["facts_history"]}
    candidates_by_round: dict[int, list[dict[str, Any]]] = {}
    for item in state["lineage"]:
        arch_id = item["arch_id"]
        candidates_by_round.setdefault(item["iteration"], []).append({
            **item,
            "evaluation": evaluations.get(arch_id),
            "parent_evaluation": evaluations.get(item.get("parent_id")),
            "frontier": arch_id in frontier,
            "depth": state["architectures"][arch_id]["depth"],
        })

    rounds = []
    total_attempts = 0
    for iteration in range(latest_round + 1):
        candidates = candidates_by_round.get(iteration, [])
        total_attempts += sum(item["status"] != "pending" for item in candidates)
        round_events = events.get(iteration, [])
        if not round_events:
            round_events = _legacy_retry_events(run_dir, iteration)
        usage = [item for item in state["llm_usage"] if item["iteration"] == iteration]
        recorded = iteration < len(state["hv_trajectory"])
        rounds.append({
            "iteration": iteration, "candidates": candidates, "events": round_events,
            "stages": _stages(iteration, recorded, candidates, round_events),
            "usage": usage, "attempted": total_attempts,
            "retries": facts.get(iteration, {}).get("infra_flake_retries"),
            "hypervolume": state["hv_trajectory"][iteration] if recorded else None,
        })

    baseline = None
    if baseline_dir is not None:
        other = _read_json(baseline_dir / "state.json")
        if all(other.get(key, 0.0) == value for key, value in config.items()) and other["llm_ratio"] == 0:
            count_by_round = Counter(item["iteration"] for item in other["lineage"] if item["status"] != "pending")
            baseline = [
                {"attempted": sum(count_by_round.get(previous, 0) for previous in range(index + 1)),
                 "hypervolume": hv}
                for index, hv in enumerate(other["hv_trajectory"])
            ]
        else:
            raise ValueError("原生基线需要匹配种子、候选预算和超体积参考点。")
    return {
        "run_id": run_dir.name, "status": state["status"], "config": config,
        "rounds": rounds, "current_iteration": latest_round, "planned": planned,
        "attempted": total_attempts, "pending": len(state["pending_arch_ids"]),
        "infra_flake_retries": state["infra_flake_retries"],
        "gpu_seconds": state["gpu_seconds_total"] if state["hv_trajectory"] else None,
        "baseline": baseline, "refreshed_at": datetime.now(timezone.utc).isoformat(),
        "last_event_at": max((event["ts"] for batch in events.values() for event in batch if "ts" in event), default=None),
    }


def serve_dashboard(run_dir: Path, baseline_dir: Path | None, port: int) -> None:
    dashboard_snapshot(run_dir, baseline_dir)
    html = DASHBOARD_HTML.read_bytes()

    class DashboardHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            if self.path == "/":
                self._respond(200, "text/html; charset=utf-8", html)
            elif self.path == "/api/run":
                try:
                    snapshot = dashboard_snapshot(run_dir, baseline_dir)
                    body = json.dumps(snapshot, allow_nan=False).encode()
                except (OSError, ValueError, KeyError, TypeError):
                    self._respond(503, "application/json", b'{"error":"snapshot unavailable"}')
                    return
                self._respond(200, "application/json", body)
            else:
                self.send_error(404)

        def _respond(self, status: int, content_type: str, body: bytes) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: Any) -> None:
            return

    with ThreadingHTTPServer(("127.0.0.1", port), DashboardHandler) as server:
        print(f"http://127.0.0.1:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


def main() -> None:
    parser = argparse.ArgumentParser(description="Serve a local, read-only AgenticNAS dashboard")
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--baseline-dir", type=Path)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    serve_dashboard(args.run_dir, args.baseline_dir, args.port)


if __name__ == "__main__":
    main()
