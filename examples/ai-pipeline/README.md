# AI Pipeline 集成示例（非框架约定）

用纯脚本模拟 orchestrator / gen / rev / act，验证 AgentOrk 编排能力。

> **重要**：本示例在 `workspace` 下自建 `ai-tests/`、`ai-reports/`、`ai-tasks/` 三个目录名，仅为演示方便，**不是 AgentOrk 框架要求**。你自己的项目可任意命名目录结构，只需在脚本里读写 `workspace` 即可。目录名集中在 [`scripts/common.py`](scripts/common.py) 的 `DIR_*` 常量中，fork 时可改。

**详细说明**：[`tests/ai-pipeline/README.md`](../../tests/ai-pipeline/README.md)  
**YAML 说明**：见本目录 `workflow*.yaml` 首行注释与 [examples/README.md](../README.md)

## 运行

在仓库根目录：

```bash
pip install -e .

agentork run -c examples/ai-pipeline/workflow-gen-rev-act.yaml \
  --inputs '{"workspace": "/tmp/my-run", "source_dir": "/path/to/source/files"}'
```

`workspace`：本次运行写入演示产物的根目录（建议用临时目录，**不必**放在仓库根）。

`source_dir`：只读，待扫描的源文件目录。

## 本示例会写的目录（均在 workspace 下）

| 路径 | 说明 |
|------|------|
| `ai-tasks/tasks.md` | 任务队列与状态追加日志 |
| `ai-tasks/stage/{task_id}.json` | 方案 2：gen_rev → act 的中间结果 |
| `ai-tests/` | gen/rev 阶段文件镜像 |
| `ai-reports/` | 报告镜像 + `final.md` |

## 脚本

- `orch_prepare.py` — 建演示目录、扫描 `source_dir`、生成任务列表
- `task_worker.py` — 方案 1：单进程内 gen → (rev+gen)×4 → act
- `gen_rev.py` / `act.py` — 方案 2：两节点流水线
- `gen.py` / `rev.py` — 方案 1 子步骤
- `orch_finalize.py` — 汇总 `ai-reports` → `final.md`

## 方案 2 数据流

```text
orchestrator → gen_rev (并行≤2) → stage JSON
            → act (并行≤2)     → ai-reports
            → finalize
```
