"""Unified Archai-style evolutionary Pareto search and single-step Hybrid Ask/Tell session."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
from math import isfinite
import os
from pathlib import Path
import random
from typing import Any, Callable, Iterable, Literal

from .agent import ACTION_SCHEMA, AgentObservation, AgentPolicy, CandidateSummary
from .pareto import (
    Evaluation,
    evaluate,
    frontier_crowding_gaps,
    hypervolume_2d,
    pareto_frontier,
)
from .search_space import ArchitectureSpec, MutationAction, apply_action, random_action, random_spec


MemoryMode = Literal["stateless", "memory"]
FORBIDDEN_FACT_KEYS = frozenset(
    {"actions", "proposals", "recommended_action", "recommended_field", "suggested_changes"}
)
FAILURE_KINDS = frozenset({"oom", "nan_divergence", "timeout"})


@dataclass(frozen=True)
class AgentAFacts:
    """Objective descriptive telemetry from Agent A (never prescriptive actions)."""

    iteration: int
    oom_arch_ids: tuple[str, ...] = ()
    diverged_arch_ids: tuple[str, ...] = ()
    infra_flake_retries: int = 0
    latency_hotspots: dict[str, str] = field(default_factory=dict)
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "iteration": self.iteration,
            "oom_arch_ids": list(self.oom_arch_ids),
            "diverged_arch_ids": list(self.diverged_arch_ids),
            "infra_flake_retries": self.infra_flake_retries,
            "latency_hotspots": dict(self.latency_hotspots),
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> AgentAFacts:
        illegal = sorted(FORBIDDEN_FACT_KEYS.intersection(data.keys()))
        if illegal:
            raise ValueError(
                f"Agent A facts must be descriptive only; forbidden prescriptive keys: {illegal}"
            )
        retries = int(data.get("infra_flake_retries", 0))
        if retries < 0:
            raise ValueError("infra_flake_retries must be non-negative")
        return cls(
            iteration=int(data["iteration"]),
            oom_arch_ids=tuple(str(x) for x in data.get("oom_arch_ids", ())),
            diverged_arch_ids=tuple(str(x) for x in data.get("diverged_arch_ids", ())),
            infra_flake_retries=retries,
            latency_hotspots={
                str(k): str(v) for k, v in (data.get("latency_hotspots") or {}).items()
            },
            notes=str(data.get("notes", "")),
        )


@dataclass(frozen=True)
class LLMUsageRecord:
    """Separate LLM cost accounting for Agent A (ops/triage) vs Agent B (architecture policy)."""

    iteration: int
    role: Literal["agent_a", "agent_b"]
    model: str
    prompt_tokens: int
    completion_tokens: int
    latency_ms: float = 0.0
    prompt_hash: str = ""

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> LLMUsageRecord:
        role = str(data["role"])
        if role not in ("agent_a", "agent_b"):
            raise ValueError("LLMUsageRecord.role must be 'agent_a' or 'agent_b'")
        prompt_tokens = int(data["prompt_tokens"])
        completion_tokens = int(data["completion_tokens"])
        if prompt_tokens < 0 or completion_tokens < 0:
            raise ValueError("token counts must be non-negative")
        return cls(
            iteration=int(data["iteration"]),
            role=role,  # type: ignore[arg-type]
            model=str(data["model"]),
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            latency_ms=float(data.get("latency_ms", 0.0)),
            prompt_hash=str(data.get("prompt_hash", "")),
        )


@dataclass(frozen=True)
class LineageEntry:
    arch_id: str
    iteration: int
    source: Literal["initial", "agent_b", "native_evolution", "native_fallback"]
    parent_id: str | None = None
    action: dict[str, Any] | None = None
    status: Literal["pending", "evaluated", "failed"] = "pending"
    failure_kind: str | None = None
    delta_quality: float | None = None
    delta_latency_ms: float | None = None
    delta_params_m: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> LineageEntry:
        return cls(
            arch_id=str(data["arch_id"]),
            iteration=int(data["iteration"]),
            source=data["source"],
            parent_id=data.get("parent_id"),
            action=data.get("action"),
            status=data.get("status", "pending"),
            failure_kind=data.get("failure_kind"),
            delta_quality=data.get("delta_quality"),
            delta_latency_ms=data.get("delta_latency_ms"),
            delta_params_m=data.get("delta_params_m"),
        )


@dataclass(frozen=True)
class SearchResult:
    architectures: dict[str, ArchitectureSpec]
    evaluations: dict[str, Evaluation]
    frontier_ids: tuple[str, ...]
    invalid_actions: int = 0
    duplicate_actions: int = 0
    failed_evaluations: int = 0
    infra_flake_retries: int = 0
    hypervolume_2d: float = 0.0
    hv_trajectory: tuple[float, ...] = ()
    gpu_seconds_total: float = 0.0
    agent_a_tokens_total: int = 0
    agent_b_tokens_total: int = 0

    @property
    def evaluated_count(self) -> int:
        return len(self.evaluations)

    @property
    def attempted_count(self) -> int:
        return len(self.evaluations) + self.failed_evaluations

    @property
    def rejected_actions(self) -> int:
        return self.invalid_actions + self.duplicate_actions

    def to_dict(self) -> dict[str, Any]:
        return {
            "evaluated_count": self.evaluated_count,
            "attempted_count": self.attempted_count,
            "rejected_actions": self.rejected_actions,
            "invalid_actions": self.invalid_actions,
            "duplicate_actions": self.duplicate_actions,
            "failed_evaluations": self.failed_evaluations,
            "infra_flake_retries": self.infra_flake_retries,
            "hypervolume_2d": self.hypervolume_2d,
            "hv_trajectory": list(self.hv_trajectory),
            "gpu_seconds_total": round(self.gpu_seconds_total, 4),
            "agent_a_tokens_total": self.agent_a_tokens_total,
            "agent_b_tokens_total": self.agent_b_tokens_total,
            "pareto_frontier": [
                {
                    "architecture": self.architectures[arch_id].to_dict(),
                    "evaluation": self.evaluations[arch_id].to_dict(),
                }
                for arch_id in self.frontier_ids
            ],
        }


def compute_field_sensitivity(
    lineage: Iterable[LineageEntry],
    frontier_ids: set[str],
) -> list[dict[str, Any]]:
    """Summarize historical parent->child marginal deltas per mutation (level, field)."""

    buckets: dict[tuple[str, str], list[LineageEntry]] = {}
    for entry in lineage:
        if entry.action is None or entry.status == "pending":
            continue
        key = (str(entry.action["level"]), str(entry.action["field"]))
        buckets.setdefault(key, []).append(entry)

    rows: list[dict[str, Any]] = []
    for (level, field_name), items in sorted(buckets.items()):
        evaluated_items = [item for item in items if item.status == "evaluated"]
        failed_count = sum(1 for item in items if item.status == "failed")
        frontier_hits = sum(1 for item in evaluated_items if item.arch_id in frontier_ids)
        mean_dq = (
            round(
                sum(item.delta_quality or 0.0 for item in evaluated_items) / len(evaluated_items),
                6,
            )
            if evaluated_items
            else None
        )
        mean_dlat = (
            round(
                sum(item.delta_latency_ms or 0.0 for item in evaluated_items)
                / len(evaluated_items),
                6,
            )
            if evaluated_items
            else None
        )
        rows.append(
            {
                "level": level,
                "field": field_name,
                "attempts": len(items),
                "failed": failed_count,
                "frontier_hits": frontier_hits,
                "mean_delta_quality": mean_dq,
                "mean_delta_latency_ms": mean_dlat,
            }
        )
    return rows


def _write_atomic(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + f".{os.getpid()}.tmp")
    tmp_path.write_text(content, encoding="utf-8")
    tmp_path.replace(path)


class SteppableHybridSession:
    """Single-step Ask/Tell wrapper over an Archai-style evolutionary Pareto search."""

    def __init__(self, run_dir: str | Path | None = None) -> None:
        self.run_dir = Path(run_dir) if run_dir is not None else None
        self.state_path = self.run_dir / "state.json" if self.run_dir is not None else None
        self._mem_state: dict[str, Any] | None = None

    def init(
        self,
        *,
        seed: int = 7,
        initial_population: int = 6,
        iterations: int = 3,
        proposals_per_iteration: int = 4,
        llm_ratio: float = 0.67,
        fallback_to_native: bool = True,
        memory_mode: MemoryMode = "memory",
        ref_quality: float = 0.0,
        ref_latency_ms: float = 1.5,
    ) -> dict[str, Any]:
        if initial_population < 1 or iterations < 0 or proposals_per_iteration < 1:
            raise ValueError("population/proposals must be positive and iterations non-negative")
        if not 0.0 <= llm_ratio <= 1.0:
            raise ValueError("llm_ratio must be within [0.0, 1.0]")
        if memory_mode not in ("stateless", "memory"):
            raise ValueError("memory_mode must be 'stateless' or 'memory'")

        if self.run_dir is not None:
            self.run_dir.mkdir(parents=True, exist_ok=True)
        rng = random.Random(f"{seed}:init")
        architectures: dict[str, dict[str, Any]] = {}
        pending_ids: list[str] = []
        lineage: list[dict[str, Any]] = []
        while len(architectures) < initial_population:
            spec = random_spec(rng)
            if spec.arch_id not in architectures:
                architectures[spec.arch_id] = spec.to_dict()
                pending_ids.append(spec.arch_id)
                lineage.append(
                    LineageEntry(arch_id=spec.arch_id, iteration=0, source="initial").to_dict()
                )

        state: dict[str, Any] = {
            "seed": seed,
            "rng_step": 0,
            "current_iteration": 0,
            "max_iterations": iterations,
            "initial_population": initial_population,
            "proposals_per_iteration": proposals_per_iteration,
            "llm_ratio": llm_ratio,
            "fallback_to_native": fallback_to_native,
            "memory_mode": memory_mode,
            "ref_quality": ref_quality,
            "ref_latency_ms": ref_latency_ms,
            "status": "awaiting_evaluations",
            "invalid_actions": 0,
            "duplicate_actions": 0,
            "failed_evaluations": 0,
            "infra_flake_retries": 0,
            "gpu_seconds_total": 0.0,
            "architectures": architectures,
            "evaluations": {},
            "pending_arch_ids": pending_ids,
            "lineage": lineage,
            "facts_history": [],
            "llm_usage": [],
            "hv_trajectory": [],
        }
        self._save_state(state)
        self._write_candidates_file(0, pending_ids, architectures)
        return self._candidates_payload(0, pending_ids, architectures)

    def export_observation(self) -> dict[str, Any]:
        return self.observation().to_dict()

    def observation(self) -> AgentObservation:
        return self._observation(self._load_state())

    def _observation(self, state: dict[str, Any]) -> AgentObservation:
        if state["status"] != "awaiting_proposals":
            raise ValueError(
                f"Cannot export observation while status is {state['status']!r}; record pending evaluations first"
            )
        next_iter = state["current_iteration"] + 1
        evals = [Evaluation.from_dict(v) for v in state["evaluations"].values()]
        specs = {k: ArchitectureSpec.from_dict(v) for k, v in state["architectures"].items()}
        frontier = pareto_frontier(evals)
        frontier_ids = {item.arch_id for item in frontier}
        budget = (
            state["initial_population"]
            + state["max_iterations"] * state["proposals_per_iteration"]
        )
        attempted = len(state["evaluations"]) + state["failed_evaluations"]
        llm_quota = round(state["proposals_per_iteration"] * state["llm_ratio"])

        evolution_signals = {
            "hypervolume_2d": hypervolume_2d(
                evals,
                ref_quality=state.get("ref_quality", 0.0),
                ref_latency_ms=state["ref_latency_ms"],
            ),
            "frontier_crowding_gaps": frontier_crowding_gaps(evals),
        }

        memory = None
        if state["memory_mode"] == "memory":
            lineage = [LineageEntry.from_dict(item) for item in state["lineage"]]
            memory = {
                "visited_arch_ids": sorted(state["architectures"].keys()),
                "field_sensitivity": compute_field_sensitivity(lineage, frontier_ids),
                "recent_lineage": [item.to_dict() for item in lineage[-12:]],
                "agent_a_facts": state["facts_history"][-3:],
            }
        return AgentObservation(
            iteration=next_iter,
            evaluated_count=len(evals),
            remaining_budget=max(0, budget - attempted),
            pareto_frontier=tuple(CandidateSummary(specs[item.arch_id], item) for item in frontier),
            allowed_action_schema=ACTION_SCHEMA,
            requested_action_count=llm_quota,
            native_evolution_quota=state["proposals_per_iteration"] - llm_quota,
            evolution_signals=evolution_signals,
            memory=memory,
        )

    def commit_actions(
        self,
        raw_actions: list[dict[str, Any]],
        *,
        agent_b_usage: LLMUsageRecord | None = None,
    ) -> dict[str, Any]:
        state = self._load_state()
        if state["status"] != "awaiting_proposals":
            raise ValueError(f"Cannot commit actions while status is {state['status']!r}")
        observation = self._observation(state)
        next_iter = state["current_iteration"] + 1
        llm_quota = observation.requested_action_count or 0
        total_quota = state["proposals_per_iteration"]
        if agent_b_usage is not None and (
            agent_b_usage.role != "agent_b" or agent_b_usage.iteration != next_iter
        ):
            raise ValueError("Agent B usage must match the role and proposal iteration")

        specs = {k: ArchitectureSpec.from_dict(v) for k, v in state["architectures"].items()}
        frontier_parents = {
            item.evaluation.arch_id: item.architecture for item in observation.pareto_frontier
        }
        frontier_specs = list(frontier_parents.values())
        if not frontier_specs:
            raise ValueError("Pareto frontier is empty; cannot generate child architectures")

        pending_ids: list[str] = []
        serialized_actions: list[dict[str, Any]] = []

        for raw in raw_actions[:llm_quota]:
            try:
                action = MutationAction.from_dict(raw)
                parent = frontier_parents.get(action.parent_id)
                if parent is None:
                    raise ValueError("parent_id must be on the exported frontier")
                child = apply_action(parent, action)
            except (KeyError, TypeError, ValueError):
                state["invalid_actions"] += 1
                continue

            serialized_actions.append(action.to_dict())
            if child.arch_id in specs:
                state["duplicate_actions"] += 1
                continue

            specs[child.arch_id] = child
            state["architectures"][child.arch_id] = child.to_dict()
            pending_ids.append(child.arch_id)
            state["lineage"].append(
                LineageEntry(
                    arch_id=child.arch_id,
                    iteration=next_iter,
                    source="agent_b",
                    parent_id=parent.arch_id,
                    action=action.to_dict(),
                ).to_dict()
            )

        if len(raw_actions) > llm_quota:
            state["invalid_actions"] += len(raw_actions) - llm_quota

        target_count = (
            total_quota
            if state["fallback_to_native"]
            else len(pending_ids) + (total_quota - llm_quota)
        )
        fallback_needed = max(0, llm_quota - len(pending_ids)) if state["fallback_to_native"] else 0

        while len(pending_ids) < target_count:
            source: Literal["native_fallback", "native_evolution"] = (
                "native_fallback" if fallback_needed > 0 else "native_evolution"
            )
            child_action, child_spec = self._sample_unique_native(state, frontier_specs, specs)
            if child_spec is None or child_action is None:
                break
            specs[child_spec.arch_id] = child_spec
            state["architectures"][child_spec.arch_id] = child_spec.to_dict()
            pending_ids.append(child_spec.arch_id)
            serialized_actions.append(child_action.to_dict())
            state["lineage"].append(
                LineageEntry(
                    arch_id=child_spec.arch_id,
                    iteration=next_iter,
                    source=source,
                    parent_id=child_action.parent_id,
                    action=child_action.to_dict(),
                ).to_dict()
            )
            if fallback_needed > 0:
                fallback_needed -= 1

        if agent_b_usage is not None:
            state["llm_usage"].append(agent_b_usage.to_dict())

        state["current_iteration"] = next_iter
        state["pending_arch_ids"] = pending_ids
        state["status"] = "awaiting_evaluations" if pending_ids else "completed"

        if self.run_dir is not None:
            _write_atomic(
                self.run_dir / f"iteration_{next_iter:02d}_observation.json",
                json.dumps(observation.to_dict(), ensure_ascii=False, indent=2),
            )
            _write_atomic(
                self.run_dir / f"iteration_{next_iter:02d}_actions.json",
                json.dumps({"actions": serialized_actions}, ensure_ascii=False, indent=2),
            )
        self._save_state(state)
        self._write_candidates_file(next_iter, pending_ids, state["architectures"])
        return self._candidates_payload(next_iter, pending_ids, state["architectures"])

    def record_evaluations(
        self,
        evaluations: Iterable[Evaluation],
        *,
        failed: dict[str, str] | None = None,
        facts: AgentAFacts | None = None,
        gpu_seconds: float = 0.0,
        agent_a_usage: LLMUsageRecord | None = None,
    ) -> SearchResult:
        state = self._load_state()
        if state["status"] != "awaiting_evaluations":
            raise ValueError(f"Cannot record evaluations while status is {state['status']!r}")
        if not isfinite(gpu_seconds) or gpu_seconds < 0:
            raise ValueError("gpu_seconds must be finite and non-negative")
        iteration = state["current_iteration"]
        if facts is not None and (facts.iteration != iteration or facts.infra_flake_retries < 0):
            raise ValueError("Agent A facts must match the evaluation iteration and have non-negative retries")
        if agent_a_usage is not None and (
            agent_a_usage.role != "agent_a" or agent_a_usage.iteration != iteration
        ):
            raise ValueError("Agent A usage must match the role and evaluation iteration")

        pending = set(state["pending_arch_ids"])
        eval_map: dict[str, Evaluation] = {}
        for item in evaluations:
            if item.arch_id in eval_map:
                raise ValueError(f"Duplicate evaluation for architecture: {item.arch_id}")
            metrics = (item.quality_proxy, item.params_m, item.latency_proxy_ms)
            if not all(isfinite(value) for value in metrics):
                raise ValueError(f"Non-finite evaluation for architecture: {item.arch_id}")
            eval_map[item.arch_id] = item
        failed_map = failed or {}
        unexpected = (set(eval_map) | set(failed_map)) - pending
        if unexpected:
            raise ValueError(f"Outcomes outside the pending batch: {sorted(unexpected)}")
        if any(kind not in FAILURE_KINDS for kind in failed_map.values()):
            raise ValueError(f"Failure kind must be one of {sorted(FAILURE_KINDS)}")
        overlap = set(eval_map).intersection(failed_map)
        if overlap:
            raise ValueError(f"Architectures cannot be both evaluated and failed: {sorted(overlap)}")
        missing = sorted(pending - set(eval_map) - set(failed_map))
        if missing:
            raise ValueError(f"Missing outcomes for pending architectures: {missing}")

        for arch_id, item in eval_map.items():
            state["evaluations"][arch_id] = item.to_dict()

        state["failed_evaluations"] += len(failed_map)
        state["gpu_seconds_total"] = round(state["gpu_seconds_total"] + gpu_seconds, 6)

        if facts is not None:
            state["infra_flake_retries"] += facts.infra_flake_retries
            state["facts_history"].append(facts.to_dict())
        if agent_a_usage is not None:
            state["llm_usage"].append(agent_a_usage.to_dict())

        updated_lineage: list[dict[str, Any]] = []
        for raw_entry in state["lineage"]:
            entry = LineageEntry.from_dict(raw_entry)
            if entry.arch_id in eval_map:
                cur = eval_map[entry.arch_id]
                parent_eval_raw = (
                    state["evaluations"].get(entry.parent_id) if entry.parent_id else None
                )
                parent_eval = Evaluation.from_dict(parent_eval_raw) if parent_eval_raw else None
                entry = LineageEntry(
                    arch_id=entry.arch_id,
                    iteration=entry.iteration,
                    source=entry.source,
                    parent_id=entry.parent_id,
                    action=entry.action,
                    status="evaluated",
                    delta_quality=(
                        round(cur.quality_proxy - parent_eval.quality_proxy, 6)
                        if parent_eval
                        else None
                    ),
                    delta_latency_ms=(
                        round(cur.latency_proxy_ms - parent_eval.latency_proxy_ms, 6)
                        if parent_eval
                        else None
                    ),
                    delta_params_m=(
                        round(cur.params_m - parent_eval.params_m, 6) if parent_eval else None
                    ),
                )
            elif entry.arch_id in failed_map:
                entry = LineageEntry(
                    arch_id=entry.arch_id,
                    iteration=entry.iteration,
                    source=entry.source,
                    parent_id=entry.parent_id,
                    action=entry.action,
                    status="failed",
                    failure_kind=failed_map[entry.arch_id],
                )
            updated_lineage.append(entry.to_dict())
        state["lineage"] = updated_lineage
        state["pending_arch_ids"] = []

        all_evals = [Evaluation.from_dict(v) for v in state["evaluations"].values()]
        hv = hypervolume_2d(
            all_evals,
            ref_quality=state.get("ref_quality", 0.0),
            ref_latency_ms=state["ref_latency_ms"],
        )
        state["hv_trajectory"].append(hv)
        state["status"] = (
            "completed"
            if state["current_iteration"] >= state["max_iterations"]
            else "awaiting_proposals"
        )

        self._save_state(state)
        self._write_results_tsv(state)
        result = self.summary()
        if self.run_dir is not None:
            _write_atomic(
                self.run_dir / "search_result.json",
                json.dumps(result.to_dict(), ensure_ascii=False, indent=2),
            )
        return result

    def summary(self) -> SearchResult:
        state = self._load_state()
        specs = {k: ArchitectureSpec.from_dict(v) for k, v in state["architectures"].items()}
        evals = {k: Evaluation.from_dict(v) for k, v in state["evaluations"].items()}
        frontier = pareto_frontier(evals.values())
        usage = [LLMUsageRecord.from_dict(item) for item in state["llm_usage"]]
        return SearchResult(
            architectures=specs,
            evaluations=evals,
            frontier_ids=tuple(item.arch_id for item in frontier),
            invalid_actions=state["invalid_actions"],
            duplicate_actions=state["duplicate_actions"],
            failed_evaluations=state["failed_evaluations"],
            infra_flake_retries=state["infra_flake_retries"],
            hypervolume_2d=hypervolume_2d(
                evals.values(),
                ref_quality=state.get("ref_quality", 0.0),
                ref_latency_ms=state["ref_latency_ms"],
            ),
            hv_trajectory=tuple(state["hv_trajectory"]),
            gpu_seconds_total=state["gpu_seconds_total"],
            agent_a_tokens_total=sum(u.total_tokens for u in usage if u.role == "agent_a"),
            agent_b_tokens_total=sum(u.total_tokens for u in usage if u.role == "agent_b"),
        )

    def _sample_unique_native(
        self,
        state: dict[str, Any],
        frontier_specs: list[ArchitectureSpec],
        visited: dict[str, ArchitectureSpec],
        max_tries: int = 64,
    ) -> tuple[MutationAction | None, ArchitectureSpec | None]:
        for _ in range(max_tries):
            state["rng_step"] += 1
            rng = random.Random(f"{state['seed']}:step:{state['rng_step']}")
            parent = rng.choice(frontier_specs)
            action = random_action(parent, rng)
            child = apply_action(parent, action)
            if child.arch_id not in visited:
                return action, child
        return None, None

    def _load_state(self) -> dict[str, Any]:
        if self.state_path is None:
            if self._mem_state is None:
                raise ValueError("In-memory session not initialized; call `init` first")
            return self._mem_state
        if not self.state_path.is_file():
            raise ValueError(f"Session not initialized at {self.run_dir}; run `init` first")
        return json.loads(self.state_path.read_text(encoding="utf-8"))

    def _save_state(self, state: dict[str, Any]) -> None:
        if self.state_path is None:
            self._mem_state = state
            return
        _write_atomic(self.state_path, json.dumps(state, ensure_ascii=False, indent=2))

    def _candidates_payload(
        self,
        iteration: int,
        arch_ids: list[str],
        architectures: dict[str, dict[str, Any]],
    ) -> dict[str, Any]:
        return {
            "iteration": iteration,
            "candidates": [
                {"arch_id": arch_id, "architecture": architectures[arch_id]}
                for arch_id in arch_ids
            ],
        }

    def _write_candidates_file(
        self,
        iteration: int,
        arch_ids: list[str],
        architectures: dict[str, dict[str, Any]],
    ) -> None:
        if self.run_dir is None:
            return
        payload = self._candidates_payload(iteration, arch_ids, architectures)
        _write_atomic(
            self.run_dir / f"round_{iteration:02d}_candidates.json",
            json.dumps(payload, ensure_ascii=False, indent=2),
        )

    def _write_results_tsv(self, state: dict[str, Any]) -> None:
        if self.run_dir is None:
            return
        header = (
            "iteration\tarch_id\tsource\tparent_id\tchange\tstatus\t"
            "quality_proxy\tparams_m\tlatency_proxy_ms\tdelta_quality\tdelta_latency_ms"
        )
        lines = [header]
        for raw_entry in state["lineage"]:
            entry = LineageEntry.from_dict(raw_entry)
            eval_raw = state["evaluations"].get(entry.arch_id)
            change = (
                f"{entry.action['level']}:{entry.action['field']}[{entry.action.get('target_index')}]={entry.action['value']}"
                if entry.action
                else "-"
            )
            q_val = eval_raw["quality_proxy"] if eval_raw else "-"
            p_val = eval_raw["params_m"] if eval_raw else "-"
            l_val = eval_raw["latency_proxy_ms"] if eval_raw else "-"
            dq = entry.delta_quality if entry.delta_quality is not None else "-"
            dl = entry.delta_latency_ms if entry.delta_latency_ms is not None else "-"
            status = f"failed:{entry.failure_kind}" if entry.status == "failed" else entry.status
            lines.append(
                f"{entry.iteration}\t{entry.arch_id}\t{entry.source}\t{entry.parent_id or '-'}\t"
                f"{change}\t{status}\t{q_val}\t{p_val}\t{l_val}\t{dq}\t{dl}"
            )
        _write_atomic(self.run_dir / "results.tsv", "\n".join(lines) + "\n")


def run_search(
    *,
    policy: Callable[[dict[str, Any]], str | dict[str, Any]] | AgentPolicy | None = None,
    evaluator: Callable[[ArchitectureSpec], Evaluation] = evaluate,
    seed: int = 7,
    initial_population: int = 6,
    iterations: int = 3,
    proposals_per_iteration: int = 4,
    llm_ratio: float | None = None,
    fallback_to_native: bool = True,
    memory_mode: MemoryMode = "memory",
    ref_quality: float = 0.0,
    ref_latency_ms: float = 1.5,
    trace_dir: str | Path | None = None,
) -> SearchResult:
    """Run Native Evolutionary (`llm_ratio=0.0`), Pure-LLM (`1.0`), or Hybrid search."""

    effective_ratio = (0.0 if policy is None else 1.0) if llm_ratio is None else llm_ratio
    session = SteppableHybridSession(trace_dir)
    batch = session.init(
        seed=seed,
        initial_population=initial_population,
        iterations=iterations,
        proposals_per_iteration=proposals_per_iteration,
        llm_ratio=effective_ratio,
        fallback_to_native=fallback_to_native,
        memory_mode=memory_mode,
        ref_quality=ref_quality,
        ref_latency_ms=ref_latency_ms,
    )
    result = session.record_evaluations(
        evaluator(ArchitectureSpec.from_dict(item["architecture"]))
        for item in batch["candidates"]
    )

    for iteration in range(1, iterations + 1):
        observation = session.observation()
        llm_quota = observation.requested_action_count or 0
        raw_actions: list[dict[str, Any]] = []
        if llm_quota > 0 and policy is not None:
            if hasattr(policy, "propose"):
                actions = policy.propose(  # type: ignore[union-attr]
                    observation,
                    random.Random(f"{seed}:policy:{iteration}"),
                    llm_quota,
                )
                raw_actions = [action.to_dict() for action in actions]
            else:
                reply = policy(observation.to_dict())
                parsed = json.loads(reply) if isinstance(reply, str) else reply
                raw_actions = list(parsed.get("actions", []))

        batch = session.commit_actions(raw_actions)
        if not batch["candidates"]:
            break
        result = session.record_evaluations(
            evaluator(ArchitectureSpec.from_dict(item["architecture"]))
            for item in batch["candidates"]
        )
    return result
