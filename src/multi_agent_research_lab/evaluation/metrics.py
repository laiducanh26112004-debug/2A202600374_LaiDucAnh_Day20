"""Benchmark metrics calculation."""

from dataclasses import dataclass
from typing import Any
import hashlib


@dataclass
class QualityMetrics:
    """Quality scoring for research answers."""

    research_completeness: float  # 0-10: presence of research_notes and sources
    analysis_depth: float  # 0-10: presence of analysis_notes
    answer_structure: float  # 0-10: answer organization
    source_coverage: float  # 0-10: number of sources used
    token_efficiency: float  # 0-10: output quality per token spent

    def average(self) -> float:
        """Average quality score."""
        return (
            self.research_completeness
            + self.analysis_depth
            + self.answer_structure
            + self.source_coverage
            + self.token_efficiency
        ) / 5.0


def calculate_research_completeness(research_notes: str | None) -> float:
    """0-10 score for research notes presence and length."""
    if not research_notes:
        return 0.0
    length = len(research_notes)
    if length < 50:
        return 2.0
    elif length < 100:
        return 4.0
    elif length < 200:
        return 6.0
    elif length < 300:
        return 8.0
    else:
        return 10.0


def calculate_analysis_depth(analysis_notes: str | None) -> float:
    """0-10 score for analysis presence and quality indicators."""
    if not analysis_notes:
        return 0.0
    length = len(analysis_notes)
    keywords = sum(
        1
        for kw in ["claim", "evidence", "viewpoint", "perspective", "comparison"]
        if kw.lower() in analysis_notes.lower()
    )
    depth = min(10.0, (length / 200) * 5 + (keywords * 1.5))
    return depth


def calculate_answer_structure(final_answer: str | None) -> float:
    """0-10 score for answer organization and clarity."""
    if not final_answer:
        return 0.0
    
    lines = [l.strip() for l in final_answer.split("\n") if l.strip()]
    paragraphs = len([l for l in lines if len(l) > 50])
    
    # Check for structure indicators
    has_intro = any(
        phrase in final_answer.lower()
        for phrase in ["here", "following", "below", "answer", "summary"]
    )
    
    structure_score = min(10.0, (paragraphs / 3) * 5 + (2.0 if has_intro else 0.0))
    return structure_score


def calculate_source_coverage(sources_count: int) -> float:
    """0-10 score for number of sources used."""
    if sources_count == 0:
        return 0.0
    elif sources_count == 1:
        return 3.0
    elif sources_count == 2:
        return 5.0
    elif sources_count == 3:
        return 7.0
    elif sources_count >= 4:
        return 10.0
    return 0.0


def calculate_token_efficiency(
    output_length: int, input_tokens: int | None, output_tokens: int | None
) -> float:
    """0-10 score for information density (output quality per token)."""
    total_tokens = (input_tokens or 0) + (output_tokens or 0)
    
    if total_tokens == 0:
        # Estimate from output_length (avg 4 chars per token)
        total_tokens = output_length // 4
    
    if total_tokens == 0:
        return 5.0
    
    # Quality per 100 tokens
    quality_per_100 = (output_length / total_tokens) * 100
    
    # Normalize to 0-10
    efficiency = min(10.0, (quality_per_100 / 150) * 10)
    return efficiency


def calculate_quality_metrics(
    research_notes: str | None,
    analysis_notes: str | None,
    final_answer: str | None,
    sources_count: int,
    input_tokens: int | None,
    output_tokens: int | None,
) -> QualityMetrics:
    """Calculate comprehensive quality metrics for a run."""
    
    return QualityMetrics(
        research_completeness=calculate_research_completeness(research_notes),
        analysis_depth=calculate_analysis_depth(analysis_notes),
        answer_structure=calculate_answer_structure(final_answer),
        source_coverage=calculate_source_coverage(sources_count),
        token_efficiency=calculate_token_efficiency(
            len(final_answer or ""), input_tokens, output_tokens
        ),
    )


def calculate_answer_consistency(answer1: str, answer2: str) -> float:
    """0-1 score for similarity between two answers (hash-based for speed)."""
    if not answer1 or not answer2:
        return 0.0
    
    # Simple similarity: shared tokens / total unique tokens
    words1 = set(answer1.lower().split())
    words2 = set(answer2.lower().split())
    
    if not words1 or not words2:
        return 0.0
    
    intersection = len(words1 & words2)
    union = len(words1 | words2)
    
    return intersection / union if union > 0 else 0.0
