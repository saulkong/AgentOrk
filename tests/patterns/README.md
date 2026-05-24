# 工作流 × 协同模式测试

参考 [Anthropic 3 工作流 + 5 协同模式](https://cloud.tencent.com/developer/article/2658826)。用 **秒级脚本** 代替 LLM，验证 AgentOrk 编排。

## 上手路径（推荐）

**只需看 4 个入门 YAML**（每个约 20–40 行，无重复 `termination` / 空 `edges`）：

| 文件 | 说明 |
|------|------|
| [`workflows/starter/01-sequential.yaml`](workflows/starter/01-sequential.yaml) | 顺序：extract → validate → store（三步各一 agent） |
| [`workflows/starter/02-parallel.yaml`](workflows/starter/02-parallel.yaml) | 并行：调度 → 两 worker → 汇总 |
| [`workflows/starter/03-loop.yaml`](workflows/starter/03-loop.yaml) | 评估-优化：生成 + 验证循环 |
| [`workflows/starter/04-composite.yaml`](workflows/starter/04-composite.yaml) | 组合：并行 + 循环 + 总线 + 共享状态 |

每个 starter：**说明与 YAML 同目录**（如 [`01-sequential.md`](workflows/starter/01-sequential.md)），索引 [`workflows/starter/README.md`](workflows/starter/README.md)。

```bash
cd /path/to/AgentOrk
pip install -e ".[dev]"
agentork run -c tests/patterns/workflows/starter/01-sequential.yaml \
  --inputs '{"workspace": "/tmp/demo"}'
```

### 最小字段（够跑即可）

```yaml
name: my-flow
workflow:
  pattern: sequential    # sequential | parallel | evaluator_optimizer | composite
collaboration:
  pattern: orchestrator_subagent   # 五种协同之一，作语义标签

graph:
  nodes:
    - {id: extract, agent: extract}
    - {id: validate, agent: validate}
  # 顺序流：每步不同 agent；并行分支可对 worker_a/worker_b 各配 agents（见 02-parallel.yaml）

agents:
  extract:
    command: ["python3", "path/to/extract.py"]
    cwd: "."
  validate:
    command: ["python3", "path/to/validate.py"]
    cwd: "."
```

**可省略**（有默认值）：`version`、`state.backend`、`termination`、`edges: []`。

**按需再加**：`input.sources`、`output.targets`、`parallelism`、`loops` / `evaluator_optimizer`。

`--inputs` 里的 `workspace`、`source_dir` 会自动注入各节点（无需每个节点写 `from: state`）。

## 3×5 全矩阵（CI 用，不必手改）

15 种「工作流 × 协同」+ 1 个组合场景，由 [`matrix_specs.py`](matrix_specs.py) **在内存中构建**，不落地 16 个大 YAML，避免复制粘贴。

```bash
pytest tests/test_patterns_matrix.py -v
```

改矩阵逻辑只改 `matrix_specs.py` 一处。

## 脚本

[`scripts/pattern_agent.py`](scripts/pattern_agent.py)：`command` 最后一个参数为 **role**（`orchestrator`、`generator`、`verifier`、`subagent`、`publisher`、`shared` 等）。

## 与 `examples/` 区别

| 目录 | 用途 |
|------|------|
| `tests/patterns/workflows/starter/` | **给人看的** 最简模板 |
| `tests/patterns/matrix_specs.py` | **给 CI 的** 全组合 |
| `examples/ai-pipeline/` | 业务流水线（扫目录、gen/rev/act） |

## 以前为什么显得「臃肿」

- 16 个 YAML 重复写 `agents`、`state`、`termination`、`edges: []`
- `sequential` 与 `evaluator_optimizer` 叠在同一文件
- `multi` 图里 `draft→review` 边与 `loops` 重复

现已收敛：**入门 4 文件 + 矩阵 Python 生成**。

更多字段见 [`docs/zh/yaml-reference.md`](../../docs/zh/yaml-reference.md)。
