"""Benchmark execution client."""

import asyncio
import time
from dataclasses import dataclass, field, asdict
from typing import Any

from multi_agent_research_lab.core.config import get_settings
from multi_agent_research_lab.core.schemas import ResearchQuery
from multi_agent_research_lab.core.state import ResearchState
from multi_agent_research_lab.evaluation.metrics import calculate_quality_metrics, QualityMetrics
from multi_agent_research_lab.graph.workflow import MultiAgentWorkflow
from multi_agent_research_lab.services.llm_client import LLMClient


@dataclass
class BenchmarkRun:
    """Single benchmark execution result."""

    query: str
    mode: str  # "baseline" or "multi-agent"
    latency_seconds: float
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None
    cost_usd: float | None = None
    
    # Multi-agent specific
    iterations: int | None = None
    agents_executed: list[str] = field(default_factory=list)
    sources_count: int | None = None
    
    # Quality metrics
    research_completeness: float | None = None
    analysis_depth: float | None = None
    answer_structure: float | None = None
    source_coverage: float | None = None
    token_efficiency: float | None = None
    quality_score: float | None = None
    
    # Result
    answer: str | None = None
    error: str | None = None
    success: bool = True
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)


@dataclass
class BenchmarkComparison:
    """Comparison between baseline and multi-agent runs."""

    query: str
    baseline_runs: list[BenchmarkRun] = field(default_factory=list)
    multi_agent_runs: list[BenchmarkRun] = field(default_factory=list)

    def baseline_avg_latency(self) -> float:
        """Average latency for baseline runs."""
        if not self.baseline_runs:
            return 0.0
        successful = [r for r in self.baseline_runs if r.success]
        if not successful:
            return 0.0
        return sum(r.latency_seconds for r in successful) / len(successful)

    def multi_agent_avg_latency(self) -> float:
        """Average latency for multi-agent runs."""
        if not self.multi_agent_runs:
            return 0.0
        successful = [r for r in self.multi_agent_runs if r.success]
        if not successful:
            return 0.0
        return sum(r.latency_seconds for r in successful) / len(successful)

    def baseline_avg_quality(self) -> float:
        """Average quality score for baseline runs."""
        if not self.baseline_runs:
            return 0.0
        successful = [r for r in self.baseline_runs if r.success and r.quality_score]
        if not successful:
            return 0.0
        return sum(r.quality_score for r in successful) / len(successful)

    def multi_agent_avg_quality(self) -> float:
        """Average quality score for multi-agent runs."""
        if not self.multi_agent_runs:
            return 0.0
        successful = [r for r in self.multi_agent_runs if r.success and r.quality_score]
        if not successful:
            return 0.0
        return sum(r.quality_score for r in successful) / len(successful)

    def baseline_success_rate(self) -> float:
        """Success rate for baseline runs."""
        if not self.baseline_runs:
            return 0.0
        return sum(1 for r in self.baseline_runs if r.success) / len(self.baseline_runs)

    def multi_agent_success_rate(self) -> float:
        """Success rate for multi-agent runs."""
        if not self.multi_agent_runs:
            return 0.0
        return (
            sum(1 for r in self.multi_agent_runs if r.success)
            / len(self.multi_agent_runs)
        )

    def latency_difference_percent(self) -> float:
        """Percent difference in latency (positive = multi-agent slower)."""
        baseline = self.baseline_avg_latency()
        multi = self.multi_agent_avg_latency()
        if baseline == 0:
            return 0.0
        return ((multi - baseline) / baseline) * 100

    def quality_difference_percent(self) -> float:
        """Percent difference in quality (positive = multi-agent better)."""
        baseline = self.baseline_avg_quality()
        multi = self.multi_agent_avg_quality()
        if baseline == 0:
            return 0.0
        return ((multi - baseline) / baseline) * 100

    def cost_difference_usd(self) -> float | None:
        """Difference in cost between modes."""
        baseline_costs = [
            r.cost_usd for r in self.baseline_runs if r.cost_usd is not None
        ]
        multi_costs = [r.cost_usd for r in self.multi_agent_runs if r.cost_usd is not None]

        if not baseline_costs or not multi_costs:
            return None

        baseline_avg = sum(baseline_costs) / len(baseline_costs)
        multi_avg = sum(multi_costs) / len(multi_costs)

        return multi_avg - baseline_avg


class BenchmarkClient:
    """Execute benchmark runs and collect metrics."""

    def __init__(self):
        self.settings = get_settings()

    def run_baseline(self, query: str) -> BenchmarkRun:
        """Execute baseline (single-agent) benchmark run."""
        
        llm = LLMClient(
            api_key=self.settings.openai_api_key,
            model=self.settings.openai_model,
        )

        started = time.perf_counter()
        
        try:
            response = llm.complete(
                system_prompt="You are a concise research assistant.",
                user_prompt=(
                    f"Query: {query}\n\n"
                    "Provide a concise, informative summary and answer."
                ),
            )
            
            latency = time.perf_counter() - started
            
            # Calculate quality metrics
            quality = calculate_quality_metrics(
                research_notes=None,  # Baseline doesn't do research
                analysis_notes=None,
                final_answer=response.content,
                sources_count=0,
                input_tokens=response.input_tokens,
                output_tokens=response.output_tokens,
            )

            return BenchmarkRun(
                query=query,
                mode="baseline",
                latency_seconds=latency,
                input_tokens=response.input_tokens,
                output_tokens=response.output_tokens,
                total_tokens=(response.input_tokens or 0) + (response.output_tokens or 0),
                cost_usd=response.cost_usd,
                quality_score=quality.average(),
                research_completeness=quality.research_completeness,
                analysis_depth=quality.analysis_depth,
                answer_structure=quality.answer_structure,
                source_coverage=quality.source_coverage,
                token_efficiency=quality.token_efficiency,
                answer=response.content,
                success=True,
            )

        except Exception as e:
            return BenchmarkRun(
                query=query,
                mode="baseline",
                latency_seconds=time.perf_counter() - started,
                answer=None,
                error=str(e),
                success=False,
            )

    def run_multi_agent(self, query: str) -> BenchmarkRun:
        """Execute multi-agent benchmark run."""
        
        started = time.perf_counter()
        
        try:
            state = ResearchState(request=ResearchQuery(query=query))
            workflow = MultiAgentWorkflow()
            result = workflow.run(state)
            
            latency = time.perf_counter() - started
            
            # Extract token counts from trace
            total_tokens = 0
            input_tokens = 0
            output_tokens = 0
            for event in result.trace:
                if event.get("name") == "span" and event.get("payload", {}).get("name") == "llm_completion":
                    payload = event.get("payload", {})
                    outputs = payload.get("outputs", {})
                    input_tokens += outputs.get("input_tokens", 0) or 0
                    output_tokens += outputs.get("output_tokens", 0) or 0
            
            total_tokens = input_tokens + output_tokens
            
            # Calculate quality metrics
            quality = calculate_quality_metrics(
                research_notes=result.research_notes,
                analysis_notes=result.analysis_notes,
                final_answer=result.final_answer,
                sources_count=len(result.sources),
                input_tokens=input_tokens if input_tokens > 0 else None,
                output_tokens=output_tokens if output_tokens > 0 else None,
            )

            # Extract agents executed from trace
            agents_executed = []
            for event in result.trace:
                if event.get("name") == "span":
                    span_name = event.get("payload", {}).get("name")
                    if span_name in ["researcher", "analyst", "writer"]:
                        if span_name not in agents_executed:
                            agents_executed.append(span_name)

            return BenchmarkRun(
                query=query,
                mode="multi-agent",
                latency_seconds=latency,
                input_tokens=input_tokens if input_tokens > 0 else None,
                output_tokens=output_tokens if output_tokens > 0 else None,
                total_tokens=total_tokens if total_tokens > 0 else None,
                cost_usd=None,
                iterations=result.iteration,
                agents_executed=agents_executed,
                sources_count=len(result.sources),
                quality_score=quality.average(),
                research_completeness=quality.research_completeness,
                analysis_depth=quality.analysis_depth,
                answer_structure=quality.answer_structure,
                source_coverage=quality.source_coverage,
                token_efficiency=quality.token_efficiency,
                answer=result.final_answer,
                success=len(result.errors) == 0,
            )

        except Exception as e:
            return BenchmarkRun(
                query=query,
                mode="multi-agent",
                latency_seconds=time.perf_counter() - started,
                answer=None,
                error=str(e),
                success=False,
            )

    async def run_concurrent_baseline(self, queries: list[str], max_workers: int = 3) -> list[BenchmarkRun]:
        """Run multiple baseline queries concurrently."""
        
        results = []
        semaphore = asyncio.Semaphore(max_workers)
        
        async def bounded_baseline(query: str) -> BenchmarkRun:
            async with semaphore:
                # Run in thread to avoid blocking
                loop = asyncio.get_event_loop()
                return await loop.run_in_executor(None, self.run_baseline, query)
        
        tasks = [bounded_baseline(q) for q in queries]
        results = await asyncio.gather(*tasks)
        return results

    async def run_concurrent_multi_agent(self, queries: list[str], max_workers: int = 3) -> list[BenchmarkRun]:
        """Run multiple multi-agent queries concurrently."""
        
        results = []
        semaphore = asyncio.Semaphore(max_workers)
        
        async def bounded_multi_agent(query: str) -> BenchmarkRun:
            async with semaphore:
                # Run in thread to avoid blocking
                loop = asyncio.get_event_loop()
                return await loop.run_in_executor(None, self.run_multi_agent, query)
        
        tasks = [bounded_multi_agent(q) for q in queries]
        results = await asyncio.gather(*tasks)
        return results

    def run_benchmark_suite(
        self,
        queries: list[str],
        modes: list[str] = ["baseline", "multi-agent"],
        runs_per_query: int = 1,
        concurrent: bool = False,
        max_workers: int = 3,
    ) -> BenchmarkComparison:
        """Run full benchmark suite comparing modes."""
        
        comparison = BenchmarkComparison(query=" | ".join(queries))
        
        for query in queries:
            if concurrent:
                if "baseline" in modes:
                    baseline_results = asyncio.run(
                        self.run_concurrent_baseline([query] * runs_per_query, max_workers)
                    )
                    comparison.baseline_runs.extend(baseline_results)
                
                if "multi-agent" in modes:
                    multi_results = asyncio.run(
                        self.run_concurrent_multi_agent([query] * runs_per_query, max_workers)
                    )
                    comparison.multi_agent_runs.extend(multi_results)
            else:
                if "baseline" in modes:
                    for _ in range(runs_per_query):
                        comparison.baseline_runs.append(self.run_baseline(query))
                
                if "multi-agent" in modes:
                    for _ in range(runs_per_query):
                        comparison.multi_agent_runs.append(self.run_multi_agent(query))
        
        return comparison
