"""
RAG 智能客服 — FastAPI 后端入口
启动: python app.py
访问: http://localhost:8000
"""
import os
import io
import uuid
import json
import datetime
import asyncio

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from docx import Document

from rag import RagService
from kownledge_base import KnowledgeBaseService
import config_data as config

# ========== FastAPI 实例 ==========
app = FastAPI(title="RAG 智能客服")

# ========== 静态文件 ==========
os.makedirs("static", exist_ok=True)
os.makedirs("templates", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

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
async def index():
    """渲染 SPA 主页"""
    with open("templates/index.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())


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


# ========== 知识库管理路由 ==========
@app.post("/api/knowledge/upload")
async def upload_knowledge(file: UploadFile = File(...)):
    """上传 txt 或 docx 文档到知识库"""
    filename = file.filename or ""

    # 校验文件类型
    if not (filename.endswith(".txt") or filename.endswith(".docx")):
        raise HTTPException(status_code=422, detail="仅支持 .txt 和 .docx 文件")

    # 读取文件内容
    content = await file.read()

    if filename.endswith(".txt"):
        try:
            text = content.decode("utf-8")
        except UnicodeDecodeError:
            raise HTTPException(status_code=400, detail="文件编码错误，请使用 UTF-8 编码")
    else:
        # .docx 文件
        try:
            doc = Document(io.BytesIO(content))
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
            text = "\n".join(paragraphs)
        except Exception:
            raise HTTPException(status_code=400, detail="docx 文件解析失败，请确认文件未损坏")

    if not text.strip():
        raise HTTPException(status_code=400, detail="文件内容为空")

    # 调用知识库服务入库
    try:
        result = kb_service.upload_by_str(text, filename)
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


# ========== 聊天历史路由 ==========
@app.get("/api/chat/history")
async def get_chat_history(session_id: str):
    """获取指定会话的聊天历史"""
    try:
        chat_dir = "./chat_history"
        filepath = os.path.join(chat_dir, session_id)
        if not os.path.exists(filepath):
            return {"messages": []}
        with open(filepath, "r", encoding="utf-8") as f:
            raw_messages = json.load(f)
        messages = []
        for msg in raw_messages:
            msg_type = msg.get("type", "")
            role = "user" if msg_type == "human" else "assistant"
            content = msg.get("data", {}).get("content", "")
            if content:
                messages.append({"role": role, "content": content})
        return {"messages": messages}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"读取历史失败：{str(e)}")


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


@app.delete("/api/sessions/{session_id}")
async def delete_session(session_id: str):
    """删除指定会话及其聊天历史"""
    try:
        chat_dir = "./chat_history"
        filepath = os.path.join(chat_dir, session_id)
        if not os.path.exists(filepath):
            raise HTTPException(status_code=404, detail="会话不存在")
        os.remove(filepath)
        return {"status": "ok", "message": f"会话 '{session_id}' 已删除"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除会话失败：{str(e)}")


@app.put("/api/sessions/{session_id}/rename")
async def rename_session(session_id: str, new_name: str):
    """重命名会话"""
    try:
        chat_dir = "./chat_history"
        old_path = os.path.join(chat_dir, session_id)
        new_path = os.path.join(chat_dir, new_name)

        if not os.path.exists(old_path):
            raise HTTPException(status_code=404, detail="会话不存在")
        if os.path.exists(new_path):
            raise HTTPException(status_code=409, detail="会话名称已存在")
        if not new_name or not new_name.strip():
            raise HTTPException(status_code=400, detail="会话名称不能为空")

        os.rename(old_path, new_path)
        return {"status": "ok", "message": f"会话已重命名为 '{new_name}'", "new_name": new_name}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"重命名失败：{str(e)}")


# ========== 启动入口 ==========
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app:app",
        host=config.app_host,
        port=config.app_port,
        reload=True,
    )
