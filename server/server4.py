import json
import httpx
from typing import Any
from mcp.server.fastmcp import FastMCP
import os
from dotenv import load_dotenv

mcp=FastMCP("location")

load_dotenv()
AMAP_API_BASE ="https://restapi.amap.com/v3"
API_key=os.getenv("AMAP_API_KEY")
USER_AGENT="location-app/1.0"   

async def call_amap_api(endpoint:str,params:dict)->dict[str,Any]:
    """统一的API调用函数"""
    params.update({"key":API_key,"output":"json"})
    headers={"User-Agent":USER_AGENT}

    async with httpx.AsyncClient() as client:
        try:
            response=await client.get(
                f"{AMAP_API_BASE}/{endpoint}",
                params=params,
                headers=headers,
                timeout=30.0
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            return {"error":f"HTTP错误:{e.response.status_code}"}
        except Exception as e:
            return {"error":f"请求失败:{str(e)}"}
        
def format_location_info(data:dict[str,Any],is_reverse:bool=False)->str:
    """统一的地址信息格式化函数"""
    if "error" in data:
        return data["error"]
    if data.get("status")!="1":
        return f"查询失败:{data.get('info','未知错误')}"
    if is_reverse:
        regeocode=data.get("regeocode",{})
        address_compontent=regeocode.get("addressComponent",{})

        return(
            f"详细地址:{regeocode.get('formatted_address','未知地址')}\n"
            f"省份:{address_compontent.get('province','')}\n"
            f"城市:{address_compontent.get('city','')}\n"
            f"区县:{address_compontent.get('district','')}\n"
            f"街道:{address_compontent.get('township','')}\n"
            f"小区:{address_compontent.get('neighborhood',{}).get('name','')}\n"
            f"建筑:{address_compontent.get('building',{}).get('name','')}"

        )
    else:
        geocodes=data.get("geocodes",[])
        if not geocodes:
            return "未找到匹配的地址"
        
        location=geocodes[0]
        return(
            f"地址:{location.get('formatted_address','未知地址')}\n"
            f"省份:{location.get('province','')}\n"
            f"城市:{location.get('city','')}\n"
            f"区县:{location.get('district','')}\n"
            f"坐标:{location.get('location','')}"
        )
    

@mcp.tool()
async def geocode_location(address:str)->str:
    """地理编码工具：将地址转换为经纬度坐标"""
    print("地理编码服务启动成功")
    data=await call_amap_api("geocode/geo",{"address":address})
    return format_location_info(data,is_reverse=False)

@mcp.tool()
async def reverse_geocode_location(longitude:str,latitude:str)->str:
    """逆地理编码工具"""
    print("逆地理编码服务启动成功")
    data=await call_amap_api("geocode/regeo",{"location":f"{longitude},{latitude}"})
    return format_location_info(data,is_reverse=True)

if __name__=="__main__":
    mcp.run(transport='stdio')
        
