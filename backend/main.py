"""FastAPI 服务入口 — 名诚印务制本有限公司官网后端"""
import os
import json
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse, JSONResponse, HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from backend.document_indexer import indexer
from backend.deepseek_client import chat_stream

app = FastAPI(title="名诚印务制本有限公司 - AI 智能客服")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

FRONTEND_DIR = Path(__file__).parent.parent / "frontend"


@app.on_event("startup")
async def startup():
    indexer.scan_and_index()
    print(f"[启动] 已索引 {len(indexer.chunks)} 个文档块，覆盖 {len(indexer.get_file_list())} 个文件")


# === API 端点 ===

@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "files_indexed": len(indexer.get_file_list()),
        "chunks": len(indexer.chunks),
    }


@app.post("/api/chat")
async def chat(request: Request):
    """流式对话接口，返回 SSE 事件流"""
    body = await request.json()
    user_message = body.get("message", "")
    history = body.get("history", [])

    # 检索相关文档
    relevant = indexer.search(user_message, top_k=5)
    if relevant:
        context = "\n---\n".join([f"[来源: {d['source']}]\n{d['chunk']}" for d in relevant])
    else:
        context = indexer.get_all_context()

    async def generate():
        async for token in chat_stream(user_message, context, history):
            yield f"data: {json.dumps({'token': token}, ensure_ascii=False)}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")


@app.post("/api/chat/refresh")
async def refresh_index():
    count = indexer.scan_and_index(force=True)
    return {"status": "ok", "chunks": count, "files": indexer.get_file_list()}


@app.post("/api/contact")
async def submit_contact(request: Request):
    body = await request.json()
    name = body.get("name", "")
    phone = body.get("phone", "")
    message = body.get("message", "")
    if not name or not phone:
        return JSONResponse({"status": "error", "msg": "姓名和电话为必填项"}, status_code=400)
    # 将咨询信息写入本地日志文件
    log_file = Path(__file__).parent / "contacts.log"
    import datetime
    entry = f"[{datetime.datetime.now().isoformat()}] 姓名: {name}, 电话: {phone}, 需求: {message}\n"
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(entry)
    return {"status": "ok", "msg": "感谢您的咨询，我们会尽快与您联系！"}


@app.get("/api/products")
async def get_products():
    """产品列表（可从后端配置动态读取）"""
    return [
        {
            "id": 1,
            "name": "名片印刷",
            "icon": "card",
            "desc": "高档特种纸名片，多种工艺可选：烫金、UV、凹凸、覆膜等",
        },
        {
            "id": 2,
            "name": "画册制作",
            "icon": "book",
            "desc": "企业宣传画册、产品目录、纪念册，精装/胶装/骑马钉装订",
        },
        {
            "id": 3,
            "name": "包装彩盒",
            "icon": "box",
            "desc": "礼品盒、食品包装、化妆品盒，提供结构设计与打样服务",
        },
        {
            "id": 4,
            "name": "不干胶标签",
            "icon": "tag",
            "desc": "卷筒/平张不干胶标签，支持覆膜、烫金、模切等后道工艺",
        },
        {
            "id": 5,
            "name": "联单票据",
            "icon": "file",
            "desc": "无碳复写联单、送货单、收据，多联配页号码印刷",
        },
        {
            "id": 6,
            "name": "企业物料",
            "icon": "briefcase",
            "desc": "信封信纸、手提袋、台历挂历、企业日常办公印刷品",
        },
    ]


# === 前端静态页面 ===

@app.get("/", response_class=HTMLResponse)
async def index():
    html_path = FRONTEND_DIR / "index.html"
    if html_path.exists():
        return html_path.read_text(encoding="utf-8")
    return HTMLResponse("<h1>网站建设中...</h1>", status_code=200)


# 挂载静态资源
if (FRONTEND_DIR / "css").exists():
    app.mount("/css", StaticFiles(directory=str(FRONTEND_DIR / "css")), name="css")
if (FRONTEND_DIR / "js").exists():
    app.mount("/js", StaticFiles(directory=str(FRONTEND_DIR / "js")), name="js")
if (FRONTEND_DIR / "assets").exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIR / "assets")), name="assets")
