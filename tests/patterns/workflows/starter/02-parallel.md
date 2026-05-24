# 02-parallel.yaml 说明

配套文件：[02-parallel.yaml](02-parallel.yaml)

## 场景

**一个人拆任务，两路工人同时干，再汇总。**  
例如：编排器列出 2 件事 → A 做第一件、B 做第二件（**同时进行**）→ 合并结果。

## 本模板里的「并行」指什么

**只看 `edges`，不要看 `parallelism`。**

```text
orchestrator ──┬──► worker_a   （任务 t1）
               └──► worker_b   （任务 t2）
                      │
                      ▼
                 aggregator
```

| 概念 | 在本文件里 |
|------|------------|
| **并行** | `edges` 里 `orchestrator → [worker_a, worker_b]`：两路**同时**执行 |
| **不是本模板重点** | 节点上的 `parallelism`（同一路收到**很多** task 时的并发上限） |

本 demo 编排器只给每路 **1 个** task，所以 **不需要** 写 `parallelism`。  
若一路要处理多个 task 并限制并发，请看 [examples/parallel_review.yaml](../../../../examples/parallel_review.yaml)。

## 如何运行

在 AgentOrk **仓库根目录**：

```bash
agentork run -c tests/patterns/workflows/starter/02-parallel.yaml \
  --inputs '{"workspace": "/tmp/demo"}'
```

## 字段说明

### 顶层

| 字段 | 取值 | 含义 |
|------|------|------|
| `workflow.pattern` | `parallel` | 并行类工作流；**必须**写 `edges` |
| `collaboration.pattern` | `orchestrator_subagent` | 语义标签 |

### 节点

| 节点 | `id` | `agent` | 做什么 |
|------|------|---------|--------|
| 编排 | `orchestrator` | `orchestrator` | 输出 `tasks` 列表（见下） |
| 工人 A | `worker_a` | `subagent_a` | 处理 `target_node` 为 `worker_a` 的任务 |
| 工人 B | `worker_b` | `subagent_b` | 处理 `target_node` 为 `worker_b` 的任务 |
| 汇总 | `aggregator` | `merge` | A、B 都完成后执行 |

`worker_a` / `worker_b` 使用**两个不同的 `agents` 键**（`subagent_a`、`subagent_b`），便于以后换成两个不同脚本；命令可以相同。

编排器输出示例（`pattern_agent.py orchestrator`）：

```json
{
  "tasks": [
    {"id": "t1", "target_node": "worker_a", "item": "alpha"},
    {"id": "t2", "target_node": "worker_b", "item": "beta"}
  ]
}
```

- `target_node`：这条任务交给哪个节点（必须和 `id` 一致）。
- 本例每路 1 个 task，各跑 **1 次子进程**。

`orchestrator` 的 `output.targets`：把上面的 `tasks` 存进 state，后面 worker 才能读到。

### 边 `edges`（本文件的核心）

```yaml
edges:
  - {from: orchestrator, to: [worker_a, worker_b]}
  - {from: [worker_a, worker_b], to: aggregator}
```

| 边 | 含义 |
|----|------|
| 第一条 | **扇出**：编排结束后，`worker_a` 和 `worker_b` **一起**开始 |
| 第二条 | **扇入**：两路都结束后，才跑 `aggregator` |

### `agents`

| 键 | 命令 |
|----|------|
| `orchestrator` | `pattern_agent.py orchestrator` |
| `subagent_a` | `pattern_agent.py subagent` |
| `subagent_b` | `pattern_agent.py subagent` |
| `merge` | `pattern_agent.py merge` |

## 怎样改成自己的项目

1. 写编排脚本：stdout 输出 `{"tasks": [...]}`，每项带 `target_node`。
2. 写 `worker_a` / `worker_b` 脚本（或共用一个脚本、两个 `agents` 键）。
3. 写汇总脚本。
4. **保持两条 `edges`**；不要漏写扇出或扇入。
5. 只有一路时：删掉 `worker_b`，并把第一条边改成 `to: worker_a`。

## 下一步

- 单节点多 task + `parallelism`：[examples/parallel_review.yaml](../../../../examples/parallel_review.yaml)  
- 循环：[03-loop.md](03-loop.md)
