# Báo cáo cá nhân · Day26 Release gate — DangDucCuong-2A202603680

> Mọi nhận định dẫn bằng chứng của chính tôi: trace id, version/digest, metric trong report, dòng audit. Report JSON trong `submission/reports/`, log trong `submission/evidence/`. Giờ trong timeline là GMT+7; `audit_log.jsonl` ghi UTC.

## 1. Thông tin

- Họ tên: Đặng Đức Cường
- MSSV (trùng `student.yaml`): 2A202603680
- Email: cuong28012k4@gmail.com
- Link repository: https://github.com/cuong281/K5-Track2-DAY26-DangDucCuong-2A202603680-LLMOps-AgentOps-Release-Observability
- Dataset version (in ra khi chạy `eval`): `ds-5b94df433e` (main, 20 ticket) · `ds-f13c2ae44c` (peak)
- Hệ điều hành / Python: Windows 11 Pro / Python 3.11.9 · google-adk 2.16.1 · langfuse 4.18.0 · Gemini `gemini-3.5-flash`

## 2. CP1 — Trace agent ADK

Log chạy: [`cp1-run-log.txt`](../../submission/evidence/cp1-run-log.txt). Script chạy hết, in `Scored trace_id: 011c0814903f9c62d98872cdee97a42a`. Cây span, token, metadata và score của cả 4 trace (lấy qua Langfuse API) ở [`langfuse-api-evidence.md`](../../submission/evidence/langfuse-api-evidence.md).

| Example | Trace | Trace id | Bằng chứng |
|---|---|---|---|
| 1 — tool call | span `say_hello`, trả lời `Hello Langfuse 👋` | `6747125269b699b4389891ab87922b4b` | [cp1-trace-example1.png](../../submission/evidence/cp1-trace-example1.png) |
| 2 — tên/tag/metadata | `hello-agent-request`, tags `google-adk`, `cookbook`, metadata `example=named-trace` | `963215208d93141ab15bb6d16a9e1bc6` | [cp1-trace-named.png](../../submission/evidence/cp1-trace-named.png) |
| 3 — multi-agent | `research-pipeline`: span `researcher` → `writer`, writer tóm tắt đúng 2 ý researcher tìm (qua `state["research_facts"]`) | `80fd8b1d9c7b28483416248ff7358ed2` | [cp1-trace-pipeline.png](../../submission/evidence/cp1-trace-pipeline.png) |
| 4 — score | `adk-request`, score `user-feedback = 1` (NUMERIC, "The answer was helpful.", score id `4a1826cab4e744e4`) | `011c0814903f9c62d98872cdee97a42a` | [cp1-trace-score.png](../../submission/evidence/cp1-trace-score.png) |

**Vì sao Example 2 phải dùng `run_async()`:** `propagate_attributes(...)` ghi tên trace/tags/metadata vào **OTel context**, vốn dựa trên `contextvars` của Python (gắn với luồng thực thi hiện tại). `runner.run()` là wrapper đồng bộ: bên trong nó chạy agent async trên một thread/event loop khác, context của khối `with` không được mang sang, nên span sinh ra không có các attribute đó. `runner.run_async()` chạy ngay trong event loop và context hiện tại nên mọi span con (agent, LLM, tool) đều thừa hưởng. Bằng chứng: trace Example 1 `6747125269b699b4389891ab87922b4b` (dùng `run()`) không có tên/tag/metadata tuỳ chỉnh, còn trace `hello-agent-request` `963215208d93141ab15bb6d16a9e1bc6` (dùng `run_async()` trong `with propagate_attributes`) có đủ tags + metadata `example=named-trace` trên span LLM.

## 3. CP2 — Release unit và baseline

- **Digest của v1:** `sha256:417e8368e80dc27a` (`status`: `production -> v1 sha256:417e8368e80dc27a`).
- **Trường nào nằm trong digest:** `model`, `params`, `prompt`, `tools` — những trường quyết định hành vi; đổi bất kỳ giá trị nào (ví dụ temperature 0.2 → 0.3) phải ra digest khác. **Không nằm trong digest:** `name`, `description`, `commit_message` — chỉ mô tả, đổi chúng không đổi hành vi nên không được tạo "version mới". Digest tính trên canonical JSON (`sort_keys=True`, kể cả key lồng nhau, không khoảng trắng) nên không phụ thuộc thứ tự key trong YAML.
- **Metric baseline v1** ([`eval-v1-417e8368.json`](../../submission/reports/eval-v1-417e8368.json), run `eval-main-f21d9ffa`):

| score | category | priority | escalate | json_valid | tool_error | p95 | cost/item |
|---|---|---|---|---|---|---|---|
| 78.3% | 95.0% | 75.0% | **65.0%** | 100% | 0% | 1071 ms | $0.000064 |

- **Field yếu nhất: `escalate` (65%, sai 7/20).** Pattern: v1 **over-escalate** ticket thường không VIP (hoàn tiền chậm, hàng hỏng, giao trễ) và **bỏ sót** khách doanh nghiệp VIP. Trong dữ liệu, `escalate=true` chỉ khi khách doanh nghiệp VIP có sự cố (P1). Nguyên nhân trong bundle: prompt v1 chỉ nói "escalate là true hoặc false", không có luật khi nào escalate.
  - **T036** — trace `06fc48732f5d5b14531a85bee1f325e1`: "trả hàng thành công rồi mà tiền 6.800.000 đồng vẫn chưa về", gold `escalate=false`, output `escalate=true`.
  - **T040** — trace `eec4bf557509c981b0c3e16c30234c6a`: màn hình 27 inch vỡ, 2.900.000 đồng, không VIP, gold `false`, output `true`.
  - **T046** — trace `9ff4ba1a6ba8459a6eabdb071c0bfcd7`: khách doanh nghiệp VIP, trễ 7 ngày, gold `true`, output `false`.
  - Mọi trace eval mang version bundle (80 trace `v1-417e8368`, xem bảng trong [`langfuse-api-evidence.md`](../../submission/evidence/langfuse-api-evidence.md)). Ảnh lọc theo version `v1-417e8368`: [cp2-langfuse-filter-v1.png](../../submission/evidence/cp2-langfuse-filter-v1.png)
- **Sửa `v1.yaml` sau khi đã đăng ký** ([`cp2-tamper-v1.txt`](../../submission/evidence/cp2-tamper-v1.txt)): đổi temperature 0.2 → 0.3 rồi `eval --label production` → bị từ chối: digest `sha256:f749318531a3be89` khác `sha256:417e8368e80dc27a` trong registry. Đã hoàn tác bằng `git checkout`. Như vậy là đúng vì "v1" phải luôn chỉ đúng một nội dung: nếu sửa được tại chỗ thì rollback về v1 không còn khôi phục đúng thứ đã chạy, và không ai biết production đang chạy bản nào — đúng sự cố trong đề. Version bất biến; nhãn `production` mới là thứ di động. Muốn đổi thì tạo bundle mới.

## 4. CP3 — Eval gate

- **Lần INCONCLUSIVE** ([`cp3-gate-inconclusive.txt`](../../submission/evidence/cp3-gate-inconclusive.txt)):
  `eval --bundle release/bundles/v1.yaml --limit 10 --out submission/reports/eval-v1-limit10.json` rồi `gate --baseline eval-v1-417e8368.json --candidate eval-v1-limit10.json` → **INCONCLUSIVE**, exit 2, lý do `candidate: n=10 < min_samples=15`. Đáng chú ý: score 73.3% thấp hơn baseline 78.3% nhưng gate không FAIL — với 10 mẫu, chênh 5 điểm có thể chỉ là nhiễu (đây chính là v1).
- **Lần thử bundle `scratch/`** ([`cp3-gate-scratch.txt`](../../submission/evidence/cp3-gate-scratch.txt)): [`scratch/v1-temp.yaml`](../../scratch/v1-temp.yaml) = v1 với temperature 0.2 → 0.9 (digest `sha256:a20cae0b039ee835`) → **FAIL**, exit 1:

| Check | Giá trị | Ngưỡng | Kết quả |
|---|---|---|---|
| json_valid_rate | 1.0000 | ≥ 0.95 | OK |
| tool_error_rate | 0.0000 | ≤ 0.05 | OK |
| score_drop | **0.0667** (78.3% → 71.7%) | ≤ 0.02 | **FAIL** |
| p95_latency_ratio | 1.0112 | ≤ 1.3 | OK |
| cost_ratio | 1.0000 | ≤ 2.0 | OK |

  Temperature cao làm output ngẫu nhiên hơn: category 95 → 85%, priority 75 → 70%, escalate 65 → 60%, trong khi JSON, tool, latency, cost không đổi.
- **INCONCLUSIVE khác FAIL:** FAIL = đủ bằng chứng *và* bằng chứng cho thấy candidate tệ hơn. INCONCLUSIVE = chưa đủ bằng chứng để kết luận theo hướng nào (thiếu metric, n < 15, judge coverage < 90%, baseline không tính được tỉ lệ). Không được coi INCONCLUSIVE là PASS vì "không thấy lỗi" ≠ "đã chứng minh không lỗi": với n=10 một bản tệ có thể lọt nhờ may. Hành động đúng là **tạm dừng** để thu thêm bằng chứng (CP4: `--judge-timeout 0.3` → `paused`). Trong code, kiểm bằng chứng chạy trước và INCONCLUSIVE được ưu tiên hơn FAIL.
- **Vì sao `score_drop` so với baseline:** bản temp-0.9 có score 71.7% — một ngưỡng tuyệt đối kiểu "score ≥ 70%" sẽ cho qua dù nó kém production 6.7 điểm. So với baseline bắt được "tụt vài điểm nhưng vẫn trên ngưỡng", và ngưỡng tự "đi lên" cùng chất lượng production (sau khi v2 lên, baseline là 96.7%, nên hotfix 85% bị chặn ở CP5).

## 5. CP4 — Candidate và phát hành

- **Sửa gì trong [`v2.yaml`](../../release/bundles/v2.yaml)** (digest `sha256:1b63a696152f7fe6`), nhắm vào escalate 65% và priority 75% ở CP2; giữ `logix-mini`, temperature 0.2, tool schema:
  1. **Luật escalate:** chỉ `escalate=true` khi ticket là P1 (khách doanh nghiệp VIP có sự cố đơn hàng); mọi trường hợp khác `false`, kể cả đơn giá trị cao hay hàng vỡ → sửa đúng over-escalate (T036, T040) và under-escalate (T046).
  2. **Luật priority P1/P2/P3:** P1 = VIP có sự cố; P2 = sự cố thường; P3 = câu hỏi chung (kể cả VIP).
  3. **2 ví dụ** đầu vào → JSON.
- **Metric v1 → v2** (release `rel-d3f62b421e`, cùng 20 ticket):

| Metric | v1 | v2 |
|---|---|---|
| score | 78.3% | **96.7%** |
| category / priority / escalate | 95% / 75% / 65% | 95% / **100%** / **95%** |
| p95 latency | 1071 ms | 1163 ms |
| cost / item | $0.000064 | $0.000099 |

- **Đánh đổi cost/latency:** prompt dài hơn → nhiều token đầu vào hơn. `cost_ratio` = **1.547** (giới hạn 2.0, còn dư ~45%) và `p95_latency_ratio` = **1.086** (giới hạn 1.3). Đổi lại score +18.4 điểm. Nếu nhồi thêm nhiều ví dụ nữa, cost sẽ chạm trần ×2 — tôi dừng ở 2 ví dụ.
- **Release** ([`audit_log.jsonl`](../../release/audit_log.jsonl)):
  - `rel-3fde7e25f2` — `release --candidate v2.yaml --judge-timeout 0.3` → **PAUSED**: judge chỉ chấm 13/20, coverage 65% < 90% ở cả baseline và candidate, production vẫn v1 ([log](../../submission/evidence/cp4-release-paused.txt), report `submission/reports/rel-3fde7e25f2-*.json`). Dù candidate trông tốt (97.4%) vẫn không được promote khi chưa đủ bằng chứng.
  - `rel-d3f62b421e` — `release --candidate v2.yaml` → **PROMOTED**, 5/5 check OK, production v1 → v2 ([log](../../submission/evidence/cp4-release-promoted.txt), report `submission/reports/rel-d3f62b421e-*.json`).
- **PR có check `eval-gate` xanh:** https://github.com/cuong281/K5-Track2-DAY26-DangDucCuong-2A202603680-LLMOps-AgentOps-Release-Observability/pull/3 — run https://github.com/cuong281/K5-Track2-DAY26-DangDucCuong-2A202603680-LLMOps-AgentOps-Release-Observability/actions/runs/48969816026 (Success) · ảnh [cp4-pr-green.png](../../submission/evidence/cp4-pr-green.png)
  - PR gốc #1 (`cp4-v2` → `main`) đã merge nhưng **không có check** vì lúc đó repo chưa bật GitHub Actions (số run = 0). Sau khi bật Actions, tôi tái tạo đúng PR đó: PR #3 `cp4-v2-recheck` (commit `e053848`, chính commit đầu của PR #1) → base `ci-base-cp4` (commit `6768f79` = `main` trước PR #1, production v1). CI so v1 vs v2 → PASS.
- **So sánh trace v1 và v2 trên cùng ticket** (release `rel-d3f62b421e`, ảnh [v1 T036](../../submission/evidence/cp4-trace-v1-T036.png) và [v2 T036](../../submission/evidence/cp4-trace-v2-T036.png)):
  - T036 (hoàn tiền 6.8tr, không VIP): v1 `9f6202c22754e06262af31d0273555ff` escalate sai → v2 `bdac6da79128afed5dd9e78317e2f1d1` đúng hết.
  - T046 (VIP trễ 7 ngày): v1 `7b36df088a2a37dd339dc328cfb6fa3c` escalate sai → v2 `d0e162ae65f8f4e677299e46d50e1874` đúng hết.

## 6. CP5 — Báo cáo sự cố hotfix

- **Timeline** (12/12/2026, GMT+7):

| Giờ | Sự kiện | Release id | Production |
|---|---|---|---|
| 17:59:19 | `make-fault` sinh `v3-hotfix.yaml` (commit msg "Câu trả lời tự nhiên, bớt máy móc cho đội CSKH", digest `sha256:0d9313b5260d0c0d`) | — | v2 |
| 17:59:42 | Gate **FAIL** → **BLOCKED** | `rel-6f28e79244` | v2 |
| 18:00:03 | Sales ép lên: override `emergency-promotion-v1`, ticket INC-2612 → **OVERRIDE-PROMOTED** | `rel-1359022c5e` | **v3** |
| 18:00:14 | `eval --label production` → phát hiện regression (score 85.0%) | — | v3 |
| 18:00:40 | **Rollback** về v2 (~8 s) | `rel-c55f053117` | v2 |

- **Thay đổi trong hotfix** ([`cp5-diff-v2-v3.txt`](../../submission/evidence/cp5-diff-v2-v3.txt)): duy nhất một trường pinned khác — `params.temperature` **0.2 → 1.0**. Prompt, model, tool giữ nguyên.
- **Nguyên nhân gốc và chuỗi bằng chứng:**
  1. *Trường bị đổi:* temperature 0.2 → 1.0 làm decoding ngẫu nhiên hơn → model không còn bám luật priority/escalate mà v2 vừa thêm.
  2. *Biểu hiện trong trace* (lọc version `cand-0d9313b5`; v2 đúng, v3 sai trên cùng ticket):
     - **T036** — v3 `02276a6b584845b20bb59e25ef6d510f` (v2 `4a3cfbdefb2fdc493ab6c8ba2f0b4d53`): hoàn tiền thường, không VIP → v3 `escalate=true` (gold `false`). Ảnh [cp5-trace-hotfix-1.png](../../submission/evidence/cp5-trace-hotfix-1.png)
     - **T046** — v3 `8aa924171fe3de581c1e41536a0d11c3` (v2 `2aad4f475cb4b55b87ad07d9981e755d`): khách VIP trễ 7 ngày → v3 `escalate=false`, bỏ sót VIP. Ảnh [cp5-trace-hotfix-2.png](../../submission/evidence/cp5-trace-hotfix-2.png)
     - **T003** — v3 `bdfb709e99192ae27ae9001553753511`: VIP trễ 5 ngày → v3 hạ priority P1 → **P3**.
  3. *Check gate hỏng* (`rel-6f28e79244-gate.json`): `score_drop = 0.1167` (96.7% → 85.0%) > 0.02. Theo field: escalate 95 → **75%**, priority 100 → 90%, category 95 → 90%. Các check khác đạt: json_valid 1.00, tool_error 0.00, p95 ratio 1.010, cost ratio 1.000.
- **Nếu policy chỉ có ngưỡng tuyệt đối, lỗi này có bị bắt không? Không.** v3 có `json_valid_rate = 1.00` (≥ 0.95) và `tool_error_rate = 0.00` (≤ 0.05) — cả hai check tuyệt đối đều đạt; latency/cost cũng không đổi. Hotfix "trông khoẻ" về kỹ thuật, chỉ sai về *nội dung*. Chỉ `score_drop` so với baseline (tụt 11.67 điểm, gần 6× mức cho phép) mới chặn được.
- **Override:** `emergency-promotion-v1`, reason "Sales yêu cầu phát hành gấp tối nay cho đội CSKH dù gate FAIL", ticket **INC-2612** (audit `rel-1359022c5e`). Override nên được kiểm soát: chỉ các đường override có tên trong policy, bắt buộc reason + ticket (code `decide_and_record` raise `ValueError` và không ghi audit nếu thiếu); cần người thứ hai phê duyệt (không phải người viết hotfix); override có thời hạn và bắt buộc theo dõi production ngay sau đó, tự rollback nếu metric tụt quá ngưỡng; báo cáo override định kỳ.
- **Rollback:** `python src/run.py rollback --to-version 2 --reason "Regression sau override: score 96.7% -> 85.0%, escalate 95% -> 75% do temperature 0.2 -> 1.0" --ticket INC-2612` → `rel-c55f053117`, **~7.8 giây** ([`cp5-rollback.txt`](../../submission/evidence/cp5-rollback.txt)), phần lớn là khởi động Python + mirror nhãn lên Langfuse. Chỉ cần biết số version (v2), lý do và ticket. Nhanh hơn rollback code vì chỉ **dời nhãn `production`** sang một version bất biến đã có sẵn trong registry (đã có digest, đã từng PASS gate): không revert commit, không build, không deploy lại, không chạy lại eval.
- **Phòng ngừa:**
  - Bật branch protection: `eval-gate` là required check, PR đổi `release/bundles/**` không merge được khi đỏ.
  - Thêm check theo từng field (ví dụ `escalate_acc` không tụt quá 5 điểm) vì escalate là field gây hậu quả vận hành lớn nhất; khi đổi ngưỡng phải tăng `policy_version`.
  - Giới hạn `temperature` hợp lệ cho task phân loại (ví dụ ≤ 0.3) như một check tĩnh trước khi eval.
  - Phát hành qua canary sticky (B1) trước khi lên 100%, kèm cảnh báo score production.
  - Commit message phải mô tả thay đổi pinned; "câu trả lời tự nhiên hơn" che giấu việc đổi temperature.
- **PR có check `eval-gate` đỏ:** https://github.com/cuong281/K5-Track2-DAY26-DangDucCuong-2A202603680-LLMOps-AgentOps-Release-Observability/pull/4 — run https://github.com/cuong281/K5-Track2-DAY26-DangDucCuong-2A202603680-LLMOps-AgentOps-Release-Observability/actions/runs/48969879777 (failure) · ảnh [cp5-pr-red.png](../../submission/evidence/cp5-pr-red.png). Không merge.
  - PR #4 tái tạo PR hotfix gốc: `cp5-hotfix-recheck` (commit `6814131`, chính commit hotfix) → base `ci-base-cp5` (commit `27f1a88` = `main` sau PR #1, production v2). CI so v2 vs v3 → FAIL.
  - **Sai sót của tôi:** PR hotfix gốc #2 (https://github.com/cuong281/K5-Track2-DAY26-DangDucCuong-2A202603680-LLMOps-AgentOps-Release-Observability/pull/2) **không có check** (Actions chưa bật) và đã bị merge nhầm (commit `313f311`) — không có gì chặn vì repo chưa bật Actions lẫn branch protection. Tác động: merge chỉ thêm `release/bundles/v3-hotfix.yaml` — file này `main` đã có với nội dung giống hệt từ commit CP5, nên `release/`, `src/`, `tests/` không đổi; `registry.json` vẫn `production -> v2`, vì merge một file bundle không dời nhãn (chỉ `release`/`rollback` mới làm). Tôi không force-push/revert để không viết lại lịch sử `main`. Đây chính là minh chứng cho mục phòng ngừa ở trên: CI đỏ mà không có required check thì vẫn merge được — phải bật branch protection cho `main`.

## 7. Bonus

- **B1 — Canary** ([`canary.py`](../../src/lab/canary.py), [`tests/test_my_canary.py`](../../tests/test_my_canary.py), 4 test pass):
  - `test_ramp_up_never_moves_open_sessions`: 500 ticket gán ở 5%, tăng 25% → 50%, không ticket nào đổi cohort.
  - `test_new_sessions_follow_current_percent`: session mới ở 50% → 40–60% đi canary.
  - `test_abort_drains_canary_and_routes_new_sessions_to_stable`: `abort()` trả đúng danh sách session canary (sắp xếp), session mới luôn stable kể cả khi set lại 100%, session cũ giữ cohort tới khi đóng.
  - `test_end_session_releases_assignment`.
  - Tôi đã kiểm chứng test có ý nghĩa: thay `assign` bằng bản "bốc thăm lại mỗi lượt" thì test ramp-up FAIL ngay (`ticket-0 đổi bundle khi tăng canary lên 25%`).
  - **Vì sao hash ổn định theo session_id vẫn chưa đủ:** `bucket(session_id)` cố định, nhưng nếu mỗi lượt so lại với tỉ lệ *hiện tại* thì session có bucket = 10 là stable ở 5% và thành canary ở 25% — ticket đổi bundle giữa hội thoại (đổi prompt/luật giữa chừng, khó debug, trace của một ticket nằm ở hai version). Phải gán cohort **một lần** cho mỗi session và ghi nhớ; tỉ lệ chỉ áp cho session mới.
- **B2 — Drift** ([`drift.py`](../../src/lab/drift.py); log [`b2-drift.txt`](../../submission/evidence/b2-drift.txt), [`b2-eval-peak.txt`](../../submission/evidence/b2-eval-peak.txt)):
  - Phân phối category: giao_tre 40% → **57.5%**, hang_hong 20% → **5%**, sai_dia_chi 20% → 17.5%, hoan_tien và khac giữ 10%. **PSI = 0.2748 → `drift`** (> 0.2). `psi(e, e) = 0`.
  - **Metric production trên dữ liệu cao điểm** (cùng bundle v2 `sha256:1b63a696152f7fe6`, dataset `ds-f13c2ae44c`, report `eval-v2-1b63a696.json`): score 96.7% → **86.7%**, category 95% → **80%**, escalate 95% → 85%, priority 100% → 95%, json_valid 100% → 95%. Bundle không đổi nhưng metric vẫn tụt 10 điểm → drift đầu vào ảnh hưởng chất lượng; gate offline trên bộ dữ liệu cũ không thấy được điều này.
  - **Ngưỡng cảnh báo đề xuất:** tính PSI trên cửa sổ trượt (ví dụ 7 ngày, tối thiểu ~200 ticket để tránh nhiễu cỡ mẫu nhỏ); `watch` khi PSI 0.1–0.2, chỉ **cảnh báo** khi PSI > 0.2 duy trì ≥ 2 cửa sổ liên tiếp **và** metric online (escalate/score trên mẫu được chấm) tụt quá 5 điểm so với baseline. Kết hợp hai điều kiện để không báo động giả khi chỉ phân phối đổi mà chất lượng vẫn ổn; khi có cảnh báo thì bổ sung ticket mùa cao điểm vào bộ eval và chạy lại gate.

## 8. Khó khăn và cách xử lý

- **Ghi đè report baseline (CP3):** lệnh `eval --bundle release/bundles/v1.yaml --limit 10` ghi đè `submission/reports/eval-v1-417e8368.json` vì tên mặc định theo `<stem>-<digest>` trùng với report baseline. Xử lý: khôi phục bản do CLI sinh từ commit CP2 bằng `git checkout` (không sửa tay), chạy lại với `--out submission/reports/eval-v1-limit10.json`. Bài học: luôn dùng `--out` khi eval lại cùng bundle.
- **PowerShell không mở rộng wildcard** (`--candidate submission/reports/eval-v1-temp-*.json` → `OSError: [Errno 22] Invalid argument`): truyền tên file đầy đủ.
- **Workflow Google ADK 2.x:** cú pháp `edges` khác cookbook cũ; đọc `google/adk/workflow/_graph.py` để biết `EdgeItem` là tuple chuỗi node → `edges=[("START", researcher, writer)]`.
- **Giữ PR hotfix không bị merge:** cherry-pick commit hotfix về main fast-forward thành đúng commit của nhánh PR (GitHub sẽ coi PR là merged khi push main). Xử lý: đưa main về commit merge PR #1, lấy file bằng `git checkout cp5-hotfix -- release/bundles/v3-hotfix.yaml` và commit riêng (khác SHA).

- **GitHub Actions chưa được bật:** PR #1 và #2 không có check nào (API Actions trả 0 run). Xử lý: bật Actions (Settings → Actions → General), tạo lại 2 PR với đúng commit cũ và base trỏ đúng trạng thái `main` lúc đó (PR #3 xanh, PR #4 đỏ). Trước khi mở PR, tôi chạy thử `ci` trong worktree tạm của từng nhánh để chắc kết quả PASS/FAIL.
- **Merge nhầm PR hotfix #2:** xem mục 6. Bài học: check đỏ chỉ là cảnh báo nếu không cấu hình *required status check*; quy trình phát hành phải được thực thi bằng cấu hình (branch protection, quyền merge), không dựa vào việc người bấm nhớ quy định.

## 9. Tự đánh giá

- Điểm tự chấm theo `RUBRIC.md`:

| Tiêu chí | Tự chấm | Lý do |
|---|---:|---|
| C1 — Trace agent ADK | 9/10 | Đủ 4 ảnh trace (span tool, tags `google-adk`/`cookbook`, span `researcher`/`writer`, score `user-feedback`), giải thích `run_async` dẫn 2 trace id. Ảnh Example 2 chưa mở tab Metadata; `example=named-trace` được chứng minh qua `langfuse-api-evidence.md`. |
| C2 — Release unit và baseline | 15/15 | 3/3 test digest công khai pass; registry + report v1 do CLI sinh, chạy lại khớp; ảnh Langfuse lọc riêng version `v1-417e8368`; field yếu nhất escalate 65% với 3 trace; giải thích vì sao version bất biến bằng thí nghiệm sửa `v1.yaml`. |
| C3 — Eval gate | 25/25 | 3/3 test công khai + 16 ca biên tự kiểm đều đúng; có lần INCONCLUSIVE (n=10) và FAIL (temperature 0.9, score_drop 0.0667), giải thích bằng số của tôi. Chưa biết kết quả test ẩn. |
| C4 — Candidate và phát hành | 18/20 | Test release pass; v2 PASS gate, nhắm đúng escalate/priority (65→95%, 75→100%), nêu đánh đổi cost ×1.55 / latency ×1.09; audit `paused` → `promoted`. Ảnh so trace T036 v1 (`escalate=true`, sai) vs v2 (`false`, đúng). Trừ điểm vì check xanh lấy từ PR tái tạo #3 — PR gốc #1 không chạy CI. |
| C5 — Sự cố hotfix | 17/20 | Hotfix đúng bản `make-fault` (temperature 0.2→1.0), BLOCKED; nguyên nhân gốc có diff + check `score_drop` 0.1167 + 3 trace; override có reason + ticket INC-2612, rollback ~8 s về v2; trả lời câu ngưỡng tuyệt đối bằng số. Trừ điểm vì PR hotfix gốc #2 không có check và bị merge nhầm; check đỏ lấy từ PR tái tạo #4. |
| C6 — Báo cáo và nộp bài | 9/10 | Repo, báo cáo đúng tên; mọi JSON do CLI sinh và đã commit; đủ ảnh trace và ảnh PR, kèm `langfuse-api-evidence.md`; khó khăn ghi cụ thể. Trace để private, chấm qua ảnh + trace id. |
| **Tổng điểm chính** | **93/100** | |
| B1 — Canary sticky | 5/5 | `assign`/`abort` theo docstring; 4 test tự viết, đã kiểm chứng test FAIL khi `assign` bốc thăm lại. |
| B2 — Drift | 5/5 | `psi(e,e)=0`; PSI 0.2748 (`drift`); cùng bundle v2 nhưng score 96.7% → 86.7% trên dữ liệu cao điểm; đề xuất ngưỡng 2 điều kiện. |

- Điều tôi học được nhiều nhất:
  - **"Điểm cao" chưa đủ để phát hành; phải "đủ bằng chứng và không tệ hơn production".** Hotfix v3 có JSON hợp lệ 100%, không lỗi tool, latency và cost không đổi — mọi ngưỡng tuyệt đối đều đạt — nhưng vẫn kém v2 11.67 điểm. Chỉ so với baseline mới bắt được. Tương tự, bản v2 với judge coverage 65% trông rất tốt (97.4%) nhưng vẫn phải PAUSED.
  - **Release unit có digest làm rollback trở thành việc dời nhãn.** Vì version bất biến, quay về v2 chỉ mất ~8 giây và chắc chắn đúng thứ đã từng chạy; sửa `v1.yaml` tại chỗ thì hệ thống từ chối ngay.
  - **Quy trình phải được thực thi bằng cấu hình, không bằng trí nhớ.** Repo của tôi chưa bật Actions và branch protection nên PR hotfix không có check và vẫn bị merge — đúng kiểu sự cố "đổi lúc 23h không ai chặn" trong đề. Từ nay tôi sẽ bật required check `eval-gate` trước khi làm bất cứ thứ gì khác.
  - **Trace gắn version giúp tìm nguyên nhân nhanh:** lọc `cand-0d9313b5` và so cùng ticket (T036, T046) với v2 là thấy ngay escalate bị đảo, nối thẳng về trường `temperature` trong diff.

## 10. Tài liệu tham khảo

- Tài liệu đã dùng: slide Day26 (§1–§5); Langfuse Cookbook "Observability for Google ADK"; docstring trong `src/lab/*.py`; mã nguồn google-adk 2.16 (`workflow/_graph.py`) và langfuse 4.18 (`create_trace_id`, `create_score`).
- Công cụ AI đã dùng: Claude (Claude Code trong VS Code) — đọc đề, gợi ý và viết code TODO (CP1–CP4, B1, B2), chạy lệnh CLI, tổng hợp số liệu từ report JSON và soạn nháp báo cáo; tôi đã đọc, chạy lại và kiểm tra từng phần.
