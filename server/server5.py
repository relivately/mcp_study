from mcp.server.fastmcp import FastMCP
import requests
import os

# TextIn API配置（请替换为你的实际信息）
API_URL = "https://api.textin.com/ai/service/v2/recognize"  # 示例地址，请用实际API文档地址替换
APP_ID = os.getenv("TEXTIN_APP_ID", "")
SECRET_CODE = os.getenv("TEXTIN_SECRET_CODE", "")

mcp = FastMCP("图片转文字服务（TextIn通用文档识别）")

@mcp.tool()
def ocr_image(image_path: str) -> str:
    """
    使用TextIn通用文档识别API识别图片文字。
    参数:
        image_path: 本地图片文件路径
    返回:
        识别出的文字
    """
    try:
        with open(image_path, "rb") as f:
            img_data = f.read()
        headers = {
            "x-ti-app-id": APP_ID,
            "x-ti-secret-code": SECRET_CODE,
            "Content-Type": "application/octet-stream"
        }
        response = requests.post(API_URL, headers=headers, data=img_data, timeout=30)
        response.raise_for_status()
        result = response.json()
        # 你需要根据TextIn返回的JSON结构提取文字内容
        # 假设返回格式为 {"result": {"lines": [{"text": "xxx"}, ...]}}
        if "result" in result and "lines" in result["result"]:
            lines = result["result"]["lines"]
            text = "\n".join([line.get("text", "") for line in lines])
            return text if text else "未识别到文字"
        else:
            return f"识别失败: {result.get('message', '未知错误')}"
    except Exception as e:
        return f"图片识别失败: {str(e)}"

if __name__ == "__main__":
    mcp.run(transport="stdio")