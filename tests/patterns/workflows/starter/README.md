# Starter 工作流模板

每个模板：**YAML + 同目录说明文档**（场景、字段、如何运行与配置）。

| YAML | 说明 |
|------|------|
| [01-sequential.yaml](01-sequential.yaml) | [01-sequential.md](01-sequential.md) — 顺序流水线 |
| [02-parallel.yaml](02-parallel.yaml) | [02-parallel.md](02-parallel.md) — 编排 + 并行 + 汇总 |
| [03-loop.yaml](03-loop.yaml) | [03-loop.md](03-loop.md) — 生成-验证循环 |
| [04-composite.yaml](04-composite.yaml) | [04-composite.md](04-composite.md) — 组合图 |

## 通用概念（所有模板适用）

| 概念 | 配置位置 | 含义 |
|------|----------|------|
| 节点 **`id`** | `graph.nodes[].id` | 步骤名；边、`AGENTORK_NODE_ID`、日志用它 |
| **`agent`** | `graph.nodes[].agent` | 对应 `agents:` 里的键，决定执行哪条命令 |
| **`agents`** | `agents.<名>` | `command`、`cwd`、`timeout_sec` |

脚本：读 **`AGENTORK_INPUT_FILE`**，**stdout 输出 JSON**。在 **AgentOrk 仓库根**执行：

```bash
agentork run -c tests/patterns/workflows/starter/01-sequential.yaml \
  --inputs '{"workspace": "/tmp/demo"}'
```

更多示例模板见 [examples/](../../../examples/)（说明在各自目录或 `examples/*.md`）。
