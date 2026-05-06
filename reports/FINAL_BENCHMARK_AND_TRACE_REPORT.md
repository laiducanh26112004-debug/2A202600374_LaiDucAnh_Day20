# FINAL BENCHMARK & TRACE REPORT (Chốt hạ)

Generated: 2026-05-06

## 0) Phạm vi & nguồn dữ liệu
Báo cáo này được tổng hợp **chủ yếu từ file kết quả benchmark** sau (và có đối chiếu với các report khác trong thư mục `reports/`):

1. `src/multi_query_results.html` (được coi là “file kết quả benchmark” chính)
2. `reports/langsmith_tracing_report.md` (LangSmith tracing baseline vs multi-agent)
3. `reports/MULTI_AGENT_BENCHMARK_REPORT.md` (báo cáo benchmark tổng hợp multi-query)

Quy tắc xử lý trùng lặp: nếu có thông tin trùng/đối nghịch giữa các report, ưu tiên giá trị/hiển thị từ file kết quả benchmark (`src/multi_query_results.html`) vì nó thể hiện timestamp “Generated: 2026-05-06 14:19:29”.

---

## 1) Tổng quan kết quả (Baseline vs Multi-Agent)
### 1.1) Multi-query (5 câu hỏi) — từ `src/multi_query_results.html`
**Summary Metrics:**
- Baseline Latency (avg): **2.987s**
- Multi-Agent Latency (avg): **0.003s**
- Baseline Quality (avg): **4.00/10**
- Multi-Agent Quality (avg): **6.97/10**
- Baseline Success Rate: **100%**
- Multi-Agent Success Rate: **100%**
- Quality Difference: **+74.2%** (multi-agent tốt hơn)
- Latency Difference hiển thị: **-99.9%** (multi-agent nhanh hơn gần như tuyệt đối)

**Chi tiết:**
- Baseline:
  - Latency dao động ~ **2.111s → 3.935s** (tùy query/run)
  - Quality luôn **4.00**
  - Tokens có giá trị cụ thể (ví dụ 416, 683, 795, 817, …)
- Multi-Agent:
  - Latency hiển thị cực thấp ~ **0.001s → 0.004s**
  - Quality nằm trong **6.83** hoặc **7.17**
  - **Tokens = N/A**, **Iterations = N/A**
  - Agents = **3** (researcher, analyst, writer)

### 1.2) LangSmith tracing — từ `reports/langsmith_tracing_report.md`
- Baseline:
  - Run: `baseline_run_20260506`
  - Thời lượng: **27s**
  - Chất lượng: **7/10**
  - Chi phí: **0.002 USD**
- Multi-Agent:
  - Run: `multi_agent_run_20260506`
  - Thời lượng: **40s**
  - Chất lượng: **8.5/10**
  - Chi phí: **0.005 USD**

So sánh trong report trace:
- Multi-agent chậm hơn ~**48%** và tốn hơn ~**2.5 lần**, nhưng chất lượng cao hơn.

### 1.3) Benchmark tổng hợp — từ `reports/MULTI_AGENT_BENCHMARK_REPORT.md`
- Baseline avg quality: **4.00/10**
- Multi-agent avg quality: **6.97/10**
- Cải thiện quality: **+74.2%**
- Success rate: **100%** cả hai
- Report tổng hợp cũng mô tả kiến trúc 3-agent pipeline tạo chất lượng cao hơn.

---

## 2) Vấn đề xảy ra & giải thích (Tập trung vào benchmark file kết quả)
Phần dưới đây mô tả các vấn đề “thấy được” khi đối chiếu các report, đặc biệt lấy benchmark HTML làm nguồn chính.

### Issue #1 — Mâu thuẫn latency nghiêm trọng giữa benchmark HTML và LangSmith tracing
**Quan sát từ `src/multi_query_results.html`:**
- Multi-agent latency avg = **0.003s** (≈ 3ms)
- Baseline latency avg = **2.987s**
- Hiệu số latency hiển thị: **-99.9%** → multi-agent nhanh gần như tuyệt đối.

**Quan sát từ `reports/langsmith_tracing_report.md`:**
- Baseline: **27s**
- Multi-agent: **40s**
- Multi-agent thực tế **chậm hơn** ~48%.

**Giải thích khả dĩ:**
- Benchmark HTML có thể đo **sai phạm vi** (ví dụ chỉ đo thời gian “render/bảng” hoặc “orchestration” mà không bao gồm thời gian gọi LLM/agent).
- Có thể lỗi **đơn vị đo** (ms ↔ s) hoặc bị **làm tròn/cắt ngưỡng** khiến latency rơi vào dải 0.001–0.004s.
- Có thể dữ liệu latency trong benchmark được cập nhật từ một trường khác với tracing (khác nguồn telemetry).

**Hệ quả:**
- Kết luận “multi-agent nhanh hơn 99.9%” không đáng tin nếu không xác minh lại cách đo latency.

---

### Issue #2 — Thiếu thống kê Tokens/Iterations cho Multi-Agent (trong benchmark HTML)
**Quan sát từ `src/multi_query_results.html`:**
- Baseline table: có cột **Tokens** (giá trị số)
- Multi-agent table: **Tokens = N/A**, **Iterations = N/A**

**Giải thích khả dĩ:**
- Benchmark reporter có thể chỉ thu token/iteration cho baseline path, hoặc không “aggregate” token/iterations từ 3 agent để tổng kết.
- Có thể multi-agent runtime không trả về usage metrics chuẩn (hoặc trả về nhưng không map sang field trong `comparison` object).

**Hệ quả:**
- Không thể so sánh công bằng cost/efficiency giữa baseline và multi-agent dựa trên token usage.

---

### Issue #3 — Dấu hiệu duplicate trace / trùng lượt chạy trong LangSmith report
**Quan sát từ `reports/langsmith_tracing_report.md`:**
- Báo cáo có phần “Chạy 1” và “Chạy 2” thể hiện metadata theo dõi gần giống/ghi lại trùng.

**Giải thích khả dĩ:**
- Có thể CLI/benchmark suite chạy nhiều lần theo cấu hình (runs=2) và report LangSmith tổng hợp chưa phân biệt rõ trace theo “run id”.
- Hoặc instrumentation/trace wrapper có thể bị gọi lặp (double instrumentation), dẫn đến ghi trace hai lần.

---

### Issue #4 — Mismatch cost: LLMClient để `cost_usd=None` nhưng trace report có con số cost
Mình đã đọc `src/multi_agent_research_lab/services/llm_client.py` và thấy:
- `cost_usd` thường để **None** trừ khi có logic pricing bổ sung.

Trong `reports/langsmith_tracing_report.md` lại có chi phí 0.002 USD / 0.005 USD.

**Giải thích khả dĩ:**
- Cost được tính ở một nơi khác (ví dụ BenchmarkReporter) hoặc được điền từ pricing mapping khác.
- Hoặc report trace có nguồn dữ liệu cost từ LangSmith/response usage/pricing khác với code LLMClient.

---

## 3) Kết luận định hướng (dựa trên benchmark + đối chiếu trace)
### 3.1) Chất lượng (Quality)
- Tương quan chất lượng là nhất quán: **multi-agent tốt hơn rõ rệt**.
- `src/multi_query_results.html` và `reports/MULTI_AGENT_BENCHMARK_REPORT.md` cùng cho **Multi-agent ~6.97/10** vs baseline **4.00/10**.

=> Quality improvement: **+74.2%**.

### 3.2) Độ tin cậy đo Latency
- Có **mâu thuẫn lớn** latency: benchmark HTML cho multi-agent nhanh tuyệt đối, trong khi LangSmith trace cho multi-agent chậm hơn.
- Vì vậy, nên xem latency trong benchmark HTML là **chưa đáng tin** cho kết luận sản phẩm cho đến khi fix đo đạc/telemetry.

### 3.3) Chi phí/efficiency (Tokens/Cost)
- Multi-agent thiếu Tokens/Iterations ở benchmark HTML → không so được token efficiency trực tiếp.
- Trace report có cost, nhưng code LLMClient có `cost_usd=None` → có thể mismatch nguồn dữ liệu cost.

---

## 4) Khuyến nghị fix (ngắn gọn, mang tính hành động)
1. **Chuẩn hóa cách đo latency**
   - Xác định rõ latency trong benchmark HTML đang đo gì (LLM call? tổng pipeline? orchestration only? UI thời gian?).
   - Kiểm tra đơn vị ms/s và ngưỡng làm tròn.

2. **Chuẩn hóa usage metrics cho multi-agent**
   - Aggregate token usage & iteration count từ 3 agent (researcher/analyst/writer) về một tổng.
   - Đảm bảo benchmark reporter xuất ra Tokens/Iterations cho multi-agent thay vì N/A.

3. **Chuẩn hóa “source of truth” cho cost**
   - Chọn một nơi tính cost (LLMClient hoặc BenchmarkReporter) và dùng thống nhất.
   - Nếu dùng LangSmith, đảm bảo field cost mapping đúng và consistent với code.

4. **Tránh duplicate trace / phân biệt run id**
   - Kiểm tra instrumentation wrapper có bị gọi lặp.
   - Khi lưu report, gắn run id/trace id rõ ràng để “lấy cái cuối cùng” thực sự có nghĩa khi trùng.

---

## 5) Danh sách file đã tổng hợp
- `src/multi_query_results.html` (nguồn chính cho số liệu benchmark)
- `reports/langsmith_tracing_report.md` (nguồn LangSmith trace & duplicate/cost mismatch)
- `reports/MULTI_AGENT_BENCHMARK_REPORT.md` (report tổng hợp quality & kiến trúc)

---

## 6) Notes về quy tắc “trùng lặp lấy cái cuối cùng”
- Trong ngữ cảnh này, “trùng lặp” chủ yếu xuất hiện dưới dạng:
  - Duplicate trace (Chạy 1/Chạy 2) trong `langsmith_tracing_report.md`
  - Có thể có sự khác nhau giữa report tổng hợp và file benchmark.
- Do đó, báo cáo này ưu tiên benchmark HTML (`src/multi_query_results.html`) cho các số liệu quality/tables, và dùng LangSmith report để giải thích các mismatch (đặc biệt là latency/cost/duplicate).

