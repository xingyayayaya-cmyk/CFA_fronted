# CFA 金融宝典 · 工程实现（cfa-bible）

基于 [`Z_Technical Documentation/Report1.0`](../../Z_Technical%20Documentation/Report1.0) 技术框架落地的 **P1 原型**：打通「组题 → 作答 → 判分 → 弱项诊断 → 内容推荐」闭环。

> 框架文档定义 P0（文档，已完成）→ P6（领域微调）路线图，本工程实现 P1（原型闭环）+ P2（知识库结构）+ P3（判分）+ P4（内容生成）的可运行版本。

## 能力总览

| 模块 | 说明 | 接口 |
| --- | --- | --- |
| 百题精练 ★ | 按级别随机组卷（分层抽样），作答后即时判分 | `POST /api/quiz/generate` `POST /api/quiz/grade` |
| 真题 ★ | 真题浏览 / 关键词检索（含标准答案） | `GET /api/quiz/browse` |
| 框架梳理 | 学科→知识点树（源自知识库聚合） | `GET /api/content/framework` |
| 核心知识 | 知识点卡片（公式 + 易错点） | `GET /api/content/core` |
| 考点速讲 | 单考点速讲 Markdown | `GET /api/content/quick` |
| 导学包 | 分级学习路线 | `GET /api/content/guide` |
| 进度/错题 | SQLite 落盘进度与错题本 | `GET /api/user/progress` |

判分策略（框架 04）：
- **客观题（单/多/计算）**：系统确定性比对答案键，分数权威稳定；LLM 生成解析与建议。
- **主观/简答**：LLM 语义判分 + （可选）向量相似度辅助信号。
- 所有检索/组题/判分强制按 `level` 过滤，分级隔离。

## 快速开始

### 方式一：Windows 双击启动（推荐）

进入 `C:\Users\Administrator\Desktop\CFA\cfa-bible` 文件夹，根据你的喜好任选其一：

| 启动文件 | 效果 |
| --- | --- |
| `启动.vbs` | **无黑窗**，双击后自动在后台启动服务器并打开浏览器 |
| `start_server.bat` | 带一个命令行窗口，能看到启动日志，报错也看得见 |
| `start_server.ps1` | PowerShell 版，适合习惯命令行的用户 |

首次启动会自动装依赖、生成示例题库，约需 1–3 分钟；之后每次启动只要几秒钟。

> 保持名为 **CFA Server** 的黑色窗口开着，网站才能访问；关闭它即停止服务。

### 方式二：命令行启动

```bash
cd cfa-bible
python -m venv .venv && .venv\Scripts\activate       # Windows
pip install -r requirements.txt                       # 仅核心依赖即可离线运行
python ai\seed_mock_data.py                           # 生成样本真题（Database1.0 暂为空）
uvicorn app.main:app --reload --port 8000
```

浏览器打开 http://localhost:8000 （自动进入启动页）；API 文档在 http://localhost:8000/docs 。

> 默认 `LLM_PROVIDER=mock`：无需任何密钥、无网络即可运行（判分由规则/Mock 引擎完成）。
> 这保证了「组题→判分」闭环可立即体验。

## 接入真实大模型（可选）

复制 `.env.example` 为 `.env` 并填写：

```ini
LLM_PROVIDER=openai
LLM_API_KEY=sk-xxx
LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1   # 通义千问示例
LLM_MODEL=qwen-plus
```

兼容 OpenAI 协议的服务（Qwen / DeepSeek / GLM）均可直接替换 `LLM_BASE_URL` 与 `LLM_MODEL`。
判分 Prompt 见 `app/llm/prompts.py`（沿用框架 04 模板）。

## 投喂真实 CFA 资料（P2）

1. 把资料放入 `Z_Technical Documentation/Report1.0/Database1.0/raw/level{1,2,3}/`。
2. 运行 `ai/ingest.py`（解析 raw → processed → questions，框架 02 的 schema）生成 `questions/*.jsonl` 与 `knowledge/*.json`。
3. 修改 `.env`：`KNOWLEDGE_DIR=../Z_Technical Documentation/Report1.0/Database1.0`。
4. （可选）安装 ML 依赖并设 `USE_EMBEDDINGS=true` 启用答案语义相似度辅助信号：
   ```bash
   pip install -r requirements.txt[ml]   # torch / sentence-transformers / chromadb
   ```

> 代码读取 `KNOWLEDGE_DIR`，与 `Database1.0` 原始资料解耦，互不污染（框架 05 工程约定）。

## 目录结构（对应框架 05）

```
cfa-bible/
├── app/
│   ├── main.py                 # FastAPI 入口 + 静态前端
│   ├── config.py               # pydantic-settings（KNOWLEDGE_DIR / LLM_*）
│   ├── models/                 # schemas.py（Pydantic）· db.py（SQLite/SQLModel）
│   ├── llm/                    # provider.py（Mock+OpenAI 抽象）· prompts.py · embed.py
│   ├── services/               # question / grading / knowledge / content / user
│   └── api/                    # quiz / knowledge / content / user 路由
├── ai/seed_mock_data.py        # 样本知识库生成（当前 Database1.0 为空时的占位）
├── data/                       # 运行时数据（questions/ knowledge/ cfa.db）由 seed 生成
├── frontend/index.html         # 六大模块单页前端
├── tests/                      # 组题 / 判分单测（Mock LLM）
├── requirements.txt · pyproject.toml · Dockerfile · docker-compose.yml · .env.example
```

## 测试

```bash
pytest -q
```

## 部署

```bash
docker compose up -d     # 后端 :8000 / 前端 :8000（同容器静态托管）
```

## 路线图状态

| 阶段 | 状态 |
| --- | --- |
| P0 技术框架文档 | ✅ |
| P1 组题→判分闭环（FastAPI + Mock 题库 + 前端） | ✅ 本工程 |
| P2 投喂真题结构化（ingest.py） | 🔲 待真实资料 |
| P3 LLM 判分稳定（接入真实模型） | 🔲 已接抽象，填密钥即启用 |
| P4 五大派生板块生成 | ✅ Mock 版；接 LLM 后自动升级 |
| P5 生产级 Web（Vue3） | 🔲 当前为原生 SPA 原型 |
| P6 领域微调 / 本地 LLM | 🔲 可选 |
