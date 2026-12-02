from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

from .agent import HeuristicAgent
from .pareto import Evaluation
from .search import (
    AgentAFacts,
    LLMUsageRecord,
    SteppableHybridSession,
    _write_atomic,
    run_search,
)


STEP_COMMANDS = {"init", "export-obs", "commit-actions", "record", "status"}


def _load_json_arg(raw_or_path: str) -> Any:
    stripped = raw_or_path.lstrip()
    if stripped.startswith(("{", "[")):
        return json.loads(stripped)
    try:
        candidate = Path(raw_or_path)
        if candidate.is_file():
            return json.loads(candidate.read_text(encoding="utf-8"))
    except OSError:
        pass
    return json.loads(raw_or_path)


def _run_step_cli(argv: list[str]) -> None:
    parser = argparse.ArgumentParser(
        prog="python3 -m agentic_nas_demo",
        description="Single-step Ask/Tell CLI for Agent A (Ops) + Agent B (Architect)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    init_p = sub.add_parser("init", help="Initialize population and write round_00_candidates.json")
    init_p.add_argument("--run-dir", type=Path, required=True)
    init_p.add_argument("--seed", type=int, default=7)
    init_p.add_argument("--initial-population", type=int, default=6)
    init_p.add_argument("--iterations", type=int, default=3)
    init_p.add_argument("--proposals", type=int, default=6)
    init_p.add_argument("--llm-ratio", type=float, default=0.67)
    init_p.add_argument("--no-fallback", action="store_true")
    init_p.add_argument("--memory-mode", choices=("stateless", "memory"), default="memory")
    init_p.add_argument("--ref-quality", type=float, default=0.0)
    init_p.add_argument("--ref-latency-ms", type=float, default=1.5)

    obs_p = sub.add_parser("export-obs", help="Export enriched Pareto observation for Agent B")
    obs_p.add_argument("--run-dir", type=Path, required=True)
    obs_p.add_argument("--out", type=Path, default=None)
    obs_p.add_argument(
        "--proposal-context",
        help="Optional JSON object or path with model context and selected prior knowledge for Agent B",
    )

    commit_p = sub.add_parser(
        "commit-actions",
        help="Validate Agent B actions, mix native evolution, and emit next candidate batch",
    )
    commit_p.add_argument("--run-dir", type=Path, required=True)
    commit_p.add_argument("--actions", required=True, help="JSON string or path with {'actions': [...]}")
    commit_p.add_argument("--agent-b-usage", default=None, help="Optional JSON or path for Agent B tokens")

    rec_p = sub.add_parser("record", help="Record evaluations, objective Agent A facts, and update Pareto")
    rec_p.add_argument("--run-dir", type=Path, required=True)
    rec_p.add_argument("--evaluations", required=True, help="JSON string or path with {'evaluations': [...]}")
    rec_p.add_argument("--facts", default=None, help="Optional descriptive Agent A facts JSON or path")
    rec_p.add_argument("--gpu-seconds", type=float, default=0.0)
    rec_p.add_argument("--agent-a-usage", default=None, help="Optional JSON or path for Agent A tokens")

    status_p = sub.add_parser("status", help="Print current search summary")
    status_p.add_argument("--run-dir", type=Path, required=True)

    args = parser.parse_args(argv)
    session = SteppableHybridSession(args.run_dir)

    if args.command == "init":
        out = session.init(
            seed=args.seed,
            initial_population=args.initial_population,
            iterations=args.iterations,
            proposals_per_iteration=args.proposals,
            llm_ratio=args.llm_ratio,
            fallback_to_native=not args.no_fallback,
            memory_mode=args.memory_mode,
            ref_quality=args.ref_quality,
            ref_latency_ms=args.ref_latency_ms,
        )
    elif args.command == "export-obs":
        out = session.export_observation()
        if args.proposal_context is not None:
            try:
                context = _load_json_arg(args.proposal_context)
            except (ValueError, OSError) as exc:
                obs_p.error(f"--proposal-context: {exc}")
            if not isinstance(context, dict):
                obs_p.error("--proposal-context must be a JSON object")
            out["proposal_context"] = context
        if args.out is not None:
            _write_atomic(args.out, json.dumps(out, ensure_ascii=False, indent=2))
    elif args.command == "commit-actions":
        payload = _load_json_arg(args.actions)
        usage = (
            LLMUsageRecord.from_dict(_load_json_arg(args.agent_b_usage))
            if args.agent_b_usage
            else None
        )
        out = session.commit_actions(list(payload.get("actions", [])), agent_b_usage=usage)
    elif args.command == "record":
        payload = _load_json_arg(args.evaluations)
        evals = [Evaluation.from_dict(item) for item in payload.get("evaluations", [])]
        failed = payload.get("failed")
        facts = AgentAFacts.from_dict(_load_json_arg(args.facts)) if args.facts else None
        usage = (
            LLMUsageRecord.from_dict(_load_json_arg(args.agent_a_usage))
            if args.agent_a_usage
            else None
        )
        out = session.record_evaluations(
            evals,
            failed=failed,
            facts=facts,
            gpu_seconds=args.gpu_seconds,
            agent_a_usage=usage,
        ).to_dict()
    else:
        out = session.summary().to_dict()

    print(json.dumps(out, ensure_ascii=False, indent=2))


def main(argv: list[str] | None = None) -> None:
    effective_argv = list(sys.argv[1:] if argv is None else argv)
    if effective_argv and effective_argv[0] in STEP_COMMANDS:
        _run_step_cli(effective_argv)
        return

    parser = argparse.ArgumentParser(
        prog="python3 -m agentic_nas_demo",
        description=(
            "Run provider-free evolutionary Pareto search, or pass subcommands "
            "{init,record,export-obs,commit-actions,status} for Dual-Agent Ask/Tell mode."
        ),
    )
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--initial-population", type=int, default=6)
    parser.add_argument("--iterations", type=int, default=3)
    parser.add_argument("--proposals", type=int, default=4)
    parser.add_argument(
        "--heuristic-agent",
        action="store_true",
        help="Exercise the hybrid loop with a local heuristic filling half the proposal slots",
    )
    parser.add_argument(
        "--trace-dir",
        type=Path,
        default=Path(__file__).resolve().parent / "outputs" / "demo",
    )
    args = parser.parse_args(effective_argv)

    result = run_search(
        policy=HeuristicAgent() if args.heuristic_agent else None,
        llm_ratio=0.5 if args.heuristic_agent else None,
        seed=args.seed,
        initial_population=args.initial_population,
        iterations=args.iterations,
        proposals_per_iteration=args.proposals,
        trace_dir=args.trace_dir,
    )
    print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
