# 客户端模块，所有的这些服务都可以和这个模块结合，
import asyncio
import sys
from mcp import  ClientSession,StdioServerParameters
from mcp.client.stdio import  stdio_client
from contextlib import   AsyncExitStack
import os
import json
from typing import  Optional
from openai import OpenAI
from dotenv import load_dotenv

#加载.env文件，确保API Key收到保护
load_dotenv()

class MCPClient:
    def __init__ (self):
        """初始化mcp客户端"""
        self.exit_stack=AsyncExitStack()
        self.openai_api_key=os.getenv("OPENAI_API_KEY")#读取的key
        self.base_url=os.getenv("BASE_URL")#读取的base-url
        self.model=os.getenv("MODEL")#读取model
        if not self.openai_api_key:
            raise ValueError("未找到openai key，请在.env文件中配置")
        self.client=OpenAI(api_key=self.openai_api_key,base_url=self.base_url)
        self.session:Optional[ClientSession]=None  ##*
        self.exit_stack=AsyncExitStack()
    async def connect_to_server(self,server_script_path:str):
        """连接到MCP服务器并列出可用工具"""
        is_python=server_script_path.endswith('.py')
        is_js=server_script_path.endswith('.js')
        if not(is_python or is_js):
            raise ValueError("服务器脚本必须是.py或.js")
        command="python"if is_python else "node"
        server_params=StdioServerParameters(
            command=command,
            args=[server_script_path],
            env=None  # 传递当前环境变量
        )
        #启动mcp服务器并建立通信 这里是难点，就是我们所说的三次握手，TCP协议
        stdio_transport=await self.exit_stack.enter_async_context(stdio_client(server_params))#建立会话，传输进去一些参数
        self.stdio,self.write=stdio_transport
        self.session=await self.exit_stack.enter_async_context(ClientSession(self.stdio,self.write))  #创建会话对象，

        await self.session.initialize()#初始化会话，没有这一步没法使用这个会话。

        response=await self.session.list_tools()#列出工具
        tools=response.tools
        print("\n已经连接到服务器，支持一下工具",[tool.name for tool in tools])


    async def process(self,query:str)->str:
        """调用openai API 处理查询"""


        messages = [{"role": "user", "content": query}]

        response=await self.session.list_tools()
        available_tools=[{
            "type":"function", #通过 self.session.list_tools() 异步获取可用工具列表，并格式化为 OpenAI 工具调用所需的 JSON 结构
            "function":{
                "name": tool.name,
                "description":tool.description,
                "inout_schema":tool.inputSchema
            }
        }for tool in response.tools]
        response=self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            tools=available_tools
        )
        content=response.choices[0]
        print("这是执行工具之前的代码",content)
        if content.finish_reason == "tool_calls":
            tool_call = content.message.tool_calls[0]
            tool_name = tool_call.function.name
            tool_args = json.loads(tool_call.function.arguments)
            print("这是执行工具之后的代码",tool_name,tool_args) 

            #执行工具
            
            result=await self.session.call_tool(tool_name,tool_args)
            print(result)
            print(f"\n\n[calling tool{tool_name}with args{tool_args}]\n\n")

            #将模型返回的调用哪个工具数据和工具执行完成后的数据存储到messages
            messages.append(content.message.model_dump())
            messages.append({
                "role":"tool",
                "content":result.content[0].text,
                "tool_call_id":tool_call.id
            })
            print(messages)
            #将上边的结果再返回给大模型用于生成最终的结果
            response=self.client.chat.completions.create(
                model=self.model,
                messages=messages,
            )
            print(response)
            return response.choices[0].message.content
        return content.message.content


    async def chat_loop(self):
            """运行交互式聊天循环"""
            print("\nMCP客户端已经启动！输入 quit 退出")

            while True:
             try:
                 query=input("\nQuery:").strip() #去除首尾空格
                 if query.lower()=="quit":
                     break
                 response=await self.process(query)
                 print(f"\nopenAI{response}")
             except Exception as e:
                 print((f"\n 发生错误：{str(e)}"))

    async def cleanup(self):
            """"清理资源"""
            await self.exit_stack.aclose() #关闭资源服务器

async def main():
    if len(sys.argv)<2:
        print("Usage: python client.py <path_to_server_script>")
        sys.exit(1)
    client=MCPClient()
    try:
        await client.connect_to_server(sys.argv[1]) #必须是python client.py ...
        await client.chat_loop()
    finally:
        await client.cleanup()

if __name__=="__main__":
    import sys
    asyncio.run(main())

