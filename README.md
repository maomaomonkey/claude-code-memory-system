# Claude Code Memory System / Claude Code 本地记忆系统

> 基于 **Nested Learning** 和 **MemSifter** 论文的完整本地记忆实现
>
> Phase 1-6 全部完成 - 2026-04-06

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## 核心特性

- 三层记忆架构（工作记忆/项目记忆/领域知识）
- 混合检索（BM25 + 语义 + Qwen 重排序）
- 自动记忆捕获（Hook 集成）
- 元记忆优化（策略学习、意图预测）
- CLI 管理工具
- 完整的导出/导入功能

## 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                    应用层 (Application Layer)                │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐          │
│  │ Claude Code │  │ memory_cli  │  │   Hooks     │          │
│  └─────────────┘  └─────────────┘  └─────────────┘          │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                    业务层 (Business Layer)                   │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐          │
│  │ WorkingMem  │  │ ProjectMem  │  │ DomainKnow  │          │
│  │  (会话级)    │  │  (项目级)    │  │  (领域级)    │          │
│  └─────────────┘  └─────────────┘  └─────────────┘          │
│  ┌─────────────┐  ┌─────────────┐                           │
│  │ MetaMemory  │  │  Hybrid     │                           │
│  │  (优化)     │  │  Retriever  │                           │
│  └─────────────┘  └─────────────┘                           │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                    服务层 (Service Layer)                    │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐          │
│  │  Ollama     │  │  StepCLaw   │  │   BM25      │          │
│  │  (LLM)      │  │  (Embed)    │  │  (Search)   │          │
│  └─────────────┘  └─────────────┘  └─────────────┘          │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                    数据层 (Data Layer)                       │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐          │
│  │ working.db  │  │ projects.db │  │   meta.db   │          │
│  │  (SQLite)   │  │  (SQLite)   │  │  (SQLite)   │          │
│  └─────────────┘  └─────────────┘  └─────────────┘          │
│  ┌─────────────┐  ┌─────────────┐                           │
│  │  BM25       │  │  StepCLaw   │                           │
│  │  Index      │  │  Index      │                           │
│  └─────────────┘  └─────────────┘                           │
└─────────────────────────────────────────────────────────────┘
```

## 实施进度

| Phase | 内容 | 模块数 | 代码行数 | 测试项 | 状态 |
|-------|------|--------|----------|--------|------|
| Phase 1 | 本地记忆存储 | 2 | ~710 | 18 | ✅ |
| Phase 2 | Qwen-0.8B 检索 | 4 | ~1220 | 6 | ✅ |
| Phase 3 | StepCLaw 嵌入集成 | 2 | ~1010 | 7 | ✅ |
| Phase 4 | Hook 集成 | 1 | ~450 | 5 | ✅ |
| Phase 5 | 三层记忆实现 | 4 | ~1770 | 25 | ✅ |
| Phase 6 | 管理命令 | 1 | ~650 | 8 | ✅ |
| **总计** | | **14** | **~5810** | **69** | **6/6** |

## 环境要求

### 软件
- Python 3.11+
- Ollama v0.20.0+
- Git Bash (Windows)

### Python 依赖
```bash
pip install -r requirements.txt
```

依赖包：
- `rank-bm25` - BM25 关键词检索
- `sqlite-utils` - SQLite 数据库操作
- `requests` - HTTP 请求
- `numpy` - 向量计算

### Ollama 模型
```bash
ollama pull qwen3.5:2b      # 文本生成/分类/打分
ollama pull qwen3.5:0.8b    # 可选，更快的推理
```

## 快速开始

### 1. 创建会话
```bash
python memory_cli.py session create --tags "coding" --purpose "Python development"
```

### 2. 创建项目
```bash
python memory_cli.py project create my-proj /path/to/project --name "My Project" --tags "python,web"
```

### 3. 添加领域知识
```bash
python memory_cli.py domain add python-web "FastAPI 路由模式" "FastAPI 使用装饰器定义路由..." --type pattern
```

### 4. 搜索记忆
```bash
python memory_cli.py search "Python function" --limit 10
```

### 5. 查看统计
```bash
python memory_cli.py stats
```

## CLI 命令参考

### 会话管理
```bash
memory_cli.py session list [--limit 20]
memory_cli.py session create [--tags "a,b"] [--purpose "desc"]
memory_cli.py session end <session_id>
memory_cli.py session info <session_id>
memory_cli.py session messages <session_id>
```

### 项目管理
```bash
memory_cli.py project list [--limit 20]
memory_cli.py project create <id> <path> [--name "Name"] [--tags "a,b"]
memory_cli.py project info <project_id>
memory_cli.py project memories <project_id>
```

### 领域管理
```bash
memory_cli.py domain list [--parents-only]
memory_cli.py domain tree
memory_cli.py domain knowledge <domain_id>
memory_cli.py domain add <domain_id> <title> <content>
```

### 搜索
```bash
memory_cli.py search <query> [--limit 20]
```

### 统计
```bash
memory_cli.py stats
memory_cli.py strategy-stats
```

### 清理和导出
```bash
memory_cli.py cleanup
memory_cli.py export [--output file.json]
```

## 模块清单

| 文件 | 功能 | 行数 |
|------|------|------|
| `memory_store.py` | SQLite 三层存储核心 | ~490 |
| `working_memory.py` | 工作记忆会话管理 | ~610 |
| `project_memory.py` | 项目记忆管理 | ~640 |
| `domain_knowledge.py` | 领域知识管理 | ~580 |
| `meta_memory.py` | 元记忆优化 | ~580 |
| `memory_hook.py` | 自动捕获钩子 | ~510 |
| `hybrid_retriever.py` | 混合检索引擎 | ~440 |
| `bm25_index.py` | BM25 关键词索引 | ~220 |
| `stepclaw_embed.py` | 语义嵌入生成 | ~560 |
| `ollama_client.py` | Ollama API 封装 | ~400 |
| `intent_classifier.py` | 意图分类器 | ~180 |
| `relevance_rater.py` | 相关性评分 | ~240 |
| `memory_cli.py` | CLI 管理工具 | ~530 |

## 性能基准

| 操作 | 延迟 | 说明 |
|------|------|------|
| BM25 检索 | ~100ms | 50 条结果 |
| StepCLAW 检索 | ~500ms-2s | 30 条结果 |
| Qwen 重排序 | ~5-8s | 20 条文档 |
| 完整混合检索 | ~6-10s | 最准确模式 |
| 仅 BM25 | ~100ms | 快速模式 |
| 仅语义 | ~500ms-2s | 平衡模式 |

## 使用示例

### Python API

```python
# 工作记忆
from working_memory import WorkingMemoryManager
manager = WorkingMemoryManager()
session_id = manager.start_session(tags=["coding"])
manager.add_message("user", "帮我实现 JWT 认证")
manager.end_session(session_id)

# 项目记忆
from project_memory import ProjectMemoryManager
pm = ProjectMemoryManager()
pm.create_project("my-proj", "/path/to/project")
pm.add_memory("my-proj", "code", "def hello(): pass", tags=["python"])

# 混合检索
from hybrid_retriever import HybridRetriever
retriever = HybridRetriever()
results = retriever.retrieve("Python function")

# 记忆钩子
from memory_hook import MemoryHook
hook = MemoryHook(auto_save=True, auto_retrieve=True)
hook.start_session()
hook.capture_message("assistant", "def quicksort(arr):...")
hook.end_session()
```

## 验证测试

运行所有验证测试：

```bash
# Windows
tests\verify-phase1-memory.bat
tests\verify-phase2-memory.bat
tests\verify-phase3-memory.bat
tests\verify-phase4-memory.bat
tests\verify-phase5-memory.bat
tests\verify-phase6-memory.bat

# Linux/Mac
source tests/verify-phase1-memory.sh
source tests/verify-phase2-memory.sh
source tests/verify-phase3-memory.sh
source tests/verify-phase4-memory.sh
source tests/verify-phase5-memory.sh
source tests/verify-phase6-memory.sh
```

## 文档

- [使用手册](docs/本地记忆系统使用手册.md)
- [完整实施报告](docs/本地记忆系统 - 完整实施报告.md)
- [开发流程文档](docs/本地记忆驱动开发流程.md)

## 参考论文

1. **Nested Learning: The Illusion of Deep Learning Architectures**
   - 嵌套学习架构
   - 知识的多层结构

2. **MemSifter: Offloading LLM Memory Retrieval via Outcome-Driven Proxy Reasoning**
   - Proxy 驱动的记忆检索
   - 结果驱动的优化

## 后续优化建议

### 短期 (1-2 周)
- [ ] 添加单元测试（目标 80%+ 覆盖率）
- [ ] 优化 StepCLaw 服务集成
- [ ] 添加 Web UI 界面
- [ ] 实现增量索引更新

### 中期 (1 个月)
- [ ] 支持多用户/多配置
- [ ] 添加 REST API
- [ ] 实现记忆去重
- [ ] 优化大文件处理

### 长期 (3 个月+)
- [ ] 支持分布式部署
- [ ] 添加知识图谱可视化
- [ ] 实现自动摘要
- [ ] 集成更多 LLM 提供商

## 许可证

MIT License

---

*本地记忆系统 - 完整实施报告*
*Version 1.0 - 2026-04-06*
*所有 Phase (1-6) 已完成*
