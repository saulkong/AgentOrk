# 04-composite.yaml 说明

配套文件：[04-composite.yaml](04-composite.yaml)

## 场景

在**一张图**里组合多种能力：并行分发、评估循环、消息总线、共享状态。适合学完 [01](01-sequential.md)–[03](03-loop.md) 后阅读。

## 流程（简化）

```text
orchestrator → [worker_a, worker_b] → aggregator
    → (draft ↔ review 循环) → bus → shared_write → finish
```

## 如何运行

```bash
agentork run -c tests/patterns/workflows/starter/04-composite.yaml \
  --inputs '{"workspace": "/tmp/demo"}'
```

## 字段说明

### 顶层

| 字段 | 含义 |
|------|------|
| `workflow.pattern` | `composite` — 所有依赖必须用 `graph.edges` 写明 |
| `collaboration.pattern` | `orchestrator_subagent` |

### 节点一览

| `id` | `agent` | 作用 |
|------|---------|------|
| `orchestrator` | `orchestrator` | 产出 `tasks`（同 02） |
| `worker_a` | `subagent_a` | 并行支路 A（与 02 相同：靠 `edges` 扇出，不靠 `parallelism`） |
| `worker_b` | `subagent_b` | 并行支路 B |
| `aggregator` | `merge_aggregator` | 并行结果汇总 |
| `draft` | `generator` | 循环：生成 |
| `review` | `verifier` | 循环：评审，写 `review` 到 state |
| `bus` | `publisher` | 写 `workspace/bus_events.jsonl` |
| `shared_write` | `shared` | 写 `workspace/shared_state.json` |
| `finish` | `merge_finish` | 最终汇总 |

`merge_aggregator` 与 `merge_finish` **各有一条 `agents` 配置**（命令可相同），避免多个节点共用一个 `agent` 名造成误解。

### `edges`（节选含义）

| 边 | 含义 |
|----|------|
| `orchestrator → [worker_a, worker_b]` | 扇出并行 |
| `[worker_a, worker_b] → aggregator` | 扇入汇总 |
| `aggregator → draft` | 进入生成/评审段 |
| `bus → shared_write → finish` | 循环通过后的后续链 |

循环内部路径由 `loops` 块控制，不单靠 `edges` 表达 `draft↔review`。

### `loops` 块

| 字段 | 取值 | 含义 |
|------|------|------|
| `id` | `refine` | 循环名称 |
| `generator_node` | `draft` | 生成侧 |
| `evaluator_node` | `review` | 评估侧 |
| `max_iterations` | `2` | 最多 2 轮 |
| `pass_condition` | `review.passed == true` | 通过条件 |
| `on_success` | `bus` | 通过后进入 `bus` 节点 |

与 [03-loop](03-loop.md) 中 `evaluator_optimizer` 语义相同，但嵌在组合图里。

### `agents`

每个 `agent` 键对应 `pattern_agent.py` 的不同子命令（`orchestrator`、`subagent`、`generator`、`verifier`、`publisher`、`shared`、`merge`）。详见 YAML 文件底部。

## 怎样改成自己的项目

1. **不要一次抄全图**；按需求从 01/02/03 复制段落拼 `nodes` + `edges`。
2. 每增加一种步骤，在 `agents` 增加一项并指向你的脚本。
3. 循环用 `loops`（组合图）或顶层 `evaluator_optimizer`（仅循环，见 03）。

## 相关

- 更完整的 mock 组合：[examples/combined_pipeline.yaml](../../../../examples/combined_pipeline.yaml)
- 矩阵测试说明：[tests/patterns/README.md](../../README.md)
