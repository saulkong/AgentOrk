# YAML 配置参考

入门模板**场景与逐字段说明**见 [tests/patterns/workflows/starter/](../../tests/patterns/workflows/starter/)（每个 YAML 旁有同名 `.md`）。

完整英文字段说明见 [docs/en/yaml-reference.md](../en/yaml-reference.md)。

## 顶层字段

| 字段 | 说明 |
|------|------|
| `name` | 工作流名称（必填） |
| `workflow.pattern` | `sequential` / `parallel` / `evaluator_optimizer` |
| `collaboration.pattern` | 五种协同模式之一 |
| `state.base_dir` | 运行目录，支持 `{run_id}` |
| `graph.nodes` | 节点列表 |
| `graph.edges` | 边：`from` / `to`（可为列表） |
| `agents` | 智能体 ID → CLI 配置 |

## 并行

```yaml
parallelism:
  mode: max    # 或 fixed
  limit: 3
```

## 输入来源

- `upstream`：上游节点输出
- `state`：状态字段
- `file`：文件路径模板
- `literal`：静态值
- `peer`：同级并行节点

## 智能体命令占位符

`{input_file}`、`{run_dir}`、`{run_id}`、`{node_id}`、`{task_id}`

环境变量：`AGENTORK_INPUT_FILE`、`AGENTORK_NODE_ID` 等。

## 智能体 `agents`

| 字段 | 说明 |
|------|------|
| `command` | 子进程参数列表 |
| `cwd` | 工作目录；`"."` 为执行 `agentork` 时的当前目录 |
| `timeout_sec` | 单步最长秒数（默认 `300`）；**`-1` 表示不超时**，一直等到进程结束 |
| `retries` | 失败重试次数 |
