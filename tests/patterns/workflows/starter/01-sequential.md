# 01-sequential.yaml 说明

配套文件：[01-sequential.yaml](01-sequential.yaml)

## 场景

最简单的**顺序流水线**：上一步结束再跑下一步。典型：抽取 → 校验 → 入库。

## 流程

```text
extract → validate → store
```

`workflow.pattern: sequential` 且**未写** `graph.edges` 时，框架按 `nodes` 列表顺序自动连边。

## 如何运行

在 AgentOrk **仓库根目录**：

```bash
agentork validate -c tests/patterns/workflows/starter/01-sequential.yaml
agentork run -c tests/patterns/workflows/starter/01-sequential.yaml \
  --inputs '{"workspace": "/tmp/demo"}'
```

## 字段说明

### 顶层

| 字段 | 本文件取值 | 含义 |
|------|------------|------|
| `name` | `starter-sequential` | 工作流名称 |
| `workflow.pattern` | `sequential` | 顺序执行 |
| `collaboration.pattern` | `orchestrator_subagent` | 协同语义标签（本例可保持默认） |

### `graph.nodes`（每一步）

| 节点 | `id` | `agent` | 含义 |
|------|------|---------|------|
| 1 | `extract` | `extract` | 第一步；`agent` 指向 `agents.extract` |
| 2 | `validate` | `validate` | 第二步 |
| 3 | `store` | `store` | 第三步 |

`id` 与 `agent` 可以不同（例如 `id: step_a`, `agent: extract`）；本文件为便于理解写成相同。

### `agents`（命令配置）

| 键 | `command` | 含义 |
|----|-----------|------|
| `extract` | `pattern_agent.py extract` | 第一步子进程 |
| `validate` | `pattern_agent.py validate` | 第二步 |
| `store` | `pattern_agent.py store` | 第三步 |

| 公共字段 | 取值 | 含义 |
|----------|------|------|
| `cwd` | `"."` | 在**执行 agentork 时**的当前目录（应在仓库根） |
| `timeout_sec` | `30` | 单步最长 30 秒；改为 **`-1`** 则不超时，等到脚本结束 |

## 怎样改成自己的项目

1. 复制 `01-sequential.yaml` 为项目根 `agentork.yaml`。
2. 编写 `scripts/extract.py`、`validate.py`、`store.py`（读 `AGENTORK_INPUT_FILE`，打印 JSON）。
3. 修改 `agents` 里三条 `command` 指向你的脚本。
4. 在项目根：`agentork run -c agentork.yaml --inputs '{"workspace":"/你的项目路径"}'`。

## 下一步

并行见 [02-parallel.md](02-parallel.md)。
