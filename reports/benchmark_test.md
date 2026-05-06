# Benchmark Report: Baseline vs Multi-Agent

**Generated:** 2026-05-06 13:16:50

## Query Tested
```
What is machine learning?
```

## Summary Metrics

### Baseline (Single-Agent)
- **Runs:** 2
- **Success Rate:** 0.0%
- **Avg Latency:** 0.000s
- **Avg Quality Score:** 0.00/10
- **Total Time:** 6.01s

### Multi-Agent
- **Runs:** 2
- **Success Rate:** 100.0%
- **Avg Latency:** 0.006s
- **Avg Quality Score:** 6.83/10
- **Total Time:** 0.01s

## Comparison

### Latency
- **Baseline Avg:** 0.000s
- **Multi-Agent Avg:** 0.006s
- **Difference:** +0.0%
- **Analysis:** Multi-agent is faster

### Quality
- **Baseline Avg:** 0.00/10
- **Multi-Agent Avg:** 6.83/10
- **Difference:** +0.0%
- **Analysis:** Baseline produces better quality answers

### Reliability
- **Baseline Success:** 0.0%
- **Multi-Agent Success:** 100.0%
- **Analysis:** Multi-agent more reliable

## Detailed Results

### Baseline Runs
| # | Query | Latency (s) | Quality | Tokens | Status |
|---|-------|-----------|---------|--------|--------|
| 1 | What is machine learning? | 3.006 | N/A | N/A | ERROR |
| 2 | What is machine learning? | 3.006 | N/A | N/A | ERROR |


### Multi-Agent Runs
| # | Query | Latency (s) | Quality | Tokens | Iterations | Agents | Status |
|---|-------|-----------|---------|--------|------------|--------|--------|
| 1 | What is machine lear... | 0.007 | 6.83 | N/A | 3 | researcher, analyst, writer | OK |
| 2 | What is machine lear... | 0.006 | 6.83 | N/A | 3 | researcher, analyst, writer | OK |


## Quality Breakdown

### Baseline Quality Factors
- **Research Completeness:** 0.00/10
- **Analysis Depth:** 0.00/10
- **Answer Structure:** 0.00/10
- **Source Coverage:** 0.00/10
- **Token Efficiency:** 0.00/10

### Multi-Agent Quality Factors
- **Research Completeness:** 6.00/10
- **Analysis Depth:** 8.18/10
- **Answer Structure:** 7.00/10
- **Source Coverage:** 3.00/10
- **Token Efficiency:** 10.00/10

## Conclusions

1. **Performance Trade-off:** Multi-agent takes 0.0% less time but produces 0.0% worse quality.

2. **Reliability:** Multi-agent success rate is 100.0% vs baseline 0.0%.

3. **Use Case Recommendation:**
   - **Use Baseline** if: Speed is critical and answers don't need deep analysis
   - **Use Multi-Agent** if: Quality and structured reasoning are important
