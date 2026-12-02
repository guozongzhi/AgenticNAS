"""Clean-room Agentic NAS demo for Conv1d-based Transformers."""

from .model import ConvTransformerLM
from .pareto import frontier_crowding_gaps, hypervolume_2d
from .search import (
    AgentAFacts,
    LLMUsageRecord,
    SearchResult,
    SteppableHybridSession,
    run_search,
)
from .search_space import ArchitectureSpec, BlockSpec, MutationAction

__all__ = [
    "AgentAFacts",
    "ArchitectureSpec",
    "BlockSpec",
    "ConvTransformerLM",
    "LLMUsageRecord",
    "MutationAction",
    "SearchResult",
    "SteppableHybridSession",
    "frontier_crowding_gaps",
    "hypervolume_2d",
    "run_search",
]
