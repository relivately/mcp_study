import json
import httpx
from typing import Any
from mcp.server.fastmcp import FastMCP
from dotenv import load_dotenv
import os


load_dotenv()
mcp=FastMCP("weatherserver")

OPENWEATHER_API_BASE = "https://api.openweathermap.org/data/2.5/weather"
WEATHER_API_KEY= os.getenv("WEATHER_API_KEY")
USER_AGENT = "weather-app/1.0"

async def fetch_weather(city:str)->dict[str,Any]|None:
    """从openweather获取天气信息"""

    params={
        "q":city,
        "appid":WEATHER_API_KEY,
        "units":"metric",
        "lang":"zh_cn"
    }
    headers={"User-Agent":USER_AGENT}

    async with httpx.AsyncClient() as client:
        try:
            response=await client.get(
                OPENWEATHER_API_BASE,
                params=params,
                headers=headers,
                timeout=30.0
            )
            response.raise_for_status()#?
            result=response.json()
            return result
        except httpx.HTTPStatusError as e:
            return{"error":f"HTTP错误:{e.response.status_code}"}
        except Exception as e:
            return{"error":f"请求失败:{str(e)}"}
        
def format_weather(data:dict[str,Any]|str)->str:
    """将天气数据格式化为容易读取文本"""
    if isinstance(data,str):
        try:
            data=json.loads(data)
        except Exception as e:
            return f"无法解析天气数据：{e}"
        
    if "error" in data:
        return data["error"]
    
    city=data.get("name","未知")
    country=data.get("sys",{}).get("country","weizhi")
    temp=data.get("main",{}).get("temp","N/A")
    humidity=data.get("main",{}).get("humidity","N/A")
    wind_speed=data.get("wind",{}).get("speed","N/A")
    weather_list=data.get("weather",[{}])
    description=weather_list[0].get("description","weizhi")
    
    result=(
        f"{city},{country}\n"
        f"温度{temp}\n"
        f"湿度{humidity}\n"
        f"风速{wind_speed}\n"
        f"天气{description}\n"
    )
    return result

@mcp.tool()

async def query_weather(location:str)->str:
    print("server study启动成功")
    data=await fetch_weather(location)
    result=format_weather(data)
    return result

if __name__=="__main__":
    mcp.run(transport='stdio')

