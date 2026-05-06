# Design Template

## Problem

Xây dựng một trợ lý nghiên cứu tự động có khả năng nhận câu hỏi kỹ thuật, tìm nguồn tham khảo, phân tích nội dung và viết câu trả lời chất lượng cao.

## Why multi-agent?

Single-agent thường xử lý tách rời mỗi bước trong một mô hình duy nhất, dẫn đến khó bảo trì và giảm lỗi khi cần mở rộng. Multi-agent cho phép chia nhiệm vụ theo responsibility rõ ràng và dễ kiểm soát hơn.

## Agent roles

| Agent | Responsibility | Input | Output | Failure mode |
|---|---|---|---|---|
| Supervisor | Chọn agent tiếp theo dựa trên trạng thái hiện tại | request, route_history, sources, notes | next route hoặc done | loop không kết thúc, state thiếu dữ liệu |
| Researcher | Tìm và thu thập nguồn tham khảo | query, max_sources | sources, research_notes | không tìm được nguồn phù hợp |
| Analyst | Tóm tắt, đối chiếu và đánh giá bằng chứng | research_notes, sources | analysis_notes | phân tích thiếu sâu hoặc sai lệch |
| Writer | Tổng hợp câu trả lời cuối cùng | research_notes, analysis_notes, sources | final_answer | output không rõ ràng hoặc thiếu citations |

## Shared state

- `request`: query đầu vào và cấu hình như số nguồn yêu cầu.
- `sources`: danh sách tài liệu tham khảo đã tìm.
- `research_notes`: tóm tắt thông tin chính từ nguồn.
- `analysis_notes`: đánh giá và phản biện nội dung.
- `final_answer`: kết quả đầu ra cuối cùng.
- `route_history`: theo dõi agent đã chạy để debug.
- `trace`: lưu event chi tiết trong workflow.

## Routing policy

Supervisor bắt đầu với Researcher để thu thập nguồn. Sau đó nếu cần phân tích sâu hơn thì gọi Analyst. Khi có đủ thông tin, gọi Writer để sinh câu trả lời. Kết thúc khi `final_answer` đã được tạo hoặc khi đạt giới hạn vòng lặp.

## Guardrails

- Max iterations:
- Timeout:
- Retry:
- Fallback:
- Validation:

## Benchmark plan

- Query: các câu hỏi kỹ thuật phổ biến, ví dụ "Explain multi-agent systems".
- Metric: latency, estimated cost, quality score, citation coverage.
- Expected outcome: multi-agent cung cấp cấu trúc rõ ràng hơn và cải thiện chất lượng nội dung so với baseline.
