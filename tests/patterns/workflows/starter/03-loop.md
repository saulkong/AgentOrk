# 03-loop.yaml 说明

配套文件：[03-loop.yaml](03-loop.yaml)

## 场景

**生成 + 评审，不通过则重试**，直到通过或达到最大轮次。例如：写稿 → 审稿 → 修改后再审。

## 流程

```text
draft ↔ review   （循环，最多 max_iterations 次）
  └─ review.passed → done
```

## 如何运行

```bash
agentork run -c tests/patterns/workflows/starter/03-loop.yaml \
  --inputs '{"workspace": "/tmp/demo"}'
```

## 字段说明

### 顶层

| 字段 | 取值 | 含义 |
|------|------|------|
| `workflow.pattern` | `evaluator_optimizer` | 启用「生成-评估」循环 |
| `collaboration.pattern` | `generator_verifier` | 协同语义标签 |

### 节点

| `id` | `agent` | `role` | 说明 |
|------|---------|--------|------|
| `draft` | `generator` | `generator` | 生成草稿 |
| `review` | `verifier` | `verifier` | 评审；`output` 把 `review` 写入 state |
| `done` | `merge` | — | 循环通过后的收尾步 |

`review` 节点上的 `output.targets`：

```yaml
targets: [{to: state, key: review, field: review}]
```

表示把本步 JSON 里的 `review` 对象存到 state，供 `pass_condition` 读取。

### `evaluator_optimizer` 块

| 字段 | 取值 | 含义 |
|------|------|------|
| `generator_node` | `draft` | 循环中的生成节点 |
| `evaluator_node` | `review` | 循环中的评估节点 |
| `max_iterations` | `2` | 最多 2 轮 |
| `pass_condition.state_key` | `review.passed` | 当该值为 `true` 时退出循环 |
| `pass_condition.equals` | `true` | 期望等于的值 |
| `on_success` | `done` | 通过后执行的节点 id |

### `agents`

| 键 | 命令 |
|----|------|
| `generator` | `pattern_agent.py generator` |
| `verifier` | `pattern_agent.py verifier` |
| `merge` | `pattern_agent.py merge` |

## 怎样改成自己的项目

1. 生成脚本输出草稿字段（如 `draft`）。
2. 评审脚本输出 `{"review": {"passed": true/false, ...}}`。
3. 保证 `pass_condition.state_key` 与 JSON 路径一致。
4. 需要更多轮次时增大 `max_iterations`。

## 下一步

组合多种模式见 [04-composite.md](04-composite.md)。
