from __future__ import annotations

from dataclasses import asdict, dataclass
from math import log10
from typing import Any, Iterable

from .model import ConvTransformerLM
from .search_space import ArchitectureSpec


@dataclass(frozen=True)
class Evaluation:
    arch_id: str
    quality_proxy: float
    params_m: float
    latency_proxy_ms: float

    def to_dict(self) -> dict[str, float | str]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Evaluation:
        return cls(
            arch_id=str(data["arch_id"]),
            quality_proxy=float(data["quality_proxy"]),
            params_m=float(data["params_m"]),
            latency_proxy_ms=float(data["latency_proxy_ms"]),
        )


def evaluate(spec: ArchitectureSpec) -> Evaluation:
    """Cheap deterministic proxies for demonstrating the search loop, not research metrics."""

    model = ConvTransformerLM(spec)
    params = sum(parameter.numel() for parameter in model.parameters())
    avg_ratio = sum(block.ffn_ratio for block in spec.blocks) / spec.depth
    kernel_diversity = len({block.ffn_kernel_size for block in spec.blocks})
    quality = (
        0.28
        + 0.11 * log10(max(params, 10_000) / 10_000)
        + 0.012 * spec.depth
        + 0.008 * avg_ratio
        + 0.004 * kernel_diversity
    )
    latency = (
        0.025 * spec.depth
        + 0.0000015 * spec.embed_dim * spec.embed_dim * spec.depth
        + 0.006 * sum(block.ffn_kernel_size for block in spec.blocks)
    )
    return Evaluation(
        arch_id=spec.arch_id,
        quality_proxy=round(min(quality, 0.99), 6),
        params_m=round(params / 1_000_000, 6),
        latency_proxy_ms=round(latency, 6),
    )


def dominates(left: Evaluation, right: Evaluation) -> bool:
    no_worse = (
        left.quality_proxy >= right.quality_proxy
        and left.params_m <= right.params_m
        and left.latency_proxy_ms <= right.latency_proxy_ms
    )
    strictly_better = (
        left.quality_proxy > right.quality_proxy
        or left.params_m < right.params_m
        or left.latency_proxy_ms < right.latency_proxy_ms
    )
    return no_worse and strictly_better


def pareto_frontier(evaluations: Iterable[Evaluation]) -> list[Evaluation]:
    candidates = list(evaluations)
    return sorted(
        [
            candidate
            for candidate in candidates
            if not any(
                dominates(other, candidate)
                for other in candidates
                if other.arch_id != candidate.arch_id
            )
        ],
        key=lambda item: (item.params_m, -item.quality_proxy),
    )


def _quality_latency_chain(evaluations: Iterable[Evaluation]) -> list[Evaluation]:
    """Extract strict 2D non-dominated chain ordered from lowest latency to highest quality."""

    ordered = sorted(evaluations, key=lambda item: (item.latency_proxy_ms, -item.quality_proxy))
    chain: list[Evaluation] = []
    best_quality = float("-inf")
    for item in ordered:
        if item.quality_proxy > best_quality:
            chain.append(item)
            best_quality = item.quality_proxy
    return chain


def hypervolume_2d(
    evaluations: Iterable[Evaluation],
    *,
    ref_quality: float = 0.0,
    ref_latency_ms: float = 1.5,
) -> float:
    """Exact 2D hypervolume over (quality_proxy [max], latency_proxy_ms [min])."""

    feasible = [
        item
        for item in evaluations
        if item.quality_proxy > ref_quality and item.latency_proxy_ms < ref_latency_ms
    ]
    area = 0.0
    prev_quality = ref_quality
    for item in _quality_latency_chain(feasible):
        area += (ref_latency_ms - item.latency_proxy_ms) * (item.quality_proxy - prev_quality)
        prev_quality = item.quality_proxy
    return round(area, 6)


def frontier_crowding_gaps(evaluations: Iterable[Evaluation]) -> list[dict[str, Any]]:
    """Rank empty trade-off pockets along the quality-latency frontier by max ΔHV area."""

    chain = _quality_latency_chain(evaluations)
    gaps: list[dict[str, Any]] = []
    for left, right in zip(chain, chain[1:]):
        lat_gap = round(right.latency_proxy_ms - left.latency_proxy_ms, 6)
        qual_gap = round(right.quality_proxy - left.quality_proxy, 6)
        pocket_area = round(lat_gap * qual_gap, 6)
        gaps.append(
            {
                "left_arch_id": left.arch_id,
                "right_arch_id": right.arch_id,
                "latency_window_ms": [left.latency_proxy_ms, right.latency_proxy_ms],
                "quality_window": [left.quality_proxy, right.quality_proxy],
                "latency_gap_ms": lat_gap,
                "quality_gap": qual_gap,
                "hv_pocket_area": pocket_area,
            }
        )
    return sorted(gaps, key=lambda item: (-item["hv_pocket_area"], -item["latency_gap_ms"]))
