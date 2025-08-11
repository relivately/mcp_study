from fastapi import FastAPI, Request, UploadFile, File
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from client import MCPClient
import shutil
import os

app = FastAPI()
templates = Jinja2Templates(directory="templates")

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/chat") #访问chat
async def chat(request: Request):
    data = await request.json()
    query = data.get("query", "")
    service = data.get("service", "server/server.py")  # 默认天气服务
    
    try:
        client = MCPClient()
        await client.connect_to_server(service)
        response = await client.process(query)
        await client.cleanup()
        return JSONResponse({"response": response})
    except Exception as e:
        error_msg = str(e)
        return JSONResponse({"response": f"错误: {error_msg}"}, status_code=500)

@app.post("/ocr")
async def ocr(file: UploadFile = File(...)):
    # 保存上传的图片到临时目录
    temp_path = f"temp_{file.filename}"
    with open(temp_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    try:
        client = MCPClient()
        await client.connect_to_server("server/server.py")
        # 调用 OCR 工具
        result = await client.process(f"ocr_image(image_path='{temp_path}')")
        await client.cleanup()
        return JSONResponse({"text": result})
    finally:
        os.remove(temp_path)