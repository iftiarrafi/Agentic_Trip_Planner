import os
import asyncio
import certifi
from dotenv import load_dotenv
from langchain_mcp_adapters.client import MultiServerMCPClient
load_dotenv()

os.environ["SSL_CERT_FILE"] = certifi.where()
os.environ["REQUESTS_CA_BUNDLE"] = certifi.where()

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
AVIATIONSTACK_API_KEY=os.getenv("AVIATIONSTACK_API_KEY")

mcp_client = MultiServerMCPClient(
    {   
        # remote mcp server
        "tavily" :{
            "transport":"streamable_http",
            "url":f"https://mcp.tavily.com/mcp/?tavilyApiKey={TAVILY_API_KEY}"
        },
        # local mcp
        "aviationstack": {
            "transport": "stdio",
            "command": "uvx",
            "args": [
                "aviationstack-mcp"
            ],
            "env": {
                **os.environ,
                "AVIATIONSTACK_API_KEY": AVIATIONSTACK_API_KEY or "",
            },
        },
    }
)

# Tools : Tavily and aviation tools
tools = []
search_tool = None
aviation_tools = {}

async def initialize_mcp():
    
    global tools
    global search_tool
    global aviation_tools
    
    if search_tool is not None and aviation_tools : return
    
    tools = await mcp_client.get_tools()
    
    search_tool = next(
        tool
        for tool in tools
        if tool.name == "tavily_search"      
    )
    
    aviation_tools = {
        tool.name : tool
        for tool in tools
        if tool.name != "tavily_search"      
    }


async def tavily_mcp_search(query:str):
    await initialize_mcp()
    result = await search_tool.ainvoke({"query":query})
    return result

async def aviation_mcp_call(tool_name:str , tool_args = None):
    
    tool = next(
        t for t_name , t in aviation_tools.items()
        if t_name == tool_name
    )
    result = await tool.ainvoke(tool_args or {})
    return result



# ------------------- below are old codes ----------------

# async def get_all_tools():
#     tools = await mcp_client.get_tools()
#     for tool in tools : 
#         print(f"{tool.name}\n")

# asyncio.run(get_all_tools())
# tavily_search ,tavily_extract ,tavily_crawl , tavily_map , tavily_research
# But I only need 'tavily_search' tool

# # Now the main function to call from backend.py

# async def tavily_mcp_search(query:str):
#     await get_tavily_search_tool()
#     result = await tavily_search_tool.ainvoke({"query":query})
#     return result

# print(asyncio.run(tavily_mcp_server(query="Who is the CEO of anthropic")) )