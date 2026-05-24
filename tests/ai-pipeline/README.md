# AI Pipeline 测试样例 — 代码说明

本文档说明 **无大模型** 的 AI Pipeline 集成样例：用 Python 脚本模拟 orchestrator / gen / rev / act，验证 AgentOrk 的编排、并行限流与 I/O 解析。

- **样例根目录**：[`examples/ai-pipeline/`](../../examples/ai-pipeline/)
- **工作流定义**：`workflow.yaml`（方案 1）、`workflow-gen-rev-act.yaml`（方案 2）
- **脚本目录**：`examples/ai-pipeline/scripts/`

该样例**不**由 `pytest` 默认执行；需在仓库根目录手动 `agentork run`。框架侧的 mock 图测试见 [`tests/test_executor.py`](../test_executor.py)。

**关于 `ai-tests` / `ai-reports` / `ai-tasks`**：仅为本示例脚本在 `workspace` 下使用的目录名（见 `examples/ai-pipeline/scripts/common.py` 中 `DIR_*`），**不是 AgentOrk 通用规范**。开源用户应把 `workspace` 指到临时目录或自有项目路径，不必在仓库根生成这三类文件夹。

---

## 1. 设计目标

| 目标 | 实现方式 |
|------|----------|
| 不依赖 LLM | 每个「智能体」是 `python3` 子进程脚本 |
| 模拟真实流水线 | 扫描源目录 → 多任务 → gen/rev 循环 → 写报告 → 汇总 |
| 验证编排能力 | `parallelism.limit: 2`、orchestrator → subagent、`upstream` / `state` / `file` I/O |
| 可观测 | 示例 workspace 下的 `tasks.md`（本 demo 放在 `ai-tasks/`）、以及 `.agentork/runs/{run_id}/` 引擎日志 |

业务语义是**占位**的（在文件末尾追加 `[gen]`、`[rev-loop]` 等标记），重点在 **AgentOrk 如何调度和传参**。

---

## 2. 目录与文件一览

```text
examples/ai-pipeline/
├── workflow.yaml                 # 方案 1：单 dispatch 节点（task_worker）
├── workflow-gen-rev-act.yaml     # 方案 2：gen_rev → act 两节点
├── README.md                     # 快速运行指引（简短）
└── scripts/
    ├── common.py                 # 公共：读入参、workspace、task_id 规范化
    ├── orch_prepare.py           # 编排器：建目录、扫源、生成任务列表
    ├── orch_finalize.py          # 收尾：汇总 ai-reports → final.md
    ├── task_worker.py            # 方案 1：单任务内串联 gen/rev/act
    ├── gen.py / rev.py           # 方案 1 子步骤（由 task_worker 子进程调用）
    ├── gen_rev.py                # 方案 2：合并 gen+rev 循环，写 stage JSON
    └── act.py                    # 方案 2：读 stage，写 ai-reports
```

运行后在 **`workspace`**（`--inputs` 里的路径，通常为仓库根）生成：

| 路径 | 含义 |
|------|------|
| `ai-tasks/tasks.md` | 任务队列摘要 + 各阶段追加的状态行 |
| `ai-tasks/task_queue.json` | 机器可读任务列表 |
| `ai-tasks/stage/{task_id}.json` | 方案 2：gen_rev 产出，供 act 读取 |
| `ai-tests/{rel_path}` | 各源文件的 gen/rev 镜像（追加标记行） |
| `ai-reports/{rel_path}` | 报告镜像 + `final.md` 汇总 |

---

## 3. AgentOrk 如何调用脚本

所有脚本通过 **同一约定** 接收输入：

1. 优先读环境变量 `AGENTORK_INPUT_FILE` 指向的 JSON 文件（框架 CLI Runner 写入）。
2. 否则从 stdin 读 JSON。
3. 成功时向 **stdout** 打印一行 JSON（作为节点输出）；非 0 退出码表示失败。

并行子任务时，框架会把编排器下发的 **单条任务** 合并进 input，字段名是 `id`（不是 `task_id`）。`common.task_fields()` 会做兼容：

```python
task_id = data.get("task_id") or data.get("id")
```

---

## 4. 脚本说明（按执行顺序）

### 4.1 `common.py`

| 函数 | 作用 |
|------|------|
| `load_input()` | 从 `AGENTORK_INPUT_FILE` 或 stdin 加载 JSON |
| `workspace_from(data)` | 解析 `workspace`（支持 list；无 workspace 时用 `payload`） |
| `task_id_from(data)` | `task_id` 或 `id` |
| `task_fields(data)` | 返回 `task_id`、`rel_path`、`filename`、`source_path` |
| `append_tasks_md(...)` | 向 `ai-tasks/tasks.md` 追加一条时间戳状态 |
| `stage_path(root, task_id)` | `ai-tasks/stage/{task_id}.json` 路径 |

### 4.2 `orch_prepare.py`（节点 `orchestrator`）

**输入**（`--inputs` 或上游 state）：

- `workspace`：工作区根目录
- `source_dir`：要扫描的源文件目录（默认示例路径可在脚本内改）
- `target_node`（可选）：只给指定图节点分发任务；省略则所有并行节点共享同一任务列表

**行为**：

1. 创建 `ai-tests`、`ai-reports`、`ai-tasks`。
2. 递归列出 `source_dir` 下所有文件，生成 `task-0001` … 任务项：`id`、`filename`、`rel_path`、`source_path`。
3. 写 `tasks.md`、`task_queue.json`。
4. stdout 输出 `{ workspace, source_dir, tasks, task_count }`，YAML 通过 `output.targets` 写入 state 的 `tasks` / `workspace`。

### 4.3 方案 1：`task_worker.py` + `gen.py` + `rev.py` + `act.py`

**图**：`orchestrator` → `dispatch`（`task_worker`，并行 ≤2）→ `finalize`。

`task_worker` 对**单个任务**执行：

```text
gen(iter=0) → (rev[loop] + gen)×4 → rev[phase=report] → act
```

| 脚本 | 作用 |
|------|------|
| `gen.py` | 首次从 `source_path` 复制到 `ai-tests/{rel_path}`，追加 `[gen] task=… iter=…` |
| `rev.py` | `phase=loop`：在 `ai-tests` 追加 `[rev-loop]`；`phase=report`：复制到 `ai-reports` 并追加 `[rev-report]` |
| `act.py` | 从 `ai-tests` 复制到 `ai-reports`，追加 `[act] …`（方案 1 由 task_worker 在最后调用） |

`task_worker` 用临时 JSON + `subprocess` 调用上述脚本（与 AgentOrk 调外层脚本的方式类似）。

### 4.4 方案 2：`gen_rev.py` + `act.py`

**图**：`orchestrator` → `gen_rev`（并行 ≤2）→ `act`（并行 ≤2）→ `finalize`。

| 脚本 | 作用 |
|------|------|
| `gen_rev.py` | 镜像源文件到 `ai-tests`；模拟最多 4 轮 rev/gen（追加行）；写 `ai-tasks/stage/{task_id}.json`（含 `content_preview` 等） |
| `act.py` | 读 stage JSON（或 input 内嵌 stage）；把 `ai-tests` 内容写入 `ai-reports`；追加 `[act]` 行 |

YAML 中 `act` 的 input 含 `from: file` 路径 `ai-tasks/stage/{task_id}.json`，框架在并行时用当前任务的 `id` 渲染路径。

### 4.5 `orch_finalize.py`（节点 `finalize`）

**输入**：`workspace`；可选 `dispatch_results` / `act_results`（用于统计，当前计数逻辑较宽松）。

**行为**：遍历 `ai-reports` 下除 `final.md` 外的文件，拼成 `ai-reports/final.md`，并在 `tasks.md` 追加 finalize 记录。

---

## 5. 两种工作流对比

### 方案 1 — `workflow.yaml`

```text
orchestrator (orch_prepare)
    │
    ▼
dispatch (task_worker)  parallelism: max, limit: 2
    │  每个子进程：内部 gen/rev/act 全做完
    ▼
finalize (orch_finalize)
```

- **优点**：一个子 agent 完成整条「微流水线」，图结构简单。
- **缺点**：gen/rev/act 无法作为独立图节点扩缩或替换。

### 方案 2 — `workflow-gen-rev-act.yaml`（推荐）

```text
orchestrator
    │
    ▼
gen_rev (gen_rev.py)     parallelism: max, limit: 2
    │  → ai-tasks/stage/{task_id}.json
    ▼
act (act.py)             parallelism: max, limit: 2
    │  → ai-reports/*
    ▼
finalize
```

- **优点**：阶段拆分清晰，act 显式依赖 stage 文件，更贴近「多智能体协作」。
- **注意**：`on_error: fail` 在节点失败时目前仍可能进入后续节点（框架层行为，见主项目 issue/后续改进）。

---

## 6. 运行示例

在仓库根目录（将路径换成你的环境）：

```bash
pip install -e .

# 方案 1
agentork run -c examples/ai-pipeline/workflow.yaml \
  --inputs '{"workspace": "/path/to/AgentOrk", "source_dir": "/path/to/source"}'

# 方案 2
agentork run -c examples/ai-pipeline/workflow-gen-rev-act.yaml \
  --inputs '{"workspace": "/path/to/AgentOrk", "source_dir": "/path/to/source"}'
```

可选 `--dashboard` 打开运行监控。

**检查成功**：

- `ai-tests` 下文件数 = 源目录文件数
- 方案 2：`ai-tasks/stage/*.json` 数量一致
- `ai-reports/final.md` 存在且包含各 `rel_path` 片段
- `tasks.md` 末尾有 `completed` / `gen_rev:completed` 等记录

---

## 7. 任务对象字段约定

编排器下发的每条任务（并行时注入 agent input）：

| 字段 | 说明 |
|------|------|
| `id` | 任务 ID，如 `task-0001`（脚本内统一为 `task_id`） |
| `filename` | 文件名 |
| `rel_path` | 相对 `source_dir` 的路径 |
| `source_path` | 源文件绝对路径 |
| `target_node` | 可选；仅匹配该 id 的图节点处理此任务 |

---

## 8. 与自动化测试的关系

| 测试 | 覆盖范围 |
|------|----------|
| `tests/test_executor.py` | `examples/sequential_pipeline.yaml` 等 **mock 智能体** 图，不跑 ai-pipeline |
| 本文档样例 | 手动 `agentork run`，验证真实子进程、文件 I/O、并行与 orchestrator 模式 |

若要为 ai-pipeline 增加 CI，可新增 `tests/test_ai_pipeline.py`：在临时目录准备少量源文件，跑 `WorkflowExecutor.from_path(...)` 并断言 `ai-reports/final.md` 存在（运行时间较长，需单独标记 `@pytest.mark.slow`）。

---

## 9. 扩展与修改提示

- 修改循环次数：改 `task_worker.py` / `gen_rev.py` 中的 `MAX_LOOP`。
- 换源目录：仅改 `--inputs` 的 `source_dir`，无需改 YAML。
- 只让某一节点消费任务：在 `--inputs` 中加 `"target_node": "gen_rev"` 等（需与图节点 `id` 一致）。
- 新增图节点：在 YAML 增加 `agents` 与 `graph.nodes`，脚本继续通过 `AGENTORK_INPUT_FILE` 收参即可。

更短的运行说明见 [`examples/ai-pipeline/README.md`](../../examples/ai-pipeline/README.md)。
