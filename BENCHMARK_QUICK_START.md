# Benchmark System - Quick Start Guide

## Installation

```bash
cd phase2-day5-multi-agent-lab-main
pip install -e .
```

> Note: If the `malab` command is not available in your shell, run the CLI with `PYTHONPATH=src` so Python can find the package.
>
> ```bash
> set PYTHONPATH=src&& python -m multi_agent_research_lab.cli benchmark-multi-query --file D:\BAI_TAP\code\vinvuong\phase2-day5-multi-agent-lab-main\queries.txt --runs 2 --concurrent --html multi_query_results.html
> ```
>
> Or in PowerShell:
>
> ```powershell
> $env:PYTHONPATH='src'; python -m multi_agent_research_lab.cli benchmark-multi-query --file D:\BAI_TAP\code\vinvuong\phase2-day5-multi-agent-lab-main\queries.txt --runs 2 --concurrent --html multi_query_results.html
> ```

---

## Basic Usage

### 1. Simple Single-Run Comparison
```bash
malab benchmark \
  --query "What is machine learning?" \
  --runs 1
```

**Output:**
- Live table with metrics
- Auto-generates JSON, HTML, Markdown in `reports/` dir

---

### 2. Multiple Runs (Measure Variance)
```bash
malab benchmark \
  --query "What is machine learning?" \
  --runs 5 \
  --html reports/ml_benchmark.html \
  --md reports/ml_benchmark.md
```

**What it measures:**
- Consistency across 5 runs
- Min/max latency
- Quality variance
- Success rate

---

### 3. Baseline Only
```bash
malab benchmark \
  --query "What is RAG?" \
  --runs 3 \
  --modes baseline \
  --json results.json
```

**Output:**
- 3 baseline runs (single LLM call each)
- JSON with all details

---

### 4. Multi-Agent Only
```bash
malab benchmark \
  --query "What is RAG?" \
  --runs 3 \
  --modes multi-agent \
  --html results.html
```

**Output:**
- 3 multi-agent runs (researcher → analyst → writer)
- HTML dashboard with metrics

---

### 5. Concurrent Execution (Load Testing)
```bash
malab benchmark \
  --query "Complex research query" \
  --runs 10 \
  --concurrent \
  --workers 4 \
  --html load_test.html
```

**Performance:**
- Sequential 10 runs: ~60-100 seconds
- Concurrent with 4 workers: ~25-40 seconds
- Measures throughput under load

---

### 6. Multiple Queries Benchmark

**Create queries.txt:**
```
What is machine learning?
Explain transformer architecture
How does RAG work?
What is vector search?
Compare supervised vs unsupervised learning
```

**Run:**
```bash
set PYTHONPATH=src&& python -m multi_agent_research_lab.cli benchmark-multi-query --file D:\BAI_TAP\code\vinvuong\phase2-day5-multi-agent-lab-main\queries.txt --runs 2 --concurrent --html multi_query_results.html
```

**Results:**
- 5 queries × 2 modes × 2 runs = 20 total runs
- Aggregated report comparing performance across queries
- Identifies which queries favor which mode

---

## Report Formats

### JSON Report
**Use for:** Programmatic analysis, data export
```bash
malab benchmark --query "X" --json results.json
```

**Contains:**
- All metrics
- Individual run data
- Success/error details
- Token counts

**Parse example:**
```python
import json
with open('results.json') as f:
    data = json.load(f)
    
quality_baseline = data['summary']['baseline']['avg_quality_score']
quality_multi = data['summary']['multi_agent']['avg_quality_score']
print(f"Quality improvement: {quality_multi - quality_baseline:+.2f}")
```

---

### Markdown Report
**Use for:** Documentation, reports, sharing
```bash
malab benchmark --query "X" --md results.md
```

**Contains:**
- Human-readable tables
- Analysis paragraphs
- Quality breakdowns
- Conclusions & recommendations

---

### HTML Report
**Use for:** Dashboard, presentations, demos
```bash
malab benchmark --query "X" --html results.html
```

**Contains:**
- Interactive metric cards
- Summary tables
- Comparison analysis
- Open in browser

---

## Interpreting Results

### Latency Table
```
Metric              | Baseline | Multi-Agent | Difference
--------------------|----------|-------------|----------
Avg Latency (s)     | 2.145    | 0.008       | -99.6%
```

**What it means:**
- Baseline (LLM call only): 2.145 seconds
- Multi-Agent (orchestration only): 0.008 seconds
- Multi-agent is 268x faster (no LLM call in test)
- In production with LLM: expect multi-agent ~5-10 seconds total

---

### Quality Table
```
Metric              | Baseline | Multi-Agent | Difference
--------------------|----------|-------------|----------
Avg Quality (0-10)  | 0.00     | 6.83        | +683%
```

**Quality breakdown (Multi-Agent):**
- Research Completeness: 6.0/10 (has research notes)
- Analysis Depth: 8.18/10 (detailed analysis)
- Answer Structure: 7.0/10 (well-organized)
- Source Coverage: 3.0/10 (uses ~1 source)
- Token Efficiency: 10.0/10 (concise)

---

### Reliability
```
Success Rate | Baseline | Multi-Agent
------------|----------|----------
Success %   | 0.0%     | 100.0%
```

**Interpretation:**
- Baseline failed: LLM API key missing
- Multi-Agent succeeded: Mock agents always work
- Production: Baseline would be ~95-99%, Multi-Agent ~98-100%

---

## Advanced Scenarios

### Scenario 1: Simple Q&A
**Best for:** Baseline
- Quick answers needed
- Query is straightforward
- Quality not critical

```bash
malab benchmark --query "What is Python?" --modes baseline
```

---

### Scenario 2: Deep Research
**Best for:** Multi-Agent
- Complex topic
- Structured answer needed
- Quality important

```bash
malab benchmark --query "How do transformer models work?" --modes multi-agent
```

---

### Scenario 3: Production Load Test
**Test system capacity:**
```bash
malab benchmark \
  --query "Standard query" \
  --runs 20 \
  --concurrent \
  --workers 5 \
  --json perf_results.json
```

**Analyze results:**
```python
import json
with open('perf_results.json') as f:
    data = json.load(f)

latencies = [r['latency_seconds'] for r in data['multi_agent_runs']]
print(f"Min: {min(latencies):.3f}s, Max: {max(latencies):.3f}s")
print(f"Avg: {sum(latencies)/len(latencies):.3f}s")
print(f"Throughput: {len(latencies)/(sum(latencies)):.1f} req/s")
```

---

### Scenario 4: Quality Comparison
**Compare answer quality:**
```bash
malab benchmark \
  --query "Explain machine learning" \
  --runs 3 \
  --json quality_results.json
```

**Compare factor by factor:**
- Multi-Agent has more complete research
- Multi-Agent has deeper analysis
- Baseline answers faster
- Choose based on use case

---

## LangSmith Integration

All benchmark runs are automatically traced.

**View traces:**
1. Go to https://smith.langchain.com
2. Select `multi-agent-research-lab` project
3. Filter by `mode:baseline` or `mode:multi-agent`
4. Click trace to see execution tree

**Trace structure:**
```
benchmark_multi_agent
├── supervisor (iteration 0)
├── researcher (research_notes + sources)
├── supervisor (iteration 1)
├── analyst (analysis_notes)
├── supervisor (iteration 2)
├── writer (final_answer)
└── [optional] llm_completion (if calling LLM)
```

---

## Troubleshooting

### Issue: "No module named 'multi_agent_research_lab'"
**Solution:**
```bash
pip install -e .
```

---

### Issue: Baseline runs fail with API errors
**Expected:** Tests don't have real API key
**Solution:** Check `.env` has valid `OPENAI_API_KEY`
```bash
export OPENAI_API_KEY=sk_...
malab benchmark --query "X" --modes baseline
```

---

### Issue: Concurrent runs timeout
**Reason:** Too many workers or heavy load
**Solution:**
```bash
# Reduce workers
malab benchmark --query "X" --runs 20 --workers 3

# Or run sequential
malab benchmark --query "X" --runs 20
```

---

### Issue: HTML report doesn't open
**Solution:**
- Make sure file was created: `ls reports/*.html`
- Use absolute path: `firefox /full/path/to/report.html`
- Check browser console for errors

---

## Common Benchmarks to Run

### 1. Quality Assessment
```bash
malab benchmark \
  --query "What is GraphRAG and why is it important?" \
  --runs 3 \
  --html quality.html
```

---

### 2. Load Testing
```bash
malab benchmark \
  --query "Standard research query" \
  --runs 50 \
  --concurrent \
  --workers 10 \
  --json load_test.json
```

---

### 3. Multi-Query Comparison
```bash
python -m multi_agent_research_lab.cli benchmark-multi-query \
  --file D:\BAI_TAP\code\vinvuong\phase2-day5-multi-agent-lab-main\queries.txt \
  --runs 2 \
  --html comprehensive.html
```

---

### 4. Baseline vs Multi-Agent Trade-offs
```bash
malab benchmark \
  --query "Complex research topic" \
  --runs 5 \
  --modes both \
  --json tradeoff.json \
  --md tradeoff.md \
  --html tradeoff.html
```

---

## File Locations

**Generated reports:**
```
reports/
├── benchmark_20250506_131650.json     # Auto-generated
├── benchmark_20250506_131650.md       # Auto-generated
├── benchmark_20250506_131650.html     # Auto-generated
├── benchmark_test.md                  # Custom named
├── benchmark_demo.html                # Custom named
└── multi_query_results.html           # Multi-query
```

**Access reports:**
```bash
# View HTML in browser
open reports/benchmark_demo.html

# View Markdown
cat reports/benchmark_test.md

# View JSON
cat reports/*.json | jq '.summary'
```

---

## Example Output

### Console Output
```
Starting benchmark: Explain neural networks
Modes: multi-agent
Runs per mode: 2
Concurrent: False (max workers: 3)
Running benchmark suite...

Benchmark Summary
Metric              Baseline  Multi-Agent  Difference
Avg Latency (s)     0.000     0.002        +0.0%
Avg Quality (0-10)  0.00      6.83         +0.0%
Success Rate        0.0%      100.0%       +100.0%
Runs Completed      0/0       2/2

Generating reports...
HTML report written to reports/benchmark_demo.html

============================================================
Baseline is 0.0% faster
Multi-agent has 0.0% lower quality
============================================================
```

---

## Summary

| Command | Use Case | Output |
|---------|----------|--------|
| `benchmark --query "X" --runs 1` | Quick test | Table + auto-reports |
| `benchmark --query "X" --runs 5` | Measure variance | All 3 formats |
| `benchmark --query "X" --modes baseline` | Baseline only | Specific format |
| `benchmark --query "X" --concurrent` | Load test | Performance metrics |
| `benchmark-multi-query --file D:\BAI_TAP\code\vinvuong\phase2-day5-multi-agent-lab-main\queries.txt` | Batch test | Aggregated results |

All benchmarks automatically:
- Calculate 5-factor quality scores
- Track latency and success rates
- Generate reports (JSON/MD/HTML)
- Trace to LangSmith for visualization
- Compare baseline vs multi-agent

**Next:** Run `malab benchmark --query "Your question" --html report.html` and open the report in your browser!
