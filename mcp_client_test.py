import os
import asyncio
import certifi
from dotenv import load_dotenv
from langchain_mcp_adapters.client import MultiServerMCPClient
load_dotenv()

os.environ["SSL_CERT_FILE"] = certifi.where()
os.environ["REQUESTS_CA_BUNDLE"] = certifi.where()

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

mcp_client = MultiServerMCPClient(
    {
        "tavily" :{
            "transport":"streamable_http",
            "url":f"https://mcp.tavily.com/mcp/?tavilyApiKey={TAVILY_API_KEY}"
        }
    }
)

async def get_all_tools():
    tools = await mcp_client.get_tools()
    for tool in tools : 
        print(f"{tool.name}\n")

# asyncio.run(get_all_tools())
# tavily_search ,tavily_extract ,tavily_crawl , tavily_map , tavily_research
# But I only need 'tavily_search' tool

tavily_search_tool = None

async def get_tavily_search_tool():
    global tavily_search_tool
    if tavily_search_tool is not None : return
    
    tools = await mcp_client.get_tools()
    
    tavily_search_tool = next(
        tool
        for tool in tools 
        if tool.name == "tavily_search"        
    )
    
# asyncio.run(get_tavily_search_tool())
# print(tavily_search_tool.name)

# Now the main function to call from backend.py

async def tavily_mcp_search(query:str):
    await get_tavily_search_tool()
    result = await tavily_search_tool.ainvoke({"query":query})
    return result

# print(asyncio.run(tavily_mcp_server(query="Who is the CEO of anthropic")) )