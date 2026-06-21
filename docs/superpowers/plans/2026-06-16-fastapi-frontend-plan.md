# FastAPI 前端替换 — 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将 Streamlit 前端替换为 FastAPI + Jinja2 + 原生 JS/SSE 的单页应用

**Architecture:** 新增 `app.py` (FastAPI入口 + 全量路由)、`templates/index.html` (SPA页面)、`static/style.css`、`static/app.js` 四个文件，微调 `kownledge_base.py` 和 `config_data.py`，其余后端模块零改动

**Tech Stack:** FastAPI + uvicorn + Jinja2 + 原生 JS (EventSource/fetch) + SSE

**新增依赖:** `fastapi`, `uvicorn[standard]`, `python-multipart`

---

## 文件结构总览

```
新增:
  app.py                    ← FastAPI 主入口 + 所有路由
  templates/index.html      ← Jinja2 SPA 页面
  static/style.css          ← 全局样式
  static/app.js             ← 前端交互逻辑

修改:
  kownledge_base.py         ← 新增 list_files(), delete_by_md5(), 更新 save_md5()
  config_data.py            ← 新增 2 个配置项

不动:
  rag.py, vector_stores.py, file_history_store.py, data/, chroma_db/
```

---

### Task 1: 准备依赖与目录

**Files:**
- Create: `requirements-new.txt`
- Create: `templates/` (空目录)
- Create: `static/` (空目录)

- [ ] **Step 1: 创建 requirements-new.txt**

```txt
fastapi>=0.115.0
uvicorn[standard]>=0.34.0
python-multipart>=0.0.18
```

- [ ] **Step 2: 创建 static/ 和 templates/ 目录**

```bash
mkdir -p static templates
```

- [ ] **Step 3: 安装新依赖**

```bash
pip install -r requirements-new.txt
```

---

### Task 2: 更新 config_data.py

**Files:**
- Modify: `config_data.py` (追加新配置项)

- [ ] **Step 1: 在 config_data.py 末尾追加新配置**

```python
# config_data.py 文件末尾追加以下内容（保留原有内容不变）

# FastAPI 服务
app_host = "0.0.0.0"
app_port = 8000
```

完整文件更新为：

```python

md5_path = "./md5.text"

#Chroma
collection_name = "rag"
persist_directory = "./chroma_db"



#spliter
chunk_size = 1000
chunk_overlap = 100
separators=["\n\n","\n","。","，","！","？",",",".","?"," "]
max_split_char_number = 1000   #文本分割的阈值


#vector
similarity_threshold = 1   #检索返回匹配的文档数量

embedding_model_name = "text-embedding-v4"
chat_model_name = "qwen3-max"


#session配置
session_config = {
    "configurable":{
        "session_id":"user_001"
    }
}

# FastAPI 服务
app_host = "0.0.0.0"
app_port = 8000
```

- [ ] **Step 2: 验证 config_data.py 语法**

```bash
python -c "import config_data; print('OK')"
```

Expected: `OK`

---

### Task 3: 扩展 kownledge_base.py

**Files:**
- Modify: `kownledge_base.py` — 更新 `save_md5()`, 新增 `list_files()`, 新增 `delete_by_md5()`

- [ ] **Step 1: 更新 save_md5() 函数，写入扩展格式**

将原有的 `save_md5` 函数 (第24-27行) 替换为：

```python
def save_md5(md5_str:str, filename:str=""):
    """将传入的md5记录到文件内保存，格式: md5|filename|timestamp"""
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(config.md5_path,'a',encoding="utf-8") as f:
        f.write(f"{md5_str}|{filename}|{timestamp}\n")
```

- [ ] **Step 2: 在 check_md5() 之前新增兼容解析函数**

在 `check_md5` 函数之前插入：

```python
def parse_md5_records() -> list[dict]:
    """解析 md5.text 为结构化列表，兼容旧格式(纯hash)和新格式(hash|filename|timestamp)"""
    records = []
    if not os.path.exists(config.md5_path):
        return records
    for line in open(config.md5_path, 'r', encoding="utf-8").readlines():
        line = line.strip()
        if not line:
            continue
        if "|" in line:
            parts = line.split("|", 2)
            records.append({
                "md5": parts[0],
                "filename": parts[1] if len(parts) > 1 else "(未知)",
                "time": parts[2] if len(parts) > 2 else "未知"
            })
        else:
            # 兼容旧格式：纯 hash
            records.append({
                "md5": line,
                "filename": "(历史记录)",
                "time": "未知"
            })
    return records
```

- [ ] **Step 3: 同步更新 check_md5()，使其也能解析新格式**

将 `check_md5` 函数 (第10-21行) 替换为：

```python
def check_md5(md5_str:str) -> bool:
    """检查传入的md5字符串是否已经被处理过（兼容新旧格式）"""
    if not os.path.exists(config.md5_path):
        open(config.md5_path,'w',encoding="utf-8").close()
        return False
    for record in parse_md5_records():
        if record["md5"] == md5_str:
            return True
    return False
```

- [ ] **Step 4: 更新 upload_by_str() 中 save_md5 的调用**

将 `upload_by_str` 方法中第87行的 `save_md5(md5_hex)` 替换为：

```python
        save_md5(md5_hex, filename)
```

- [ ] **Step 5: 在 KnowledgeBaseService 类尾部新增 list_files() 方法**

```python
    def list_files(self) -> list[dict]:
        """返回已入库文档列表"""
        return parse_md5_records()
```

- [ ] **Step 6: 在 KnowledgeBaseService 类尾部新增 delete_by_md5() 方法**

```python
    def delete_by_md5(self, md5_str: str) -> dict:
        """根据 MD5 删除向量库中的文档和 md5.text 中的记录"""
        # 1. 查找对应记录获取 filename
        records = parse_md5_records()
        target = None
        for r in records:
            if r["md5"] == md5_str:
                target = r
                break

        if target is None:
            return {"status": "error", "message": "文档不存在"}

        filename = target["filename"]

        # 2. 从 Chroma 删除（按 source metadata 过滤）
        try:
            self.chroma._collection.delete(where={"source": filename})
        except Exception as e:
            return {"status": "error", "message": f"向量库删除失败: {str(e)}"}

        # 3. 从 md5.text 中移除对应行
        new_records = [r for r in records if r["md5"] != md5_str]
        with open(config.md5_path, 'w', encoding="utf-8") as f:
            for r in new_records:
                f.write(f"{r['md5']}|{r['filename']}|{r['time']}\n")

        return {"status": "ok", "message": f"文档 '{filename}' 已删除"}
```

- [ ] **Step 7: 验证模块语法正确**

```bash
python -c "from kownledge_base import KnowledgeBaseService, parse_md5_records; print('OK')"
```

Expected: `OK`

---

### Task 4: 创建 app.py — FastAPI 入口与 SSE 聊天

**Files:**
- Create: `app.py`

- [ ] **Step 1: 创建 app.py — 框架、页面路由和 SSE 聊天路由**

```python
"""
RAG 智能客服 — FastAPI 后端入口
启动: python app.py
访问: http://localhost:8000
"""
import os
import uuid
import json
import datetime
import asyncio

from fastapi import FastAPI, Request, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from rag import RagService
from kownledge_base import KnowledgeBaseService
import config_data as config

# ========== FastAPI 实例 ==========
app = FastAPI(title="RAG 智能客服")

# ========== 静态文件 & 模板 ==========
os.makedirs("static", exist_ok=True)
os.makedirs("templates", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# ========== 服务实例（全局） ==========
rag_service = RagService()
kb_service = KnowledgeBaseService()


# ========== 辅助函数 ==========
def make_session_config(session_id: str) -> dict:
    """根据 session_id 动态构建 LangChain session_config"""
    return {
        "configurable": {
            "session_id": session_id
        }
    }


# ========== 页面路由 ==========
@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """渲染 SPA 主页"""
    return templates.TemplateResponse("index.html", {"request": request})


# ========== SSE 聊天路由 ==========
@app.get("/api/chat/stream")
async def chat_stream(message: str, session_id: str):
    """SSE 流式聊天接口"""
    session_config = make_session_config(session_id)

    def generate():
        try:
            for chunk in rag_service.chain.stream(
                {"input": message}, session_config
            ):
                if chunk:
                    yield f"data: {chunk}\n\n"
            yield "data: [DONE]\n\n"
        except Exception as e:
            yield f"data: [ERROR] 模型响应失败：{str(e)}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        }
    )
```

- [ ] **Step 2: 验证 app.py 语法**

```bash
python -c "import app; print('app.py OK')"
```

Expected: `app.py OK`

---

### Task 5: 追加 app.py — 知识库和会话路由

**Files:**
- Modify: `app.py` — 追加路由（在文件末尾 # ========== 标记后追加）

- [ ] **Step 1: 在 app.py 末尾追加知识库路由**

在 app.py 文件末尾追加：

```python
# ========== 知识库管理路由 ==========
@app.post("/api/knowledge/upload")
async def upload_knowledge(file: UploadFile = File(...)):
    """上传 txt 文档到知识库"""
    # 校验文件类型
    if not file.filename.endswith(".txt"):
        raise HTTPException(status_code=422, detail="仅支持 .txt 文件")

    # 读取文件内容
    try:
        content = await file.read()
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="文件编码错误，请使用 UTF-8 编码")

    if not text.strip():
        raise HTTPException(status_code=400, detail="文件内容为空")

    # 调用知识库服务入库
    try:
        result = kb_service.upload_by_str(text, file.filename)
        return {"status": "ok", "message": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"向量库写入失败：{str(e)}")


@app.get("/api/knowledge/list")
async def list_knowledge():
    """获取已入库文档列表"""
    try:
        files = kb_service.list_files()
        return {"files": files}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"读取文档列表失败：{str(e)}")


@app.delete("/api/knowledge/{md5}")
async def delete_knowledge(md5: str):
    """删除指定 MD5 的文档"""
    try:
        result = kb_service.delete_by_md5(md5)
        if result["status"] == "error":
            raise HTTPException(status_code=404, detail=result["message"])
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除文档失败：{str(e)}")


# ========== 会话管理路由 ==========
@app.get("/api/sessions")
async def list_sessions():
    """获取所有会话列表"""
    try:
        chat_dir = "./chat_history"
        os.makedirs(chat_dir, exist_ok=True)
        sessions = []
        for filename in os.listdir(chat_dir):
            filepath = os.path.join(chat_dir, filename)
            if os.path.isfile(filepath):
                stat = os.stat(filepath)
                sessions.append({
                    "id": filename,
                    "created_at": datetime.datetime.fromtimestamp(
                        stat.st_ctime
                    ).strftime("%Y-%m-%d %H:%M:%S")
                })
        sessions.sort(key=lambda x: x["created_at"], reverse=True)
        return {"sessions": sessions}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"读取会话列表失败：{str(e)}")


@app.post("/api/sessions")
async def create_session():
    """创建新会话"""
    try:
        session_id = str(uuid.uuid4())[:8]
        chat_dir = "./chat_history"
        os.makedirs(chat_dir, exist_ok=True)
        filepath = os.path.join(chat_dir, session_id)
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump([], f)
        return {
            "session_id": session_id,
            "created_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建会话失败：{str(e)}")


# ========== 启动入口 ==========
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app:app",
        host=config.app_host,
        port=config.app_port,
        reload=True,
    )
```

- [ ] **Step 2: 验证完整 app.py 语法**

```bash
python -c "import app; print('完整 app.py OK')"
```

Expected: `完整 app.py OK`

---

### Task 6: 创建 templates/index.html

**Files:**
- Create: `templates/index.html`

- [ ] **Step 1: 创建 Jinja2 SPA 模板**

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>RAG 智能客服</title>
    <link rel="stylesheet" href="/static/style.css">
</head>
<body>
    <div class="app-container">
        <!-- ===== 侧边栏 ===== -->
        <aside class="sidebar" id="sidebar">
            <div class="sidebar-brand">
                <span class="brand-icon">📚</span>
                <span class="brand-text">知识库管理</span>
            </div>

            <!-- 上传区域 -->
            <div class="sidebar-section">
                <h3 class="section-title">📄 上传文档</h3>
                <div class="upload-zone" id="uploadZone">
                    <div class="upload-icon">📤</div>
                    <p class="upload-hint">拖拽 .txt 文件到此处</p>
                    <p class="upload-or">或</p>
                    <label class="upload-label" for="fileInput">选择文件</label>
                    <input type="file" id="fileInput" accept=".txt" hidden>
                    <p class="upload-selected" id="uploadSelected" style="display:none"></p>
                </div>
                <button class="btn btn-primary btn-full" id="uploadBtn" disabled>
                    上传到知识库
                </button>
                <div class="upload-status" id="uploadStatus"></div>
            </div>

            <!-- 文档列表 -->
            <div class="sidebar-section sidebar-section-grow">
                <h3 class="section-title">📋 已入库文档 <span class="badge" id="docCount">0</span></h3>
                <ul class="doc-list" id="docList">
                    <li class="doc-item-empty">暂无文档</li>
                </ul>
            </div>

            <!-- 会话切换 -->
            <div class="sidebar-section">
                <h3 class="section-title">💬 会话</h3>
                <select class="select" id="sessionSelect">
                    <option value="user_001">user_001</option>
                </select>
                <button class="btn btn-outline btn-full" id="newSessionBtn">
                    + 新建会话
                </button>
            </div>

            <!-- 侧边栏折叠按钮 -->
            <button class="sidebar-toggle" id="sidebarToggle" title="折叠侧边栏">◀</button>
        </aside>

        <!-- ===== 主聊天区域 ===== -->
        <main class="chat-area">
            <header class="chat-header">
                <h2>🤖 智能客服</h2>
                <span class="chat-subtitle">基于 RAG 知识库的智能问答系统</span>
                <button class="btn btn-icon" id="expandSidebar" title="展开侧边栏" style="display:none">▶</button>
            </header>

            <div class="chat-messages" id="chatMessages">
                <div class="chat-welcome">
                    <div class="welcome-icon">🤖</div>
                    <h3>你好！有什么可以帮你的？</h3>
                    <p>基于知识库文档回答你的问题，支持流式实时回复</p>
                </div>
            </div>

            <div class="chat-input-area">
                <div class="chat-input-wrapper">
                    <textarea
                        id="messageInput"
                        class="chat-input"
                        placeholder="输入你的问题，按 Enter 发送..."
                        rows="1"
                    ></textarea>
                    <button class="btn btn-send" id="sendBtn" title="发送">
                        <span class="send-icon">➤</span>
                    </button>
                </div>
                <p class="chat-disclaimer">AI 回答仅供参考，请以知识库文档为准</p>
            </div>
        </main>
    </div>

    <div class="toast-container" id="toastContainer"></div>
    <script src="/static/app.js"></script>
</body>
</html>
```

---

### Task 7: 创建 static/style.css

**Files:**
- Create: `static/style.css`

- [ ] **Step 1: 创建全局样式**

```css
/* ===== CSS Variables ===== */
:root {
    --primary: #2563eb;
    --primary-dark: #1d4ed8;
    --primary-light: #eff6ff;
    --bg: #f8fafc;
    --bg-white: #ffffff;
    --text: #1e293b;
    --text-secondary: #64748b;
    --border: #e2e8f0;
    --danger: #ef4444;
    --success: #22c55e;
    --radius: 8px;
    --shadow: 0 1px 3px rgba(0,0,0,0.08);
    --sidebar-width: 300px;
}

/* ===== Reset ===== */
*, *::before, *::after {
    box-sizing: border-box;
    margin: 0;
    padding: 0;
}

body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Noto Sans SC", sans-serif;
    background: var(--bg);
    color: var(--text);
    height: 100vh;
    overflow: hidden;
}

/* ===== App Container ===== */
.app-container {
    display: flex;
    height: 100vh;
}

/* ===== Sidebar ===== */
.sidebar {
    width: var(--sidebar-width);
    min-width: var(--sidebar-width);
    background: var(--bg-white);
    border-right: 1px solid var(--border);
    display: flex;
    flex-direction: column;
    padding: 0;
    overflow-y: auto;
    transition: margin-left 0.3s ease;
    position: relative;
}

.sidebar.collapsed {
    margin-left: calc(-1 * var(--sidebar-width));
}

.sidebar-brand {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 20px 16px;
    border-bottom: 1px solid var(--border);
    font-weight: 700;
    font-size: 16px;
}

.brand-icon {
    font-size: 24px;
}

.sidebar-section {
    padding: 16px;
    border-bottom: 1px solid var(--border);
}

.sidebar-section-grow {
    flex: 1;
    overflow-y: auto;
    min-height: 0;
}

.section-title {
    font-size: 13px;
    font-weight: 600;
    color: var(--text-secondary);
    text-transform: uppercase;
    letter-spacing: 0.5px;
    margin-bottom: 10px;
    display: flex;
    align-items: center;
    gap: 8px;
}

.badge {
    background: var(--primary-light);
    color: var(--primary);
    font-size: 11px;
    padding: 2px 7px;
    border-radius: 10px;
    font-weight: 600;
}

/* ===== Upload Zone ===== */
.upload-zone {
    border: 2px dashed var(--border);
    border-radius: var(--radius);
    padding: 20px 16px;
    text-align: center;
    cursor: pointer;
    transition: border-color 0.2s, background 0.2s;
}

.upload-zone:hover {
    border-color: var(--primary);
    background: var(--primary-light);
}

.upload-zone.dragover {
    border-color: var(--primary);
    background: var(--primary-light);
}

.upload-icon {
    font-size: 28px;
    margin-bottom: 6px;
}

.upload-hint {
    font-size: 13px;
    color: var(--text-secondary);
    margin-bottom: 4px;
}

.upload-or {
    font-size: 11px;
    color: var(--text-secondary);
    margin-bottom: 4px;
}

.upload-label {
    display: inline-block;
    padding: 4px 12px;
    background: var(--primary-light);
    color: var(--primary);
    border-radius: 4px;
    cursor: pointer;
    font-size: 12px;
    font-weight: 500;
}

.upload-selected {
    font-size: 12px;
    color: var(--success);
    margin-top: 8px;
}

.upload-status {
    font-size: 12px;
    margin-top: 8px;
    min-height: 18px;
}

/* ===== Buttons ===== */
.btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    padding: 8px 16px;
    border: none;
    border-radius: 6px;
    font-size: 13px;
    font-weight: 500;
    cursor: pointer;
    transition: all 0.2s;
}

.btn:disabled {
    opacity: 0.5;
    cursor: not-allowed;
}

.btn-primary {
    background: var(--primary);
    color: white;
}

.btn-primary:hover:not(:disabled) {
    background: var(--primary-dark);
}

.btn-outline {
    background: transparent;
    border: 1px solid var(--border);
    color: var(--text);
}

.btn-outline:hover {
    background: var(--bg);
    border-color: var(--primary);
    color: var(--primary);
}

.btn-full {
    width: 100%;
    margin-top: 8px;
}

.btn-icon {
    background: transparent;
    border: 1px solid var(--border);
    border-radius: 6px;
    width: 32px;
    height: 32px;
    padding: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
}

.btn-send {
    background: var(--primary);
    color: white;
    border: none;
    border-radius: 6px;
    width: 36px;
    height: 36px;
    padding: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    flex-shrink: 0;
}

.btn-send:hover {
    background: var(--primary-dark);
}

.send-icon {
    font-size: 16px;
}

.btn-sm {
    padding: 2px 8px;
    font-size: 11px;
}

.btn-danger-sm {
    background: transparent;
    border: none;
    color: var(--text-secondary);
    cursor: pointer;
    font-size: 12px;
    padding: 2px 4px;
    border-radius: 4px;
    visibility: hidden;
}

.btn-danger-sm:hover {
    color: var(--danger);
    background: #fef2f2;
}

/* ===== Document List ===== */
.doc-list {
    list-style: none;
    font-size: 13px;
}

.doc-item {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 8px 10px;
    border-radius: 6px;
    margin-bottom: 2px;
    transition: background 0.15s;
}

.doc-item:hover {
    background: var(--bg);
}

.doc-item:hover .btn-danger-sm {
    visibility: visible;
}

.doc-item-name {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    flex: 1;
}

.doc-item-time {
    font-size: 11px;
    color: var(--text-secondary);
    margin-right: 8px;
    flex-shrink: 0;
}

.doc-item-empty {
    padding: 12px;
    text-align: center;
    color: var(--text-secondary);
    font-size: 13px;
}

/* ===== Select ===== */
.select {
    width: 100%;
    padding: 8px 10px;
    border: 1px solid var(--border);
    border-radius: 6px;
    font-size: 13px;
    background: var(--bg-white);
    cursor: pointer;
    margin-bottom: 8px;
}

/* ===== Sidebar Toggle ===== */
.sidebar-toggle {
    position: absolute;
    right: -12px;
    top: 50%;
    transform: translateY(-50%);
    width: 24px;
    height: 48px;
    background: var(--bg-white);
    border: 1px solid var(--border);
    border-left: none;
    border-radius: 0 6px 6px 0;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 10px;
    color: var(--text-secondary);
    z-index: 10;
}

/* ===== Chat Area ===== */
.chat-area {
    flex: 1;
    display: flex;
    flex-direction: column;
    min-width: 0;
    background: var(--bg);
}

.chat-header {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 16px 24px;
    background: var(--bg-white);
    border-bottom: 1px solid var(--border);
}

.chat-header h2 {
    font-size: 18px;
    font-weight: 700;
}

.chat-subtitle {
    font-size: 13px;
    color: var(--text-secondary);
}

/* ===== Messages ===== */
.chat-messages {
    flex: 1;
    overflow-y: auto;
    padding: 24px;
    display: flex;
    flex-direction: column;
    gap: 16px;
}

.chat-welcome {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    height: 100%;
    color: var(--text-secondary);
    text-align: center;
    gap: 8px;
}

.welcome-icon {
    font-size: 48px;
    margin-bottom: 8px;
}

.chat-welcome h3 {
    font-size: 18px;
    color: var(--text);
}

.chat-welcome p {
    font-size: 14px;
}

/* ===== Message Bubbles ===== */
.message {
    display: flex;
    gap: 10px;
    max-width: 80%;
    animation: fadeIn 0.3s ease;
}

@keyframes fadeIn {
    from { opacity: 0; transform: translateY(8px); }
    to { opacity: 1; transform: translateY(0); }
}

.message-user {
    align-self: flex-end;
    flex-direction: row-reverse;
}

.message-avatar {
    width: 32px;
    height: 32px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 14px;
    flex-shrink: 0;
}

.message-assistant .message-avatar {
    background: var(--primary-light);
    color: var(--primary);
}

.message-user .message-avatar {
    background: #e2e8f0;
}

.message-content {
    padding: 10px 14px;
    border-radius: 12px;
    font-size: 14px;
    line-height: 1.6;
    word-break: break-word;
}

.message-assistant .message-content {
    background: var(--bg-white);
    border: 1px solid var(--border);
    border-top-left-radius: 4px;
}

.message-user .message-content {
    background: var(--primary);
    color: white;
    border-top-right-radius: 4px;
}

.message-loading .message-content {
    display: flex;
    align-items: center;
    gap: 4px;
    padding: 14px 18px;
}

.dot-pulse {
    display: flex;
    gap: 4px;
}

.dot-pulse span {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: var(--text-secondary);
    animation: pulse 1.4s infinite ease-in-out;
}

.dot-pulse span:nth-child(2) { animation-delay: 0.2s; }
.dot-pulse span:nth-child(3) { animation-delay: 0.4s; }

@keyframes pulse {
    0%, 80%, 100% { opacity: 0.3; transform: scale(0.8); }
    40% { opacity: 1; transform: scale(1); }
}

.message-error .message-content {
    background: #fef2f2;
    border-color: #fecaca;
    color: var(--danger);
    font-size: 13px;
}

/* ===== Input Area ===== */
.chat-input-area {
    padding: 16px 24px;
    background: var(--bg-white);
    border-top: 1px solid var(--border);
}

.chat-input-wrapper {
    display: flex;
    gap: 8px;
    align-items: flex-end;
}

.chat-input {
    flex: 1;
    padding: 10px 14px;
    border: 1px solid var(--border);
    border-radius: 8px;
    font-size: 14px;
    font-family: inherit;
    resize: none;
    outline: none;
    transition: border-color 0.2s;
    max-height: 120px;
}

.chat-input:focus {
    border-color: var(--primary);
    box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.1);
}

.chat-disclaimer {
    font-size: 11px;
    color: var(--text-secondary);
    text-align: center;
    margin-top: 8px;
}

/* ===== Toast ===== */
.toast-container {
    position: fixed;
    top: 16px;
    right: 16px;
    z-index: 9999;
    display: flex;
    flex-direction: column;
    gap: 8px;
}

.toast {
    padding: 10px 16px;
    border-radius: 8px;
    font-size: 13px;
    box-shadow: 0 4px 12px rgba(0,0,0,0.12);
    animation: slideIn 0.3s ease;
    max-width: 360px;
}

.toast-success {
    background: #f0fdf4;
    border: 1px solid #bbf7d0;
    color: #166534;
}

.toast-error {
    background: #fef2f2;
    border: 1px solid #fecaca;
    color: #991b1b;
}

@keyframes slideIn {
    from { opacity: 0; transform: translateX(20px); }
    to { opacity: 1; transform: translateX(0); }
}

/* ===== Responsive ===== */
@media (max-width: 768px) {
    .sidebar {
        position: fixed;
        left: 0;
        top: 0;
        bottom: 0;
        z-index: 100;
        box-shadow: var(--shadow);
    }
    .sidebar.collapsed {
        margin-left: calc(-1 * var(--sidebar-width));
    }
    .sidebar-toggle {
        right: -14px;
    }
    .message {
        max-width: 95%;
    }
}
```

---

### Task 8: 创建 static/app.js

**Files:**
- Create: `static/app.js`

- [ ] **Step 1: 创建前端交互逻辑**

```javascript
/**
 * RAG 智能客服 — 前端交互逻辑
 * 功能: SSE 流式聊天 / 文件上传 / 文档管理 / 会话切换
 */

// ============ State ============
const state = {
    currentSessionId: 'user_001',
    selectedFile: null,
    currentStreamAbort: null,
};

// ============ DOM Refs ============
const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => document.querySelectorAll(sel);

const dom = {
    chatMessages: $('#chatMessages'),
    messageInput: $('#messageInput'),
    sendBtn: $('#sendBtn'),
    sessionSelect: $('#sessionSelect'),
    newSessionBtn: $('#newSessionBtn'),
    uploadZone: $('#uploadZone'),
    fileInput: $('#fileInput'),
    uploadSelected: $('#uploadSelected'),
    uploadBtn: $('#uploadBtn'),
    uploadStatus: $('#uploadStatus'),
    docList: $('#docList'),
    docCount: $('#docCount'),
    sidebar: $('#sidebar'),
    sidebarToggle: $('#sidebarToggle'),
    expandSidebar: $('#expandSidebar'),
    toastContainer: $('#toastContainer'),
};


// ============ Init ============
function init() {
    loadSessions();
    loadDocumentList();
    setupEventListeners();
}

function setupEventListeners() {
    // Chat
    dom.sendBtn.addEventListener('click', sendMessage);
    dom.messageInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });
    dom.messageInput.addEventListener('input', autoResizeInput);

    // Session
    dom.sessionSelect.addEventListener('change', switchSession);
    dom.newSessionBtn.addEventListener('click', createSession);

    // Upload
    dom.uploadZone.addEventListener('click', () => dom.fileInput.click());
    dom.uploadZone.addEventListener('dragover', handleDragOver);
    dom.uploadZone.addEventListener('dragleave', handleDragLeave);
    dom.uploadZone.addEventListener('drop', handleDrop);
    dom.fileInput.addEventListener('change', handleFileSelect);
    dom.uploadBtn.addEventListener('click', uploadFile);

    // Sidebar toggle
    dom.sidebarToggle.addEventListener('click', toggleSidebar);
    dom.expandSidebar.addEventListener('click', toggleSidebar);
}


// ============ Chat ============
function sendMessage() {
    const message = dom.messageInput.value.trim();
    if (!message) return;

    // Clear welcome message
    const welcome = dom.chatMessages.querySelector('.chat-welcome');
    if (welcome) welcome.remove();

    // Add user message bubble
    appendMessage('user', message);

    // Clear input
    dom.messageInput.value = '';
    autoResizeInput();

    // Add assistant loading bubble
    const loadingEl = appendMessage('assistant', '', true);

    // Start SSE stream
    const encodedMsg = encodeURIComponent(message);
    const encodedSession = encodeURIComponent(state.currentSessionId);
    const eventSource = new EventSource(
        `/api/chat/stream?message=${encodedMsg}&session_id=${encodedSession}`
    );

    state.currentStreamAbort = () => eventSource.close();

    let fullResponse = '';
    const contentEl = loadingEl.querySelector('.message-content');

    eventSource.onmessage = (event) => {
        const data = event.data;

        if (data === '[DONE]') {
            eventSource.close();
            state.currentStreamAbort = null;
            // Remove loading class, finalize
            contentEl.parentElement.classList.remove('message-loading');
        } else if (data.startsWith('[ERROR]')) {
            eventSource.close();
            state.currentStreamAbort = null;
            const errorMsg = data.replace('[ERROR] ', '');
            contentEl.parentElement.classList.remove('message-loading');
            contentEl.parentElement.classList.add('message-error');
            contentEl.textContent = '⚠️ ' + errorMsg;
        } else {
            // First chunk: replace loading indicator with real content
            if (fullResponse === '') {
                contentEl.innerHTML = '';
            }
            fullResponse += data;
            contentEl.textContent = fullResponse;
        }
    };

    eventSource.onerror = () => {
        eventSource.close();
        state.currentStreamAbort = null;
        if (fullResponse === '') {
            contentEl.parentElement.classList.remove('message-loading');
            contentEl.parentElement.classList.add('message-error');
            contentEl.textContent = '⚠️ 连接失败，请检查服务是否正常运行';
        }
    };
}

function appendMessage(role, content, isLoading = false) {
    const wrapper = document.createElement('div');
    wrapper.className = `message message-${role}`;
    if (isLoading) wrapper.classList.add('message-loading');

    // Avatar
    const avatar = document.createElement('div');
    avatar.className = 'message-avatar';
    avatar.textContent = role === 'user' ? '👤' : 'AI';

    // Content
    const bubble = document.createElement('div');
    bubble.className = 'message-content';
    if (isLoading) {
        bubble.innerHTML = '<div class="dot-pulse"><span></span><span></span><span></span></div>';
    } else {
        bubble.textContent = content;
    }

    wrapper.appendChild(avatar);
    wrapper.appendChild(bubble);
    dom.chatMessages.appendChild(wrapper);

    // Scroll to bottom
    dom.chatMessages.scrollTop = dom.chatMessages.scrollHeight;

    return wrapper;
}

function autoResizeInput() {
    dom.messageInput.style.height = 'auto';
    dom.messageInput.style.height = Math.min(dom.messageInput.scrollHeight, 120) + 'px';
}


// ============ Sessions ============
async function loadSessions() {
    try {
        const resp = await fetch('/api/sessions');
        const data = await resp.json();
        dom.sessionSelect.innerHTML = '';
        data.sessions.forEach(s => {
            const opt = document.createElement('option');
            opt.value = s.id;
            opt.textContent = s.id;
            if (s.id === state.currentSessionId) opt.selected = true;
            dom.sessionSelect.appendChild(opt);
        });
    } catch (err) {
        console.error('加载会话列表失败:', err);
    }
}

function switchSession() {
    const newId = dom.sessionSelect.value;
    if (newId === state.currentSessionId) return;
    state.currentSessionId = newId;
    // Clear chat area
    dom.chatMessages.innerHTML = `
        <div class="chat-welcome">
            <div class="welcome-icon">🤖</div>
            <h3>已切换到会话: ${newId}</h3>
            <p>基于知识库文档回答你的问题</p>
        </div>`;
}

async function createSession() {
    try {
        const resp = await fetch('/api/sessions', { method: 'POST' });
        const data = await resp.json();
        await loadSessions();
        dom.sessionSelect.value = data.session_id;
        state.currentSessionId = data.session_id;
        // Clear chat
        dom.chatMessages.innerHTML = `
            <div class="chat-welcome">
                <div class="welcome-icon">🤖</div>
                <h3>新会话已创建</h3>
                <p>会话 ID: ${data.session_id}</p>
            </div>`;
        showToast(`会话 ${data.session_id} 已创建`, 'success');
    } catch (err) {
        showToast('创建会话失败', 'error');
    }
}


// ============ Upload ============
function handleDragOver(e) {
    e.preventDefault();
    dom.uploadZone.classList.add('dragover');
}

function handleDragLeave() {
    dom.uploadZone.classList.remove('dragover');
}

function handleDrop(e) {
    e.preventDefault();
    dom.uploadZone.classList.remove('dragover');
    const file = e.dataTransfer.files[0];
    if (file) selectFile(file);
}

function handleFileSelect() {
    const file = dom.fileInput.files[0];
    if (file) selectFile(file);
}

function selectFile(file) {
    if (!file.name.endsWith('.txt')) {
        showToast('仅支持 .txt 文件', 'error');
        return;
    }
    state.selectedFile = file;
    dom.uploadSelected.style.display = 'block';
    dom.uploadSelected.textContent = `✓ 已选择: ${file.name} (${(file.size / 1024).toFixed(1)} KB)`;
    dom.uploadBtn.disabled = false;
    dom.uploadStatus.textContent = '';
}

async function uploadFile() {
    if (!state.selectedFile) return;

    dom.uploadBtn.disabled = true;
    dom.uploadBtn.textContent = '上传中...';
    dom.uploadStatus.textContent = '';

    try {
        const formData = new FormData();
        formData.append('file', state.selectedFile);

        const resp = await fetch('/api/knowledge/upload', {
            method: 'POST',
            body: formData,
        });

        const result = await resp.json();

        if (resp.ok) {
            dom.uploadStatus.innerHTML = `<span style="color:var(--success)">✓ ${result.message}</span>`;
            showToast(result.message, 'success');
            // Reset
            state.selectedFile = null;
            dom.uploadSelected.style.display = 'none';
            dom.fileInput.value = '';
            // Refresh list
            loadDocumentList();
        } else {
            dom.uploadStatus.innerHTML = `<span style="color:var(--danger)">✗ ${result.detail}</span>`;
            showToast(result.detail || '上传失败', 'error');
        }
    } catch (err) {
        dom.uploadStatus.innerHTML = `<span style="color:var(--danger)">✗ 网络错误</span>`;
        showToast('上传失败：网络错误', 'error');
    } finally {
        dom.uploadBtn.disabled = false;
        dom.uploadBtn.textContent = '上传到知识库';
    }
}


// ============ Document List ============
async function loadDocumentList() {
    try {
        const resp = await fetch('/api/knowledge/list');
        const data = await resp.json();
        renderDocumentList(data.files || []);
    } catch (err) {
        console.error('加载文档列表失败:', err);
    }
}

function renderDocumentList(files) {
    dom.docCount.textContent = files.length;

    if (files.length === 0) {
        dom.docList.innerHTML = '<li class="doc-item-empty">暂无文档</li>';
        return;
    }

    dom.docList.innerHTML = '';
    files.forEach(f => {
        const li = document.createElement('li');
        li.className = 'doc-item';
        li.innerHTML = `
            <span class="doc-item-name" title="${escapeHtml(f.filename)}">📝 ${escapeHtml(f.filename)}</span>
            <span class="doc-item-time">${escapeHtml(f.time)}</span>
            <button class="btn-danger-sm" title="删除此文档">🗑️</button>
        `;
        li.querySelector('.btn-danger-sm').addEventListener('click', () => deleteDocument(f.md5, f.filename));
        dom.docList.appendChild(li);
    });
}

async function deleteDocument(md5, filename) {
    if (!confirm(`确定删除文档 "${filename}"？\n删除后将无法通过此文档检索信息。`)) return;

    try {
        const resp = await fetch(`/api/knowledge/${encodeURIComponent(md5)}`, {
            method: 'DELETE',
        });
        const result = await resp.json();

        if (resp.ok) {
            showToast(result.message, 'success');
            loadDocumentList();
        } else {
            showToast(result.detail || '删除失败', 'error');
        }
    } catch (err) {
        showToast('删除失败：网络错误', 'error');
    }
}


// ============ Sidebar Toggle ============
function toggleSidebar() {
    dom.sidebar.classList.toggle('collapsed');
    const collapsed = dom.sidebar.classList.contains('collapsed');
    dom.sidebarToggle.style.display = collapsed ? 'none' : 'flex';
    dom.expandSidebar.style.display = collapsed ? 'flex' : 'none';
}


// ============ Toast ============
function showToast(message, type = 'success') {
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.textContent = message;
    dom.toastContainer.appendChild(toast);

    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transition = 'opacity 0.3s';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}


// ============ Utils ============
function escapeHtml(str) {
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}


// ============ Start ============
document.addEventListener('DOMContentLoaded', init);
```

---

### Task 9: 启动验证

**Files:**
- 无新建文件

- [ ] **Step 1: 验证所有模块可导入**

```bash
cd "d:/PROJECT/python/AIRAG/RAG项目"
python -c "
from rag import RagService
from kownledge_base import KnowledgeBaseService, parse_md5_records
from vector_stores import VectorStoreService
from file_history_store import get_history
import config_data
import app
print('全部模块导入成功')
"
```

Expected: `全部模块导入成功`

- [ ] **Step 2: 启动服务**

```bash
python app.py
```

Expected:
```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Started reloader process
INFO:     Started server process
```

- [ ] **Step 3: 验证 API 路由注册**

启动服务后，另开终端验证：

```bash
curl -s http://localhost:8000/ | head -5
```

Expected: 返回 HTML 页面内容

```bash
curl -s http://localhost:8000/api/sessions
```

Expected: `{"sessions":[{"id":"user_001",...}]}`

```bash
curl -s http://localhost:8000/api/knowledge/list
```

Expected: `{"files":[...]}` (根据现有 md5.text 内容返回)

- [ ] **Step 4: 浏览器手动验证**

1. 打开 `http://localhost:8000`
2. 左侧上传一个 txt 文件 → 确认出现在文档列表
3. 输入问题 → 确认逐字流式回复
4. 创建新会话 → 聊天 → 切换回旧会话
5. 删除文档 → 确认列表刷新

---

## 计划自检

| 检查项 | 结果 |
|--------|------|
| 规格覆盖 | ✅ 7个API路由全部实现、SPA布局、SSE流式、文件上传、会话管理、错误处理 |
| 占位符扫描 | ✅ 无 TBD/TODO/占位符，所有步骤有完整代码 |
| 类型一致性 | ✅ `session_id`、`md5` 参数在各任务间一致；前端 `state.currentSessionId` 与后端 `session_id` 对齐 |
| 任务粒度 | ✅ 每步 2-5 分钟可完成 |
