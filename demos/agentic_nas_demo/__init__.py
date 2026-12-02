"""Clean-room Agentic NAS demo for Conv1d-based Transformers."""

from .hybrid_bridge import (
    AgentAFacts,
    HybridSearchSummary,
    LLMUsageRecord,
    SteppableHybridSession,
    run_hybrid_search,
)
from .model import ConvTransformerLM
from .pareto import frontier_crowding_gaps, hypervolume_2d
from .search import SearchResult, run_search
from .search_space import ArchitectureSpec, BlockSpec, MutationAction

__all__ = [
    "AgentAFacts",
    "ArchitectureSpec",
    "BlockSpec",
    "ConvTransformerLM",
    "HybridSearchSummary",
    "LLMUsageRecord",
    "MutationAction",
    "SearchResult",
    "SteppableHybridSession",
    "frontier_crowding_gaps",
    "hypervolume_2d",
    "run_hybrid_search",
    "run_search",
]
