# 架构说明

AgentOrk 将 **编排** 与 **智能体实现** 分离。智能体是外部 CLI 进程；框架负责构图、I/O 路由、并行控制与持久化。

## 模块

| 模块 | 职责 |
|------|------|
| `config/` | Pydantic YAML 模型与加载 |
| `state/` | LangGraph `AgentOrkState` + 文件存储 |
| `io/` | 输入输出解析（上游、状态、文件、字面量、同级） |
| `agents/` | CLI 子进程执行 |
| `patterns/` | 工作流与协同模式构建器 |
| `graph/` | LangGraph 图编译 |
| `engine/` | 运行生命周期 |
| `api/` | FastAPI REST 服务 |

## 工作流模式

| 模式 | 场景 |
|------|------|
| `sequential` | 强依赖流水线 |
| `parallel` | 独立任务扇出/扇入 |
| `evaluator_optimizer` | 生成-评估迭代 |

## 协同模式

| 模式 | 场景 |
|------|------|
| `generator_verifier` | 生成-验证循环 |
| `orchestrator_subagent` | 调度与子智能体 |
| `agent_teams` | 常驻 worker 池 |
| `message_bus` | 事件驱动 |
| `shared_state` | 共享状态协作 |

顶层 `workflow.pattern` 与 `collaboration.pattern` 选择默认模板；复杂拓扑用 `graph.nodes` / `graph.edges` 覆盖。

## 组合顺序、并行与循环

使用 `workflow.pattern: composite`（或显式写好 `graph.edges`）可在同一工作流中组合：

1. **顺序** — `A -> B -> C` 链式边
2. **并行扇出/扇入** — 一对多、多对一：
   ```yaml
   - from: orchestrator
     to: [security_scan, style_scan]
   - from: [security_scan, style_scan]
     to: aggregator
   ```
3. **评估-优化循环** — 配置 `loops:`，由框架连接「评估 → 计数 → 继续生成或退出到 `on_success`」：

   ```yaml
   loops:
     - id: refine
       generator_node: draft
       evaluator_node: review
       max_iterations: 3
       on_success: publish
   ```

完整示例见 [`examples/combined_pipeline.yaml`](../../examples/combined_pipeline.yaml)。

## 状态

默认 **文件后端**：

- `manifest.json`
- `nodes/{id}/input.json`、`output.json`
- `logs/{id}.log`

LangGraph 状态保存索引与合并字段，大 payload 落盘。

## 参考

- [Anthropic 工作流模式](https://claude.com/blog/common-workflow-patterns-for-ai-agents-and-when-to-use-them)
- [Anthropic 协同模式](https://claude.com/blog/multi-agent-coordination-patterns)
