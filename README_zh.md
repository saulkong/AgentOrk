**AgentOrk**

工作流编排多智能体

[English](README.md) · **[简体中文](README_zh.md)**

[快速开始](#快速开始) · [工作原理](#工作原理) · [特性](#特性) · [用法](#用法) · [文档](#文档)

**AgentOrk** 是面向 **多智能体** 的编排框架。将外部命令（Python 脚本、Claude Code CLI、Cursor CLI、Shell、远程包装等）接入声明式工作流，由框架负责图执行、I/O 解析、并行限流与运行持久化。

---

## 快速开始

```bash
pip install agentork                    # 或克隆后：pip install -e ".[dev]"
agentork validate -c tests/patterns/workflows/starter/01-sequential.yaml
agentork run -c tests/patterns/workflows/starter/01-sequential.yaml \
  --inputs '{"workspace": "/tmp/agentork-demo"}'
```

打开监控面板（可选）——与上面同一条工作流：

```bash
agentork run -c tests/patterns/workflows/starter/01-sequential.yaml \
  --inputs '{"workspace": "/tmp/agentork-demo"}' \
  --dashboard
# 或任意一次运行后：agentork dashboard  →  http://127.0.0.1:7979/monitor/
```

需要 **Python 3.10+**。框架运行状态在 `.agentork/runs/{run_id}/`；业务产物写在 `--inputs` 里 `workspace` 指向的目录。

**从源码开发：**

```bash
git clone https://github.com/agentork/agentork.git
cd agentork
pip install -e ".[dev]"
pytest -v
```

---

## 工作原理

```text
  workflow.yaml          agents：外部命令（脚本、CLI 等）
        │                         │
        ▼                         ▼
  ┌─────────────┐    子进程调用    ┌──────────────┐
  │  工作流引擎  │ ───────────────► │  AgentOrk    │
  │             │ ◄─────────────── │  运行状态    │
  └─────────────┘   JSON 输入输出  └──────────────┘
        │
        ▼
  .agentork/runs/{run_id}/   manifest、日志、节点 I/O
```

1. 在 YAML 中定义 **节点**、**边** 和 `**agents`**（`command`、`cwd`、`timeout`）。
2. **AgentOrk** 执行工作流图，从 upstream / state / file 解析输入，按节点启动子进程。
3. 子进程 **stdout 输出 JSON** 作为节点结果；可配置 `**parallelism`** 对 `tasks` 列表并行分发。
4. `**loops`** / `**evaluator_optimizer`** 实现生成器 ↔ 评估器循环，直到通过条件或达到最大轮次。

### 工作流模式


| 模式                    | 适用场景                   |
| --------------------- | ---------------------- |
| `sequential`          | 顺序流水线 A → B → C        |
| `parallel`            | 扇出 / 扇入 — 一对多再汇总       |
| `evaluator_optimizer` | 生成 + 评审，直到质量达标         |
| `composite`           | 用显式 `edges` 组合顺序、并行与循环 |


### 协同模式

通过节点 `role` 与顶层 `collaboration.pattern` 表达语义；复杂拓扑请用 `composite` + 手写 `edges`。


| 模式                      | 典型结构                   |
| ----------------------- | ---------------------- |
| `generator_verifier`    | 生成 → 验证 → 重试           |
| `orchestrator_subagent` | 编排器产出 `tasks` → 并行子智能体 |
| `agent_teams`           | 负责人 + worker 池         |
| `message_bus`           | 发布 / 订阅式步骤             |
| `shared_state`          | 通过 `workspace` 下共享文件协作 |


延伸阅读：[架构说明](docs/zh/architecture.md) · [入门 YAML](tests/patterns/workflows/starter/) · [3×5 模式测试](tests/patterns/README.md)

---

## 特性


| 特性            | 说明                                     |
| ------------- | -------------------------------------- |
| **YAML 工作流**  | 节点、边、I/O、输出目标、并行配置                     |
| **多智能体**      | 节点命令由你提供的脚本或工具担任                       |
| **3 种工作流**    | 顺序、并行、评估-优化（及 composite）               |
| **5 种协同**     | 生成-验证、调度-子智能体、团队、总线、共享状态               |
| **并行调度**      | `parallelism.limit`，支持 `max` / `fixed` |
| **文件状态**      | `manifest.json`、节点 input/output、日志     |
| **事件流**       | `events.jsonl` 供监控与排错                  |
| **CLI**       | `validate`、`run`、`serve`、`dashboard`   |
| **HTTP API**  | 启停运行，可选 `AGENTORK_API_KEY`             |
| **监控 UI**     | `/monitor` 实时时间线                       |
| **Claude 插件** | 在编辑器中驱动 `agentork`                     |
| **示例**        | Mock 流水线、组合图、ai-pipeline 集成演示          |


---

## 用法

### 命令行


| 命令                                                                 | 说明                 |
| ------------------------------------------------------------------ | ------------------ |
| `agentork validate -c workflow.yaml`                               | 校验 YAML            |
| `agentork run -c workflow.yaml`                                    | 执行工作流              |
| `agentork run -c workflow.yaml --inputs '{"workspace":"/tmp/ws"}'` | 传入初始状态 / workspace |
| `agentork run -c workflow.yaml --dashboard`                        | 运行并打开监控            |
| `agentork serve --port 8080`                                       | HTTP API + 监控      |
| `agentork dashboard`                                               | 仅监控（默认 7979 端口）    |


### 在自己的项目里使用

`pip install agentork` 后，工作流放在**你的**仓库里（不在 AgentOrk 安装目录中）。常见目录结构：

```text
/path/to/my-project/
├── agentork.yaml
├── scripts/
│   ├── extract.py
│   ├── validate.py
│   └── store.py
└── .agentork/runs/          # 首次运行后生成（建议加入 .gitignore）
```

在项目根目录放置 `agentork.yaml`：

```yaml
name: my-project
workflow:
  pattern: sequential
collaboration:
  pattern: orchestrator_subagent

graph:
  nodes:
    - {id: extract, agent: extract}
    - {id: validate, agent: validate}
    - {id: store, agent: store}

agents:
  extract:
    command: ["python3", "scripts/extract.py"]
    cwd: "."
    timeout_sec: 300
  validate:
    command: ["python3", "scripts/validate.py"]
    cwd: "."
    timeout_sec: 300
  store:
    command: ["python3", "scripts/store.py"]
    cwd: "."
    timeout_sec: 300
```

顺序流通常**一步对应一条 `agents` 配置**。脚本需读取 `AGENTORK_INPUT_FILE` 中的 JSON，并向 stdout 输出 JSON（可参考 [examples/scripts/mock_agent.py](examples/scripts/mock_agent.py)）。

在**项目根目录**执行（YAML 里 `cwd: "."` 表示当前 shell 的工作目录）：

```bash
cd /path/to/my-project

agentork validate -c agentork.yaml

agentork run -c agentork.yaml \
  --inputs '{"workspace": "/path/to/my-project"}'
```

框架运行状态写在当前目录下的 `./.agentork/runs/{run_id}/`；业务产物写在 `--inputs` 里 `workspace` 指向的路径。其他项目换目录、换各自的 `agentork.yaml` 即可。

### YAML 配置

最小文件需要：`name`、`workflow.pattern`、`collaboration.pattern`、`graph`、`agents`。可选：`version`、`state`、`graph.edges`、`input` / `output`、`parallelism`、`loops`、`evaluator_optimizer`。

**顶层**


| 字段                      | 含义                                                               |
| ----------------------- | ---------------------------------------------------------------- |
| `name`                  | 工作流名称（必填）                                                        |
| `workflow.pattern`      | 边的构建方式：`sequential`、`parallel`、`evaluator_optimizer`、`composite` |
| `collaboration.pattern` | 协同语义标签（如 `orchestrator_subagent`、`generator_verifier`）           |


`**graph` — 执行图**


| 字段              | 含义                                                                   |
| --------------- | -------------------------------------------------------------------- |
| `graph`         | 定义步骤与（可选）边的块                                                         |
| `nodes`         | 节点列表，每个节点是一步                                                         |
| `nodes[].id`    | **节点**唯一 ID（边、`AGENTORK_NODE_ID`、日志；可与 `agent` 不同）                   |
| `nodes[].agent` | 对应 `agents:` 里的键，决定用哪条**命令配置**                                       |
| `nodes[].role`  | 可选角色（`orchestrator`、`subagent`、`generator` 等）                        |
| `graph.edges`   | 可选，`from` / `to`（节点 id 或列表）。`sequential` 且未写 edges 时自动连成 `A → B → C` |


`**agents` — 每步如何启动**


| 字段            | 含义                                          |
| ------------- | ------------------------------------------- |
| `agents`      | 智能体 id → 子进程配置                              |
| `agents.<id>` | 须与 `nodes[].agent` 一致（如 `worker`）           |
| `command`     | 参数列表，如 `["python3", "scripts/my_agent.py"]` |
| `cwd`         | 子进程工作目录；`"."` = 执行 `agentork` 时所在目录         |
| `timeout_sec` | 单次调用最长秒数（默认 `300`）；`**-1`** 表示不超时，等到执行结束    |


子进程从 `**AGENTORK_INPUT_FILE`** 读 JSON，向 **stdout 输出 JSON**。`--inputs` 里的 `workspace`、`source_dir` 会在配置允许时注入节点输入。

示例（与 [01-sequential.yaml](tests/patterns/workflows/starter/01-sequential.yaml) 一致；逐字段说明见 [01-sequential.md](tests/patterns/workflows/starter/01-sequential.md)）：

```yaml
graph:
  nodes:
    - {id: extract, agent: extract}
    - {id: validate, agent: validate}
    - {id: store, agent: store}

agents:
  extract:
    command: ["python3", "scripts/extract.py"]
    cwd: "."
  validate:
    command: ["python3", "scripts/validate.py"]
    cwd: "."
  store:
    command: ["python3", "scripts/store.py"]
    cwd: "."
```

并行场景见 [02-parallel.md](tests/patterns/workflows/starter/02-parallel.md)。

完整字段：[docs/zh/yaml-reference.md](docs/zh/yaml-reference.md)。

### 工作流模板

入门模板：**说明与 YAML 在同一目录** [starter/](tests/patterns/workflows/starter/)


| YAML                                                                      | 说明文档                                                                  |
| ------------------------------------------------------------------------- | --------------------------------------------------------------------- |
| [01-sequential.yaml](tests/patterns/workflows/starter/01-sequential.yaml) | [01-sequential.md](tests/patterns/workflows/starter/01-sequential.md) |
| [02-parallel.yaml](tests/patterns/workflows/starter/02-parallel.yaml)     | [02-parallel.md](tests/patterns/workflows/starter/02-parallel.md)     |
| [03-loop.yaml](tests/patterns/workflows/starter/03-loop.yaml)             | [03-loop.md](tests/patterns/workflows/starter/03-loop.md)             |
| [04-composite.yaml](tests/patterns/workflows/starter/04-composite.yaml)   | [04-composite.md](tests/patterns/workflows/starter/04-composite.md)   |


更多：[examples/](examples/) · 目录索引：[starter/README.md](tests/patterns/workflows/starter/README.md)

```bash
agentork run -c tests/patterns/workflows/starter/01-sequential.yaml \
  --inputs '{"workspace": "/tmp/agentork-demo"}'
```

`--inputs` 中的 `workspace`、`source_dir` 会自动注入各节点（在脚本支持的前提下）。

### HTTP API

```bash
export AGENTORK_AUTH_DISABLED=1   # 仅开发；或：export AGENTORK_API_KEY=你的密钥
agentork serve --port 8080
```


| 方法     | 路径                               | 说明   |
| ------ | -------------------------------- | ---- |
| `POST` | `/api/v1/runs`                   | 启动运行 |
| `GET`  | `/api/v1/runs/{run_id}`          | 查询状态 |
| `POST` | `/api/v1/runs/{run_id}/complete` | 标记完成 |
| `POST` | `/api/v1/runs/{run_id}/cancel`   | 取消   |


详见 [docs/en/api.md](docs/en/api.md)。

### Claude Code 插件

```text
/plugin marketplace add <your-org>/AgentOrk
```

见 `[claude-plugin/](claude-plugin/)` 与 [docs/en/plugin.md](docs/en/plugin.md)。

---

## 项目结构

```text
agentork/
├── src/agentork/           # 框架核心
├── examples/               # 示例 YAML 与 mock 脚本
├── tests/                  # 测试与 starter / 模式矩阵
├── docs/en/ · docs/zh/     # 文档
├── claude-plugin/          # Claude Code 插件
├── pyproject.toml
├── README.md · README_zh.md
└── LICENSE
```

---

## 配置

### 环境变量


| 变量                                     | 说明                  | 默认               |
| -------------------------------------- | ------------------- | ---------------- |
| `AGENTORK_API_KEY`                     | `agentork serve` 鉴权 | —                |
| `AGENTORK_AUTH_DISABLED`               | 设为 `1` 关闭 API 鉴权    | 关                |
| `AGENTORK_MONITOR_PORT`                | `dashboard` 端口      | `7979`           |
| `AGENTORK_RUNS_ROOT`                   | 监控扫描的运行目录           | `.agentork/runs` |
| `AGENTORK_MONITOR_NO_BROWSER`          | `1` 不自动打开浏览器        | 关                |
| `AGENTORK_RUN_ID` / `AGENTORK_NODE_ID` | 运行器注入               | —                |
| `AGENTORK_INPUT_FILE`                  | 子进程 JSON 输入路径       | —                |
| `AGENTORK_TASK_ID`                     | 并行子任务 ID            | —                |


子进程应读取 `**AGENTORK_INPUT_FILE**`，并向 **stdout 打印 JSON**（参考 [examples/scripts/mock_agent.py](examples/scripts/mock_agent.py)）。

---

## 文档


| English                                                         | 中文                                              |
| --------------------------------------------------------------- | ----------------------------------------------- |
| [Architecture](docs/en/architecture.md)                         | [架构](docs/zh/architecture.md)                   |
| [YAML reference](docs/en/yaml-reference.md)                     | [YAML 参考](docs/zh/yaml-reference.md)            |
| [API](docs/en/api.md)                                           | —                                               |
| [Plugin](docs/en/plugin.md)                                     | —                                               |
| [Monitor](docs/en/monitor.md)                                   | [监控](docs/zh/monitor.md)                        |
| [Pattern tests](tests/patterns/README.md)                       | [AI pipeline](tests/ai-pipeline/README.md)      |
| [Workflow template index](docs/en/workflow-templates.md)        | [模板索引](docs/zh/workflow-templates.md)           |
| [Starter templates](tests/patterns/workflows/starter/README.md) | [starter 目录](tests/patterns/workflows/starter/) |


---

## 参与贡献

```bash
git clone https://github.com/agentork/agentork.git
cd agentork
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -v
ruff check src tests
```

见 [CONTRIBUTING.md](CONTRIBUTING.md)、[SECURITY.md](SECURITY.md)、[CHANGELOG.md](CHANGELOG.md)。

---

## 许可证

MIT — 见 [LICENSE](LICENSE)。

pip install agentork · 声明式工作流 · 编排多智能体协作