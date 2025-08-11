# server2.py（数据库的中间层）
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from mcp.server.fastmcp import FastMCP
from db.db_utils import query

# 初始化MCP服务器
mcp = FastMCP("dbserver")

@mcp.tool()
async def query_users(limit: int = 100, sort_by: str = "score") -> str:
    """
    查询 miniprogram 数据库下 users 表的前 limit 条数据，按 sort_by 字段降序
    sort_by: 可选 'id' 或 'score'
    """
    try:
        if sort_by not in ("id", "score"): #标明输出的列的名称，这里默认值是score
            return "排序字段只能是 'id' 或 'score'"
        sql = f"SELECT * FROM users ORDER BY {sort_by} DESC LIMIT %s"
        results = query(sql, (limit,))
        lines = []
        for row in results:
            lines.append(" | ".join(str(x) for x in row))
        return "\n".join(lines)
    except Exception as e:
        return f"数据库查询失败: {e}"

if __name__ == "__main__":
    mcp.run(transport='stdio')