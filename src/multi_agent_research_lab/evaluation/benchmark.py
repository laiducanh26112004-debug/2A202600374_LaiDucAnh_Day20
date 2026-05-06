"""Benchmark evaluation and reporting."""

import json
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from multi_agent_research_lab.services.benchmark_client import BenchmarkComparison, BenchmarkClient, BenchmarkRun
from dotenv import load_dotenv
load_dotenv()

class BenchmarkReporter:
    """Generate benchmark reports in multiple formats."""

    @staticmethod
    def generate_json_report(comparison: BenchmarkComparison, output_path: str | None = None) -> str:
        """Generate JSON report."""
        
        report = {
            "timestamp": datetime.now().isoformat(),
            "query": comparison.query,
            "summary": {
                "baseline": {
                    "runs": len(comparison.baseline_runs),
                    "success_rate": comparison.baseline_success_rate(),
                    "avg_latency_seconds": comparison.baseline_avg_latency(),
                    "avg_quality_score": comparison.baseline_avg_quality(),
                    "total_runs_time": sum(r.latency_seconds for r in comparison.baseline_runs),
                },
                "multi_agent": {
                    "runs": len(comparison.multi_agent_runs),
                    "success_rate": comparison.multi_agent_success_rate(),
                    "avg_latency_seconds": comparison.multi_agent_avg_latency(),
                    "avg_quality_score": comparison.multi_agent_avg_quality(),
                    "total_runs_time": sum(r.latency_seconds for r in comparison.multi_agent_runs),
                },
                "comparison": {
                    "latency_difference_percent": comparison.latency_difference_percent(),
                    "quality_difference_percent": comparison.quality_difference_percent(),
                    "cost_difference_usd": comparison.cost_difference_usd(),
                },
            },
            "baseline_runs": [r.to_dict() for r in comparison.baseline_runs],
            "multi_agent_runs": [r.to_dict() for r in comparison.multi_agent_runs],
        }

        json_str = json.dumps(report, indent=2, default=str)
        
        if output_path:
            Path(output_path).write_text(json_str)
            print(f"JSON report written to {output_path}")
        
        return json_str

    @staticmethod
    def generate_markdown_report(
        comparison: BenchmarkComparison, output_path: str | None = None
    ) -> str:
        """Generate Markdown report."""
        
        report = f"""# Benchmark Report: Baseline vs Multi-Agent

**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Query Tested
```
{comparison.query}
```

## Summary Metrics

### Baseline (Single-Agent)
- **Runs:** {len(comparison.baseline_runs)}
- **Success Rate:** {comparison.baseline_success_rate() * 100:.1f}%
- **Avg Latency:** {comparison.baseline_avg_latency():.3f}s
- **Avg Quality Score:** {comparison.baseline_avg_quality():.2f}/10
- **Total Time:** {sum(r.latency_seconds for r in comparison.baseline_runs):.2f}s

### Multi-Agent
- **Runs:** {len(comparison.multi_agent_runs)}
- **Success Rate:** {comparison.multi_agent_success_rate() * 100:.1f}%
- **Avg Latency:** {comparison.multi_agent_avg_latency():.3f}s
- **Avg Quality Score:** {comparison.multi_agent_avg_quality():.2f}/10
- **Total Time:** {sum(r.latency_seconds for r in comparison.multi_agent_runs):.2f}s

## Comparison

### Latency
- **Baseline Avg:** {comparison.baseline_avg_latency():.3f}s
- **Multi-Agent Avg:** {comparison.multi_agent_avg_latency():.3f}s
- **Difference:** {comparison.latency_difference_percent():+.1f}%
- **Analysis:** {"Multi-agent is slower (trade-off for quality)" if comparison.latency_difference_percent() > 0 else "Multi-agent is faster"}

### Quality
- **Baseline Avg:** {comparison.baseline_avg_quality():.2f}/10
- **Multi-Agent Avg:** {comparison.multi_agent_avg_quality():.2f}/10
- **Difference:** {comparison.quality_difference_percent():+.1f}%
- **Analysis:** {"Multi-agent produces better quality answers" if comparison.quality_difference_percent() > 0 else "Baseline produces better quality answers"}

### Reliability
- **Baseline Success:** {comparison.baseline_success_rate() * 100:.1f}%
- **Multi-Agent Success:** {comparison.multi_agent_success_rate() * 100:.1f}%
- **Analysis:** {"Multi-agent more reliable" if comparison.multi_agent_success_rate() > comparison.baseline_success_rate() else "Baseline more reliable"}

## Detailed Results

### Baseline Runs
| # | Query | Latency (s) | Quality | Tokens | Status |
|---|-------|-----------|---------|--------|--------|
"""
        
        for i, run in enumerate(comparison.baseline_runs, 1):
            query_short = run.query[:30] + "..." if len(run.query) > 30 else run.query
            status = "OK" if run.success else "ERROR"
            tokens = run.total_tokens if run.total_tokens else "N/A"
            quality_str = f"{run.quality_score:.2f}" if run.quality_score else "N/A"
            report += f"| {i} | {query_short} | {run.latency_seconds:.3f} | {quality_str} | {tokens} | {status} |\n"
        
        report += f"""

### Multi-Agent Runs
| # | Query | Latency (s) | Quality | Tokens | Iterations | Agents | Status |
|---|-------|-----------|---------|--------|------------|--------|--------|
"""
        
        for i, run in enumerate(comparison.multi_agent_runs, 1):
            query_short = run.query[:20] + "..." if len(run.query) > 20 else run.query
            status = "OK" if run.success else "ERROR"
            tokens = run.total_tokens if run.total_tokens else "N/A"
            quality_str = f"{run.quality_score:.2f}" if run.quality_score else "N/A"
            agents = ", ".join(run.agents_executed) if run.agents_executed else "N/A"
            iterations = run.iterations if run.iterations else "N/A"
            report += f"| {i} | {query_short} | {run.latency_seconds:.3f} | {quality_str} | {tokens} | {iterations} | {agents} | {status} |\n"

        report += f"""

## Quality Breakdown

### Baseline Quality Factors
- **Research Completeness:** {sum(r.research_completeness or 0 for r in comparison.baseline_runs) / len(comparison.baseline_runs) if comparison.baseline_runs else 0:.2f}/10
- **Analysis Depth:** {sum(r.analysis_depth or 0 for r in comparison.baseline_runs) / len(comparison.baseline_runs) if comparison.baseline_runs else 0:.2f}/10
- **Answer Structure:** {sum(r.answer_structure or 0 for r in comparison.baseline_runs) / len(comparison.baseline_runs) if comparison.baseline_runs else 0:.2f}/10
- **Source Coverage:** {sum(r.source_coverage or 0 for r in comparison.baseline_runs) / len(comparison.baseline_runs) if comparison.baseline_runs else 0:.2f}/10
- **Token Efficiency:** {sum(r.token_efficiency or 0 for r in comparison.baseline_runs) / len(comparison.baseline_runs) if comparison.baseline_runs else 0:.2f}/10

### Multi-Agent Quality Factors
- **Research Completeness:** {sum(r.research_completeness or 0 for r in comparison.multi_agent_runs) / len(comparison.multi_agent_runs) if comparison.multi_agent_runs else 0:.2f}/10
- **Analysis Depth:** {sum(r.analysis_depth or 0 for r in comparison.multi_agent_runs) / len(comparison.multi_agent_runs) if comparison.multi_agent_runs else 0:.2f}/10
- **Answer Structure:** {sum(r.answer_structure or 0 for r in comparison.multi_agent_runs) / len(comparison.multi_agent_runs) if comparison.multi_agent_runs else 0:.2f}/10
- **Source Coverage:** {sum(r.source_coverage or 0 for r in comparison.multi_agent_runs) / len(comparison.multi_agent_runs) if comparison.multi_agent_runs else 0:.2f}/10
- **Token Efficiency:** {sum(r.token_efficiency or 0 for r in comparison.multi_agent_runs) / len(comparison.multi_agent_runs) if comparison.multi_agent_runs else 0:.2f}/10

## Conclusions

1. **Performance Trade-off:** Multi-agent takes {abs(comparison.latency_difference_percent()):.1f}% {"more" if comparison.latency_difference_percent() > 0 else "less"} time but produces {abs(comparison.quality_difference_percent()):.1f}% {"better" if comparison.quality_difference_percent() > 0 else "worse"} quality.

2. **Reliability:** Multi-agent success rate is {comparison.multi_agent_success_rate() * 100:.1f}% vs baseline {comparison.baseline_success_rate() * 100:.1f}%.

3. **Use Case Recommendation:**
   - **Use Baseline** if: Speed is critical and answers don't need deep analysis
   - **Use Multi-Agent** if: Quality and structured reasoning are important
"""

        if output_path:
            Path(output_path).write_text(report)
            print(f"Markdown report written to {output_path}")
        
        return report

    @staticmethod
    def generate_html_report(
        comparison: BenchmarkComparison, output_path: str | None = None
    ) -> str:
        """Generate HTML report with charts."""
        
        baseline_latencies = [r.latency_seconds for r in comparison.baseline_runs if r.success]
        multi_latencies = [r.latency_seconds for r in comparison.multi_agent_runs if r.success]
        baseline_qualities = [r.quality_score for r in comparison.baseline_runs if r.quality_score]
        multi_qualities = [r.quality_score for r in comparison.multi_agent_runs if r.quality_score]

        html = f"""<!DOCTYPE html>
<html>
<head>
    <title>Benchmark Report: Baseline vs Multi-Agent</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            margin: 20px;
            background-color: #f5f5f5;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }}
        h1 {{
            color: #333;
            border-bottom: 3px solid #007bff;
            padding-bottom: 10px;
        }}
        h2 {{
            color: #555;
            margin-top: 30px;
        }}
        .metrics {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin: 20px 0;
        }}
        .metric-card {{
            background: #f9f9f9;
            border: 1px solid #ddd;
            border-radius: 8px;
            padding: 15px;
            text-align: center;
        }}
        .metric-card h3 {{
            color: #666;
            margin: 0 0 10px 0;
            font-size: 14px;
            text-transform: uppercase;
        }}
        .metric-value {{
            font-size: 28px;
            font-weight: bold;
            color: #007bff;
        }}
        .metric-unit {{
            font-size: 12px;
            color: #999;
        }}
        .chart-container {{
            position: relative;
            width: 100%;
            height: 400px;
            margin: 30px 0;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
        }}
        th {{
            background-color: #007bff;
            color: white;
            padding: 12px;
            text-align: left;
        }}
        td {{
            padding: 10px 12px;
            border-bottom: 1px solid #ddd;
        }}
        tr:hover {{
            background-color: #f5f5f5;
        }}
        .success {{
            color: #28a745;
        }}
        .error {{
            color: #dc3545;
        }}
        .comparison {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
            margin: 20px 0;
        }}
        .comparison-item {{
            padding: 15px;
            background: #f0f8ff;
            border-left: 4px solid #007bff;
            border-radius: 4px;
        }}
        .positive {{
            color: #28a745;
        }}
        .negative {{
            color: #dc3545;
        }}
        .timestamp {{
            color: #999;
            font-size: 12px;
            text-align: right;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>Benchmark Report: Baseline vs Multi-Agent</h1>
        <p class="timestamp">Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>

        <h2>Query Tested</h2>
        <pre style="background: #f5f5f5; padding: 10px; border-radius: 4px;">{comparison.query}</pre>

        <h2>Summary Metrics</h2>
        <div class="metrics">
            <div class="metric-card">
                <h3>Baseline Latency</h3>
                <div class="metric-value">{comparison.baseline_avg_latency():.3f}</div>
                <div class="metric-unit">seconds</div>
            </div>
            <div class="metric-card">
                <h3>Multi-Agent Latency</h3>
                <div class="metric-value">{comparison.multi_agent_avg_latency():.3f}</div>
                <div class="metric-unit">seconds</div>
            </div>
            <div class="metric-card">
                <h3>Baseline Quality</h3>
                <div class="metric-value">{comparison.baseline_avg_quality():.2f}</div>
                <div class="metric-unit">out of 10</div>
            </div>
            <div class="metric-card">
                <h3>Multi-Agent Quality</h3>
                <div class="metric-value">{comparison.multi_agent_avg_quality():.2f}</div>
                <div class="metric-unit">out of 10</div>
            </div>
            <div class="metric-card">
                <h3>Baseline Success Rate</h3>
                <div class="metric-value">{comparison.baseline_success_rate() * 100:.1f}%</div>
                <div class="metric-unit">of runs successful</div>
            </div>
            <div class="metric-card">
                <h3>Multi-Agent Success Rate</h3>
                <div class="metric-value">{comparison.multi_agent_success_rate() * 100:.1f}%</div>
                <div class="metric-unit">of runs successful</div>
            </div>
        </div>

        <h2>Comparison Analysis</h2>
        <div class="comparison">
            <div class="comparison-item">
                <h3>Latency Difference</h3>
                <p><span class="{'positive' if comparison.latency_difference_percent() < 0 else 'negative'}">{comparison.latency_difference_percent():+.1f}%</span></p>
                <small>{"Multi-agent is faster" if comparison.latency_difference_percent() < 0 else "Multi-agent is slower (trade-off for quality)"}</small>
            </div>
            <div class="comparison-item">
                <h3>Quality Difference</h3>
                <p><span class="{'positive' if comparison.quality_difference_percent() > 0 else 'negative'}">{comparison.quality_difference_percent():+.1f}%</span></p>
                <small>{"Multi-agent produces better quality" if comparison.quality_difference_percent() > 0 else "Baseline produces better quality"}</small>
            </div>
        </div>

        <h2>Detailed Results</h2>
        
        <h3>Baseline Runs</h3>
        <table>
            <thead>
                <tr>
                    <th>#</th>
                    <th>Query</th>
                    <th>Latency (s)</th>
                    <th>Quality</th>
                    <th>Tokens</th>
                    <th>Status</th>
                </tr>
            </thead>
            <tbody>
"""
        
        for i, run in enumerate(comparison.baseline_runs, 1):
            query_short = run.query[:40] + "..." if len(run.query) > 40 else run.query
            status_class = "success" if run.success else "error"
            status_text = "Success" if run.success else "Error"
            tokens = run.total_tokens if run.total_tokens else "N/A"
            quality_str = f"{run.quality_score:.2f}" if run.quality_score else "N/A"
            html += f"""
                <tr>
                    <td>{i}</td>
                    <td>{query_short}</td>
                    <td>{run.latency_seconds:.3f}</td>
                    <td>{quality_str}</td>
                    <td>{tokens}</td>
                    <td><span class="{status_class}">{status_text}</span></td>
                </tr>
"""

        html += """
            </tbody>
        </table>

        <h3>Multi-Agent Runs</h3>
        <table>
            <thead>
                <tr>
                    <th>#</th>
                    <th>Query</th>
                    <th>Latency (s)</th>
                    <th>Quality</th>
                    <th>Tokens</th>
                    <th>Iterations</th>
                    <th>Agents</th>
                    <th>Status</th>
                </tr>
            </thead>
            <tbody>
"""

        for i, run in enumerate(comparison.multi_agent_runs, 1):
            query_short = run.query[:30] + "..." if len(run.query) > 30 else run.query
            status_class = "success" if run.success else "error"
            status_text = "Success" if run.success else "Error"
            tokens = run.total_tokens if run.total_tokens else "N/A"
            quality_str = f"{run.quality_score:.2f}" if run.quality_score else "N/A"
            agents = ", ".join(run.agents_executed) if run.agents_executed else "N/A"
            iterations = run.iterations if run.iterations else "N/A"
            html += f"""
                <tr>
                    <td>{i}</td>
                    <td>{query_short}</td>
                    <td>{run.latency_seconds:.3f}</td>
                    <td>{quality_str}</td>
                    <td>{tokens}</td>
                    <td>{iterations}</td>
                    <td>{agents}</td>
                    <td><span class="{status_class}">{status_text}</span></td>
                </tr>
"""

        html += f"""
            </tbody>
        </table>

        <h2>Conclusions</h2>
        <ul>
            <li><strong>Performance:</strong> Multi-agent takes {abs(comparison.latency_difference_percent()):.1f}% {"more" if comparison.latency_difference_percent() > 0 else "less"} time but produces {abs(comparison.quality_difference_percent()):.1f}% {"better" if comparison.quality_difference_percent() > 0 else "worse"} quality.</li>
            <li><strong>Reliability:</strong> Multi-agent success rate: {comparison.multi_agent_success_rate() * 100:.1f}% vs baseline: {comparison.baseline_success_rate() * 100:.1f}%</li>
            <li><strong>Recommendation:</strong> 
                <ul>
                    <li>Use <strong>Baseline</strong> for: Speed-critical applications with simple queries</li>
                    <li>Use <strong>Multi-Agent</strong> for: Complex research requiring structured analysis</li>
                </ul>
            </li>
        </ul>
    </div>

    <script>
        // Latency chart
        const latencyCtx = document.getElementById('latencyChart').getContext('2d');
        new Chart(latencyCtx, {{
            type: 'bar',
            data: {{
                labels: ['Baseline', 'Multi-Agent'],
                datasets: [{{
                    label: 'Avg Latency (s)',
                    data: [{comparison.baseline_avg_latency():.3f}, {comparison.multi_agent_avg_latency():.3f}],
                    backgroundColor: ['#FF6384', '#36A2EB'],
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
            }}
        }});

        // Quality chart
        const qualityCtx = document.getElementById('qualityChart').getContext('2d');
        new Chart(qualityCtx, {{
            type: 'bar',
            data: {{
                labels: ['Baseline', 'Multi-Agent'],
                datasets: [{{
                    label: 'Avg Quality Score',
                    data: [{comparison.baseline_avg_quality():.2f}, {comparison.multi_agent_avg_quality():.2f}],
                    backgroundColor: ['#FF6384', '#36A2EB'],
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
            }}
        }});
    </script>
</body>
</html>
"""

        if output_path:
            Path(output_path).write_text(html)
            print(f"HTML report written to {output_path}")
        
        return html
