# RAG 智能客服

基于 LangChain + ChromaDB + 通义千问的 RAG 智能问答系统，支持文档上传、语义检索、流式对话。

## 功能

- 📄 **文档上传**：支持 txt / docx 文件拖拽上传，自动分块向量化
- 🤖 **智能问答**：基于知识库文档内容精准回答，逐字流式输出
- 💬 **会话管理**：多会话切换、重命名、删除，聊天历史持久化
- 🔍 **语义检索**：阿里 DashScope text-embedding-v4 向量化，ChromaDB 本地存储

## 技术栈

Python / LangChain / FastAPI / ChromaDB / DashScope / 通义千问 / HTML / CSS / JavaScript

## 快速开始

### 1. 安装依赖

```bash
pip install fastapi uvicorn python-multipart python-docx langchain langchain-community langchain-chroma chromadb dashscope
```

### 2. 配置 API Key

```bash
set DASHSCOPE_API_KEY=你的阿里云API密钥
```

### 3. 准备知识库

将文档放入 `data/` 目录（已内置尺码推荐、颜色选择等示例文档）。

### 4. 启动

```bash
python app.py
```

浏览器打开 http://localhost:8000

## 项目结构

```
├── app.py                  # FastAPI 入口，全部路由
├── rag.py                  # RAG 链编排（检索 + 生成）
├── kownledge_base.py       # 知识库服务（文档入库、去重、删除）
├── vector_stores.py        # 向量存储服务（ChromaDB 封装）
├── file_history_store.py   # 会话历史存储
├── config_data.py          # 全局配置（模型、分块参数等）
├── data/                   # 原始知识文档
├── templates/
│   └── index.html          # SPA 页面
├── static/
│   ├── style.css           # 样式
│   └── app.js              # 前端交互（SSE / 上传 / 会话管理）
├── chroma_db/              # 向量数据库（自动生成，已 gitignore）
└── chat_history/           # 聊天记录（自动生成，已 gitignore）
```

## API 一览

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/` | 渲染主页 |
| GET | `/api/chat/stream` | SSE 流式聊天 |
| GET | `/api/chat/history` | 获取会话历史 |
| POST | `/api/knowledge/upload` | 上传文档 |
| GET | `/api/knowledge/list` | 文档列表 |
| DELETE | `/api/knowledge/{md5}` | 删除文档 |
| GET | `/api/sessions` | 会话列表 |
| POST | `/api/sessions` | 新建会话 |
| PUT | `/api/sessions/{id}/rename` | 重命名会话 |
| DELETE | `/api/sessions/{id}` | 删除会话 |

## 配置说明

[config_data.py](config_data.py) 中可调整：

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `chunk_size` | 1000 | 文本分块最大字符数 |
| `chunk_overlap` | 100 | 块间重叠字符数 |
| `similarity_threshold` | 1 | 检索返回文档数 (top-k) |
| `embedding_model_name` | text-embedding-v4 | 嵌入模型 |
| `chat_model_name` | qwen3-max | 对话模型 |
| `app_port` | 8000 | 服务端口 |
