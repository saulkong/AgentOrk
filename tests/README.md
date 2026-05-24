# 测试目录说明

本目录包含 AgentOrk 的 **自动化测试**（`test_*.py`）与 **集成样例说明**（子目录文档）。

| 路径 | 内容 |
|------|------|
| `test_schema.py` | YAML 配置与 Pydantic schema 校验 |
| `test_executor.py` | 使用 `examples/*.yaml` 与 mock CLI 智能体的图执行集成测试 |
| `test_api.py` | FastAPI 路由与后台执行 |
| `test_monitor.py` | 监控事件与面板相关逻辑 |
| [`ai-pipeline/README.md`](ai-pipeline/README.md) | **AI Pipeline 脚本样例**：无 LLM 的编排端到端演示（代码与数据流说明） |
| [`patterns/README.md`](patterns/README.md) | **模式测试**：4 个入门 YAML + `matrix_specs.py`（3×5 矩阵）+ `test_patterns_matrix.py` |

运行单元/集成测试（在仓库根目录）：

```bash
pip install -e ".[dev]"
pytest tests/ -q
```

AI Pipeline 样例源码位于 `examples/ai-pipeline/`，运行方式见 [`ai-pipeline/README.md`](ai-pipeline/README.md)。
