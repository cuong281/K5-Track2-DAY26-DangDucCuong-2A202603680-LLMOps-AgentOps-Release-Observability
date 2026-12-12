# Bằng chứng Langfuse lấy qua API (bổ sung cho ảnh chụp)

Nguồn: `GET https://cloud.langfuse.com/api/public/v2/observations` và `GET /api/public/v3/scores` (Langfuse Cloud đã gỡ `/api/public/traces` từ 16/11/2026). Chỉ ghi id, cấu trúc span, token, version, output — không có key.

## CP1 — trace agent Google ADK

### Example 1 — tool call (`runner.run()`)

- trace id: `6747125269b699b4389891ab87922b4b` · start 2026-12-12T10:19:31.241Z · session `demo-session`

| type | name | tokens (input / output / reasoning) |
|---|---|---|
| CHAIN | invocation [hello_app] |  |
| AGENT | agent_run [hello_agent] |  |
| GENERATION | call_llm | 64 / 10 / 85 |
| TOOL | say_hello |  |
| GENERATION | call_llm | 176 / 4 / 46 |

### Example 2 — `hello-agent-request` (`run_async()` + `propagate_attributes`)

- trace id: `963215208d93141ab15bb6d16a9e1bc6` · start 2026-12-12T10:20:00.568Z · session `demo-session-2`

| type | name | tokens (input / output / reasoning) |
|---|---|---|
| CHAIN | invocation [hello_app] |  |
| AGENT | agent_run [hello_agent] |  |
| GENERATION | call_llm | 64 / 10 / 94 |
| TOOL | say_hello |  |
| GENERATION | call_llm | 185 / 4 / 46 |

- metadata trên span: `{"example": "named-trace"}`

### Example 3 — `research-pipeline`

- trace id: `80fd8b1d9c7b28483416248ff7358ed2` · start 2026-12-12T10:20:37.542Z · session `pipeline-session`

| type | name | tokens (input / output / reasoning) |
|---|---|---|
| CHAIN | invocation [hello_app] |  |
| CHAIN | invoke_workflow research_pipeline |  |
| GENERATION | call_llm | 20 / 55 / 312 |
| AGENT | agent_run [researcher] |  |
| AGENT | agent_run [writer] |  |
| GENERATION | call_llm | 119 / 40 / 665 |

### Example 4 — `adk-request` + score

- trace id: `011c0814903f9c62d98872cdee97a42a` · start 2026-12-12T10:21:01.625Z · session `-`

| type | name | tokens (input / output / reasoning) |
|---|---|---|
| SPAN | adk-request |  |
| CHAIN | invocation [hello_app] |  |
| GENERATION | call_llm | 64 / 10 / 58 |
| AGENT | agent_run [hello_agent] |  |
| TOOL | say_hello |  |
| GENERATION | call_llm | 149 / 4 / 46 |

- score trên trace `011c0814903f9c62d98872cdee97a42a`: name `user-feedback`, value `1`, dataType `NUMERIC`, source `API`, id `4a1826cab4e744e4`

So sánh: trace Example 1 (dùng `run()`) không mang metadata `example`; trace Example 2 (dùng `run_async()` trong `propagate_attributes`) có `example=named-trace` trên span LLM.

## Số trace theo version bundle (mỗi trace eval mang version)

| version | số trace |
|---|---|
| `cand-0d9313b5` | 40 |
| `cand-1b63a696` | 40 |
| `cand-a20cae0b` | 20 |
| `v1-417e8368` | 80 |
| `v2-1b63a696` | 60 |
| `v3-0d9313b5` | 20 |

## CP2 — field yếu nhất `escalate` ở v1 (eval baseline)

| ticket | trace id | version | output (category / priority / escalate) |
|---|---|---|---|
| T036 | `06fc48732f5d5b14531a85bee1f325e1` | `v1-417e8368` | {'category': 'hoan_tien', 'priority': 'P2', 'escalate': True} |
| T040 | `eec4bf557509c981b0c3e16c30234c6a` | `v1-417e8368` | {'category': 'hang_hong', 'priority': 'P2', 'escalate': True} |
| T046 | `9ff4ba1a6ba8459a6eabdb071c0bfcd7` | `v1-417e8368` | {'category': 'giao_tre', 'priority': 'P1', 'escalate': False} |

## CP4 — cùng ticket, v1 vs v2 (release rel-d3f62b421e)

| ticket | trace id | version | output (category / priority / escalate) |
|---|---|---|---|
| T036 v1 | `9f6202c22754e06262af31d0273555ff` | `v1-417e8368` | {'category': 'hoan_tien', 'priority': 'P2', 'escalate': True} |
| T036 v2 | `bdac6da79128afed5dd9e78317e2f1d1` | `cand-1b63a696` | {'category': 'hoan_tien', 'priority': 'P2', 'escalate': False} |
| T046 v1 | `7b36df088a2a37dd339dc328cfb6fa3c` | `v1-417e8368` | {'category': 'giao_tre', 'priority': 'P1', 'escalate': False} |
| T046 v2 | `d0e162ae65f8f4e677299e46d50e1874` | `cand-1b63a696` | {'category': 'giao_tre', 'priority': 'P1', 'escalate': True} |

## CP5 — hotfix v3 vs v2 (release rel-6f28e79244)

| ticket | trace id | version | output (category / priority / escalate) |
|---|---|---|---|
| T036 v2 | `4a3cfbdefb2fdc493ab6c8ba2f0b4d53` | `v2-1b63a696` | {'category': 'hoan_tien', 'priority': 'P2', 'escalate': False} |
| T036 v3 | `02276a6b584845b20bb59e25ef6d510f` | `cand-0d9313b5` | {'category': 'hoan_tien', 'priority': 'P2', 'escalate': True} |
| T046 v2 | `2aad4f475cb4b55b87ad07d9981e755d` | `v2-1b63a696` | {'category': 'giao_tre', 'priority': 'P1', 'escalate': True} |
| T046 v3 | `8aa924171fe3de581c1e41536a0d11c3` | `cand-0d9313b5` | {'category': 'giao_tre', 'priority': 'P1', 'escalate': False} |
| T003 v3 | `bdfb709e99192ae27ae9001553753511` | `cand-0d9313b5` | {'category': 'giao_tre', 'priority': 'P3', 'escalate': True} |

Gold: T036 `hoan_tien/P2/false`, T040 `hang_hong/P2/false`, T046 `giao_tre/P1/true`, T003 `giao_tre/P1/true`.
