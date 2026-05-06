"""Command-line entrypoint for the lab starter."""

from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from multi_agent_research_lab.core.config import get_settings
from multi_agent_research_lab.core.errors import AgentExecutionError, StudentTodoError
from multi_agent_research_lab.core.schemas import ResearchQuery
from multi_agent_research_lab.core.state import ResearchState
from multi_agent_research_lab.evaluation.benchmark import BenchmarkReporter
from multi_agent_research_lab.graph.workflow import MultiAgentWorkflow
from multi_agent_research_lab.observability.logging import configure_logging
from multi_agent_research_lab.observability.tracing import trace_span
from multi_agent_research_lab.services.benchmark_client import BenchmarkClient
from multi_agent_research_lab.services.llm_client import LLMClient

app = typer.Typer(help="Multi-Agent Research Lab starter CLI")
console = Console()


def _init() -> None:
    settings = get_settings()
    configure_logging(settings.log_level)


def _resolve_queries_file(queries_file: str | None) -> str:
    """Resolve queries file path, checking project root if not found."""
    if queries_file is None:
        project_root = Path(__file__).parent.parent.parent.parent
        return str(project_root / "queries.txt")
    
    # Check if file exists as-is
    path = Path(queries_file).resolve()
    if path.exists():
        return str(path)
    
    # Try in project root
    project_root = Path(__file__).parent.parent.parent.parent
    alt_path = project_root / Path(queries_file).name
    if alt_path.exists():
        return str(alt_path)
    
    # Return original (will fail with clear error message)
    return str(path)


@app.command()
def baseline(
    query: Annotated[str, typer.Option("--query", "-q", help="Research query")],
) -> None:
    """Run a minimal single-agent baseline placeholder."""

    _init()
    settings = get_settings()
    llm = LLMClient(api_key=settings.openai_api_key, model=settings.openai_model)

    baseline_inputs = {
        "query": query,
        "mode": "baseline",
        "llm_model": settings.openai_model,
    }

    with trace_span("baseline", inputs=baseline_inputs) as span:
        try:
            response = llm.complete(
                system_prompt="You are a concise research assistant.",
                user_prompt=(
                    f"Query: {query}\n\n" "Provide a concise, informative summary and answer." 
                ),
            )
            answer = response.content

            # Log outputs
            span["outputs"] = {
                "status": "success",
                "answer": answer[:300],
                "input_tokens": response.input_tokens,
                "output_tokens": response.output_tokens,
            }
        except AgentExecutionError as exc:
            answer = str(exc)
            span["outputs"] = {
                "status": "error",
                "error": str(exc),
            }

    console.print(Panel.fit(answer, title="Single-Agent Baseline"))


@app.command("multi-agent")
def multi_agent(
    query: Annotated[str, typer.Option("--query", "-q", help="Research query")],
) -> None:
    """Run the multi-agent workflow skeleton."""

    _init()

    cli_inputs = {
        "query": query,
        "mode": "multi_agent",
    }

    with trace_span("cli_multi_agent", inputs=cli_inputs) as cli_span:
        try:
            state = ResearchState(request=ResearchQuery(query=query))
            workflow = MultiAgentWorkflow()
            result = workflow.run(state)

            # Log CLI outputs
            cli_span["outputs"] = {
                "status": "success",
                "iterations": result.iteration,
                "final_answer": result.final_answer[:300] if result.final_answer else None,
                "sources": len(result.sources),
                "errors": len(result.errors),
            }

            console.print(result.model_dump_json(indent=2))

        except StudentTodoError as exc:
            cli_span["outputs"] = {
                "status": "student_todo",
                "error": str(exc),
            }
            console.print(Panel.fit(str(exc), title="Expected TODO", style="yellow"))
            raise typer.Exit(code=2) from exc
        except Exception as exc:
            cli_span["error"] = str(exc)
            raise


@app.command("benchmark")
def benchmark(
    query: Annotated[str, typer.Option("--query", "-q", help="Research query to benchmark")] = "What is machine learning?",
    runs: Annotated[int, typer.Option("--runs", "-r", help="Number of runs per mode")] = 1,
    modes: Annotated[str, typer.Option("--modes", "-m", help="Modes to benchmark: 'baseline', 'multi-agent', or 'both'")] = "both",
    concurrent: Annotated[bool, typer.Option("--concurrent", help="Run concurrently")] = False,
    max_workers: Annotated[int, typer.Option("--workers", "-w", help="Max concurrent workers")] = 3,
    output_json: Annotated[str | None, typer.Option("--json", help="Output JSON report path")] = None,
    output_html: Annotated[str | None, typer.Option("--html", help="Output HTML report path")] = None,
    output_md: Annotated[str | None, typer.Option("--md", help="Output Markdown report path")] = None,
) -> None:
    """Run benchmark comparing baseline and multi-agent modes.
    
    Examples:
        # Single run comparison
        malab benchmark --query "What is GraphRAG?" --runs 1
        
        # 5 concurrent runs with HTML report
        malab benchmark --query "Explain transformers" --runs 5 --concurrent --html report.html
        
        # Baseline only, 3 sequential runs
        malab benchmark --query "What is RAG?" --runs 3 --modes baseline
    """
    
    _init()
    
    # Parse modes
    mode_list = []
    if modes.lower() in ["both", "all"]:
        mode_list = ["baseline", "multi-agent"]
    else:
        mode_list = [m.strip() for m in modes.split(",")]
    
    console.print(f"[bold]Starting benchmark:[/bold] {query}")
    console.print(f"[cyan]Modes:[/cyan] {', '.join(mode_list)}")
    console.print(f"[yellow]Runs per mode:[/yellow] {runs}")
    console.print(f"[green]Concurrent:[/green] {concurrent} (max workers: {max_workers})")
    
    # Run benchmark
    client = BenchmarkClient()
    
    console.print("[bold blue]Running benchmark suite...[/bold blue]")
    comparison = client.run_benchmark_suite(
        queries=[query],
        modes=mode_list,
        runs_per_query=runs,
        concurrent=concurrent,
        max_workers=max_workers,
    )
    
    # Display summary table
    table = Table(title="Benchmark Summary")
    table.add_column("Metric", style="cyan")
    table.add_column("Baseline", style="magenta")
    table.add_column("Multi-Agent", style="green")
    table.add_column("Difference", style="yellow")
    
    table.add_row(
        "Avg Latency (s)",
        f"{comparison.baseline_avg_latency():.3f}",
        f"{comparison.multi_agent_avg_latency():.3f}",
        f"{comparison.latency_difference_percent():+.1f}%",
    )
    table.add_row(
        "Avg Quality (0-10)",
        f"{comparison.baseline_avg_quality():.2f}",
        f"{comparison.multi_agent_avg_quality():.2f}",
        f"{comparison.quality_difference_percent():+.1f}%",
    )
    table.add_row(
        "Success Rate",
        f"{comparison.baseline_success_rate() * 100:.1f}%",
        f"{comparison.multi_agent_success_rate() * 100:.1f}%",
        f"{(comparison.multi_agent_success_rate() - comparison.baseline_success_rate()) * 100:+.1f}%",
    )
    table.add_row(
        "Runs Completed",
        f"{len([r for r in comparison.baseline_runs if r.success])}/{len(comparison.baseline_runs)}",
        f"{len([r for r in comparison.multi_agent_runs if r.success])}/{len(comparison.multi_agent_runs)}",
        "",
    )
    
    console.print(table)
    
    # Generate reports
    console.print("[cyan]Generating reports...[/cyan]")
    
    reporter = BenchmarkReporter()
    
    if output_json:
        reporter.generate_json_report(comparison, output_json)
    
    if output_md:
        reporter.generate_markdown_report(comparison, output_md)
    
    if output_html:
        reporter.generate_html_report(comparison, output_html)
    
    # If no specific output, generate all in reports/
    if not output_json and not output_md and not output_html:
        import datetime
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        
        json_path = f"reports/benchmark_{timestamp}.json"
        md_path = f"reports/benchmark_{timestamp}.md"
        html_path = f"reports/benchmark_{timestamp}.html"
        
        reporter.generate_json_report(comparison, json_path)
        reporter.generate_markdown_report(comparison, md_path)
        reporter.generate_html_report(comparison, html_path)
        
        console.print(f"[green]All reports generated in reports/ directory[/green]")
    
    # Print conclusion
    console.print("\n" + "="*60)
    if comparison.quality_difference_percent() > 0:
        console.print(f"[cyan]Multi-agent produces {comparison.quality_difference_percent():.1f}% better quality[/cyan]")
        console.print(f"[yellow]But takes {comparison.latency_difference_percent():.1f}% more time[/yellow]")
    else:
        console.print(f"[green]Baseline is {abs(comparison.latency_difference_percent()):.1f}% faster[/green]")
        console.print(f"[red]Multi-agent has {abs(comparison.quality_difference_percent()):.1f}% lower quality[/red]")
    console.print("="*60 + "\n")


@app.command("benchmark-multi-query")
def benchmark_multi_query(
    queries_file: Annotated[str, typer.Option("--file", "-f", help="File with queries (one per line)")] = None,
    runs: Annotated[int, typer.Option("--runs", "-r", help="Runs per query per mode")] = 1,
    concurrent: Annotated[bool, typer.Option("--concurrent", help="Run concurrently")] = False,
    output_html: Annotated[str, typer.Option("--html", help="Output HTML report")] = "reports/multi_query_benchmark.html",
) -> None:
    """Run benchmark across multiple queries from a file."""
    
    _init()
    
    # Resolve queries file path
    queries_file = _resolve_queries_file(queries_file)
    
    # Read queries
    try:
        with open(queries_file) as f:
            queries = [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        console.print(f"[red]Error: File {queries_file} not found[/red]")
        raise typer.Exit(code=1)
    
    if not queries:
        console.print(f"[red]Error: No queries found in {queries_file}[/red]")
        raise typer.Exit(code=1)
    
    console.print(f"[bold]Multi-Query Benchmark[/bold]")
    console.print(f"[cyan]Queries:[/cyan] {len(queries)}")
    console.print(f"[cyan]Runs per query:[/cyan] {runs}")
    console.print(f"[cyan]Concurrent:[/cyan] {concurrent}")
    
    # Run benchmark
    client = BenchmarkClient()
    
    console.print("[bold blue]Running benchmark suite...[/bold blue]")
    comparison = client.run_benchmark_suite(
        queries=queries,
        modes=["baseline", "multi-agent"],
        runs_per_query=runs,
        concurrent=concurrent,
        max_workers=3,
    )
    
    # Generate report
    console.print(f"[cyan]Generating HTML report to {output_html}...[/cyan]")
    reporter = BenchmarkReporter()
    reporter.generate_html_report(comparison, output_html)
    
    # Summary
    console.print(f"[green]Benchmark complete![/green]")
    console.print(f"Total runs: {len(comparison.baseline_runs) + len(comparison.multi_agent_runs)}")
    console.print(f"Baseline avg quality: {comparison.baseline_avg_quality():.2f}/10")
    console.print(f"Multi-agent avg quality: {comparison.multi_agent_avg_quality():.2f}/10")
    console.print(f"Quality improvement: {comparison.quality_difference_percent():+.1f}%\n")


if __name__ == "__main__":
    app()
