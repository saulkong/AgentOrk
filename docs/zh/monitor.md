# 本地监控面板

AgentOrk 提供浏览器监控页，参考 [Claude Code context-timeline](https://github.com/davila7/claude-code-templates/tree/main/cli-tool/components/hooks/monitoring)，并针对工作流编排做了适配。

## 如何知道 run_id？

每次执行工作流都会生成一个 **UUID** 作为 `run_id`，用来定位 `.agentork/runs/{run_id}/` 和监控页。他人查看过程监控时，可用下面任一方式获取（**不必手抄完整 UUID** 的情况见第 3 条）。

| 方式 | 说明 |
|------|------|
| **1. 运行命令输出** | `agentork run ...` 结束后终端会打印 `Run ID: a02b4e59-...` 和 `Run dir: ...` |
| **2. 带监控链接运行** | 加 `--dashboard` 会多打一行 `Monitor: http://127.0.0.1:7979/monitor/?run_id=...`，把链接发给同事即可 |
| **3. 监控页下拉框** | 只开 `agentork dashboard`（不带 `--run-id`），页面顶部 **Run** 下拉列出当前目录下最近运行，选一条即可 |
| **4. 看目录名** | 在项目根（或 `--runs-root` 指向处）打开 `.agentork/runs/`，每个子文件夹名就是 `run_id` |
| **5. manifest** | 打开 `.agentork/runs/<某目录>/manifest.json`，字段 `"run_id"` |
| **6. HTTP API** | `GET http://127.0.0.1:7979/api/monitor/runs`（或 `serve` 同端口）返回 `runs[]`，含 `run_id`、`status`、时间等 |

注意：

- 监控进程扫描的是**启动 `dashboard` 时当前工作目录**下的 `.agentork/runs/`（可用 `--runs-root` 改路径）。在 A 目录跑 workflow、在 B 目录开监控，会看不到那次运行。
- URL 里可只写 **run_id 前缀**（至少 4 个字符），服务端会匹配目录名，例如 `?run_id=a02b4e59`。

自定义 ID：启动时指定 `agentork run -c workflow.yaml --run-id my-demo-01`（需保证唯一）。

## 启动

```bash
agentork dashboard
# 默认 http://127.0.0.1:7979/monitor/  （页内下拉选择 run_id）

agentork dashboard --run-id <运行ID>

agentork serve
# 同时提供 http://127.0.0.1:8080/monitor/
```

运行工作流时打印监控链接：

```bash
agentork run -c examples/combined_pipeline.yaml --dashboard
```

## 界面内容

1. **工作流拓扑** — 各环节、边、循环、并行组及智能体数量
2. **整体作业状态** — 运行状态、当前节点、工作流/协同模式
3. **智能体实例**（左栏）— 点 **「全部实例」** 或多列对比；点某条如 `task-0001 · a.txt · gen@0` 只看该实例
4. **上下文时间线** — 按 **实例** 分列（不是按图节点名挤在一列），最新在上
5. **智能体详情** — 点击下方 **工作流环节**（orchestrator / dispatch）查看节点级 I/O 与日志

### 看不到「智能体实例」？

1. **强刷页面**（Cmd+Shift+R），确保加载最新 `dashboard.html`。
2. **重启监控**：旧进程可能不返回 `instances` 字段——在项目根执行 `agentork dashboard --run-id <你的run_id>`。
3. **用带子步骤的 run**：例如 `examples/ai-pipeline` 且已重跑；仅 sequential 示例可能只有 orchestrator 等少量实例。
4. 左栏在 **「工作流环节」** 标题下方、节点卡片 **上方**；有并行/telemetry 时才会出现列表。

## 数据来源

直接读取 `.agentork/runs/{run_id}/`，无需额外上报服务。

智能体可在 `nodes/{node_id}/telemetry.jsonl` 写入工具调用记录，框架会在节点结束时合并到时间线。

详见 [docs/en/monitor.md](../en/monitor.md)。
