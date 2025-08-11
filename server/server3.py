# server_final.py  最终的文件读取服务器
#这里之前报错，不要使用pandas，因为pandas的某些操作（特别是pd.read_excel()）在异步环境中可能会阻塞事件循环
#表现：工具调用卡在await self.session.call_tool()这一步
#解决：使用asyncio.get_event_loop().run_in_executor()在线程池中执行同步操作
from mcp.server.fastmcp import FastMCP
import os
import sys
import asyncio

mcp = FastMCP("final_file_reader")

def read_excel_with_xlrd(file_path: str) -> str:
    """
    使用xlrd读取Excel文件（.xls格式）
    """
    try:
        import xlrd
        print(f"使用xlrd读取Excel文件: {file_path}", file=sys.stderr)
        
        workbook = xlrd.open_workbook(file_path)
        sheet = workbook.sheet_by_index(0)
        
        result = []
        for row_idx in range(min(20, sheet.nrows)):
            row_data = []
            for col_idx in range(sheet.ncols):
                cell_value = sheet.cell_value(row_idx, col_idx)
                row_data.append(str(cell_value) if cell_value is not None else "")
            if any(cell.strip() for cell in row_data):
                result.append(" | ".join(row_data))
        
        workbook.release_resources()
        
        if result:
            return f"Excel文件内容:\n" + "\n".join(result)
        else:
            return "Excel文件内容为空"
            
    except Exception as e:
        print(f"xlrd读取失败: {e}", file=sys.stderr)
        return f"Excel读取失败: {e}"

def read_excel_with_openpyxl(file_path: str) -> str:
    """
    使用openpyxl读取Excel文件（.xlsx格式）
    """
    try:
        from openpyxl import load_workbook
        print(f"使用openpyxl读取Excel文件: {file_path}", file=sys.stderr)
        
        wb = load_workbook(filename=file_path, read_only=True)
        ws = wb.active
        
        result = []
        for row in ws.iter_rows(max_row=20, values_only=True):
            if any(cell is not None for cell in row):
                result.append(" | ".join(str(cell) if cell is not None else "" for cell in row))
        
        wb.close()
        
        if result:
            return f"Excel文件内容:\n" + "\n".join(result)
        else:
            return "Excel文件内容为空"
            
    except Exception as e:
        print(f"openpyxl读取失败: {e}", file=sys.stderr)
        return f"Excel读取失败: {e}"

def read_txt_file(file_path: str) -> str:
    """
    读取文本文件
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        return content
    except Exception as e:
        return f"文本文件读取失败: {e}"

@mcp.tool()
async def read_document(file_path: str) -> str:
    """
    读取文档（支持txt和Excel）
    """
    print(f"调用read_document工具，文件路径: {file_path}", file=sys.stderr)
    
    if not os.path.exists(file_path):
        return f"文件不存在: {file_path}"
    
    file_ext = os.path.splitext(file_path)[1].lower()
    
    if file_ext == '.txt':
        result = read_txt_file(file_path)
    elif file_ext == '.xls':
        # 使用线程池执行xlrd读取
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(None, read_excel_with_xlrd, file_path)
    elif file_ext == '.xlsx':
        # 使用线程池执行openpyxl读取
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(None, read_excel_with_openpyxl, file_path)
    else:
        return f"不支持的文件格式: {file_ext}"
    
    print(f"read_document工具执行完成，结果长度: {len(result)}", file=sys.stderr)
    return result

@mcp.tool()
async def combine_documents(file_path1: str, file_path2: str) -> str:
    """
    合并两个文档
    """
    try:
        print(f"调用combine_documents工具，文件1: {file_path1}, 文件2: {file_path2}", file=sys.stderr)
        
        # 读取第一个文件
        print("开始读取第一个文件...", file=sys.stderr)
        content1 = await read_document(file_path1)
        print(f"第一个文件读取完成，长度: {len(content1)}", file=sys.stderr)
        
        # 读取第二个文件
        print("开始读取第二个文件...", file=sys.stderr)
        content2 = await read_document(file_path2)
        print(f"第二个文件读取完成，长度: {len(content2)}", file=sys.stderr)
        
        # 检查是否有错误
        if content1.startswith("文件不存在") or content1.startswith("读取失败"):
            return f"第一个文件读取失败: {content1}"
        
        if content2.startswith("文件不存在") or content2.startswith("读取失败"):
            return f"第二个文件读取失败: {content2}"
        
        # 综合处理
        print("开始综合处理...", file=sys.stderr)
        combined_content = f"""
=== 文档1内容 ({file_path1}) ===
{content1}

=== 文档2内容 ({file_path2}) ===
{content2}

=== 综合信息 ===
文档1长度: {len(content1)} 字符
文档2长度: {len(content2)} 字符
总长度: {len(content1) + len(content2)} 字符
"""
        print(f"综合处理完成，结果长度: {len(combined_content)}", file=sys.stderr)
        return combined_content
        
    except Exception as e:
        print(f"combine_documents工具执行时发生错误: {e}", file=sys.stderr)
        return f"综合处理失败: {e}"

if __name__ == "__main__":
    print("启动最终文件读取服务器...", file=sys.stderr)
    mcp.run(transport='stdio') 