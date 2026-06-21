# FastAPI 前端架构替换 — 设计文档

> 日期: 2026-06-16 | 状态: 已确认

## 1. 目标

将项目前端从 Streamlit 替换为 **FastAPI + Jinja2 模板 + 原生 HTML/JS + SSE**，在不修改现有后端模块的前提下，提供更灵活、可定制的 Web 界面。

## 2. 技术选型

| 层级 | 技术 | 理由 |
|------|------|------|
| Web 框架 | FastAPI (+ uvicorn) | 异步原生、SSE 支持好、自动 API 文档 |
| 模板引擎 | Jinja2 | FastAPI 内置支持，代码量小 |
| 前端交互 | 原生 JS (EventSource + fetch) | 零 npm/CDN 依赖 |
| 流式通信 | Server-Sent Events (SSE) | 聊天场景天然匹配，浏览器原生支持 |
| 样式 | 原生 CSS | 无框架依赖，自定义设计 |

## 3. 文件变更

### 新增文件

| 文件 | 职责 |
|------|------|
| `app.py` | FastAPI 主入口，全部路由定义 |
| `templates/index.html` | Jinja2 SPA 页面模板 |
| `static/style.css` | 全局样式，暗色/亮色主题 |
| `static/app.js` | 前端交互：SSE 聊天、文件上传、会话管理 |

### 保持不变

`rag.py`、`kownledge_base.py`、`vector_stores.py`、`file_history_store.py`、`config_data.py` — **零修改**。

### 保留不删

`app_qa.py`、`app_file_uploader.py` — Streamlit 版本保留，新应用并行运行。

## 4. 页面布局

```
┌──────────────┬──────────────────────────────────┐
│  侧边栏 260px │         主聊天区域                │
│              │                                  │
│  📄 上传文档  │  🤖 智能客服                      │
│  [上传区域]   │  ──────────────────────────────   │
│              │                                  │
│  📋 文档列表  │  你好！有什么可以帮你的？          │
│  · 尺码推荐   │                                  │
│  · 颜色选择   │        春天穿什么颜色的衣服？      │
│  · 洗涤养护   │                                  │
│              │  春天建议选择浅色系...              │
│  💬 会话     │                                  │
│  [选择框]    │  ──────────────────────────────   │
│  [+新建]     │  [输入框________________] [发送]   │
└──────────────┴──────────────────────────────────┘
```

## 5. API 路由

| 方法 | 路径 | 说明 | 对接模块 |
|------|------|------|----------|
| `GET` | `/` | 渲染 SPA 页面 | Jinja2 模板 |
| `GET` | `/api/chat/stream` | SSE 流式聊天 | `RagService.chain.stream()` |
| `POST` | `/api/knowledge/upload` | 上传文档入库 | `KnowledgeBaseService.upload_by_str()` |
| `GET` | `/api/knowledge/list` | 已入库文档列表 | 解析 `md5.text` |
| `DELETE` | `/api/knowledge/{md5}` | 删除文档 | Chroma delete + 更新 `md5.text` |
| `GET` | `/api/sessions` | 会话列表 | 扫描 `chat_history/` 目录 |
| `POST` | `/api/sessions` | 创建新会话 | 生成 UUID，创建空历史文件 |

### SSE 聊天接口详情

```
GET /api/chat/stream?message=xxx&session_id=yyy

Response (text/event-stream):
  data: 春天
  data: 建议
  data: 穿浅色
  data: [DONE]
```

- `session_id` 参数匹配 `chat_history/` 下的文件名
- `[DONE]` 标记流结束
- 错误通过 `data: [ERROR] xxx` 传递

### 文档列表接口详情

```
GET /api/knowledge/list

Response:
{
  "files": [
    {"md5": "7a8941...", "filename": "尺码推荐.txt", "time": "2026-06-13 21:12:00"},
    ...
  ]
}
```

数据来源：解析 `md5.text` 文件中的 MD5 哈希列表。`md5.text` 当前只存 hash，需要扩展为存 `hash | filename | timestamp` 格式。

> **兼容处理**：首次读取时自动检测旧格式（纯 hash），旧记录显示为 `filename: "(历史记录)"`, `time: "未知"`。

### 删除文档接口详情

```
DELETE /api/knowledge/{md5}

Response:
{"status": "ok", "message": "文档已删除"}
```

实现：调用 `Chroma.delete(where={"source": filename})` + 从 `md5.text` 移除对应行。

## 6. 核心数据流

### 6.1 SSE 聊天流

```
浏览器 EventSource
  → GET /api/chat/stream?message=xxx&session_id=yyy
    → FastAPI 异步生成器
      → RagService.chain.stream({"input": message}, session_config)
        → LangChain: retriever → format_docs → prompt → ChatTongyi(streaming)
      → yield f"data: {chunk}\n\n"
    → 浏览器 EventSource.onmessage 逐字追加
  → 流结束后重新加载聊天历史显示
```

### 6.2 文件上交流

```
浏览器 fetch POST (FormData)
  → /api/knowledge/upload
    → 读取 file.content
    → KnowledgeBaseService.upload_by_str(content, filename)
      → MD5 去重检查
      → 超长文本分割
      → Chroma 向量化入库
      → 记录 MD5
    → 返回 {status, message}
  → 浏览器刷新文档列表
```

### 6.3 会话切换流

```
用户切换会话下拉框
  → 前端 fetch GET /api/sessions (首次加载时)
  → 前端本地切换 currentSessionId
    → 重新通过 file_history_store 加载对应会话历史
    → 清空聊天区域，渲染历史消息
```

实际上聊天历史是通过 `/api/chat/stream` 时自动加载的（RagService 内部通过 `RunnableWithMessageHistory` 读取），前端切换会话时只需：
1. 更新 `currentSessionId`
2. 清空聊天区域
3. 发送请求时携带新的 `session_id` 参数

## 7. app.py 结构设计

```python
# app.py 顶层结构
from fastapi import FastAPI, Request, Query, UploadFile, File
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import uvicorn

app = FastAPI(title="RAG 智能客服")

# 静态文件 & 模板挂载
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# 服务实例（全局懒加载）
rag_service = RagService()
kb_service = KnowledgeBaseService()

# ---- 页面路由 ----
@app.get("/", response_class=HTMLResponse)
async def index(request: Request): ...

# ---- 聊天路由 ----
@app.get("/api/chat/stream")
async def chat_stream(message: str, session_id: str): ...

# ---- 知识库路由 ----
@app.post("/api/knowledge/upload")
async def upload_knowledge(file: UploadFile): ...

@app.get("/api/knowledge/list")
async def list_knowledge(): ...

@app.delete("/api/knowledge/{md5}")
async def delete_knowledge(md5: str): ...

# ---- 会话路由 ----
@app.get("/api/sessions")
async def list_sessions(): ...

@app.post("/api/sessions")
async def create_session(): ...
```

## 8. 错误处理策略

| 场景 | 处理方式 |
|------|----------|
| 聊天模型调用失败 | SSE 发送 `[ERROR] 模型响应失败，请重试` |
| 文件上传非 txt | HTTP 422 + `{"error": "仅支持 .txt 文件"}` |
| 文件内容为空 | HTTP 400 + `{"error": "文件内容为空"}` |
| MD5 重复上传 | 正常返回 `{"status": "skipped", "message": "内容已存在"}` |
| Chroma 操作失败 | HTTP 500 + `{"error": "向量数据库操作失败"}` |
| 会话文件损坏 | 返回空历史，不阻塞聊天 |

## 9. 样式设计方向

- 采用简洁专业风格，非 AI 灰泥风格
- 色彩：使用蓝色系主色调，清晰的信息层级
- 响应式：侧边栏在小屏幕下可折叠
- 聊天区：聊天气泡式，用户/AI 左右分布
- 上传区：拖拽上传 + 点击上传双模式

## 10. 验收标准

1. `python app.py` 一条命令启动，浏览器访问 `http://localhost:8000`
2. 左侧上传 txt 文件，成功入库且右侧可检索到相关内容
3. 右侧输入问题，逐字流式显示 AI 回复
4. 创建新会话 → 聊天 → 切换回旧会话，历史消息正确显示
5. 删除已入库文档，文档列表即时刷新
