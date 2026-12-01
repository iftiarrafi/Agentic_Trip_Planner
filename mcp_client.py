import os
import sys
import asyncio
import certifi
from pathlib import Path
from dotenv import load_dotenv
from langchain_mcp_adapters.client import MultiServerMCPClient
load_dotenv()


os.environ["SSL_CERT_FILE"] = certifi.where()
os.environ["REQUESTS_CA_BUNDLE"] = certifi.where()


PROJECT_DIR = Path(__file__).resolve().parent
WEATHER_SERVER_PATH = PROJECT_DIR / "custom_weather_mcp_server.py"


TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
AVIATIONSTACK_API_KEY=os.getenv("AVIATIONSTACK_API_KEY")
OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")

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
        "weather" : {
            "transport" : "stdio",
            "command":sys.executable,
            "args":[str(WEATHER_SERVER_PATH)],
            "env": {
                **os.environ,
                "OPENWEATHER_API_KEY" : OPENWEATHER_API_KEY or ""
            }
        }
    }
)

# Tools : Tavily, Aviation & Weather tools

mcp_tools = []

async def get_all_tools() :
    
    global mcp_tools
    
    try:
        mcp_tools = await mcp_client.get_tools()
    except Exception as e:
        print(f"Could not connect to MCP, ERROR : {e}")
    return mcp_tools

# Tavily MCP search tool

search_tool = None
aviation_tools = []
weather_tool = None
forecast_tool = None

async def initialize_tavily_mcp():
    
    global search_tool
    
    if search_tool is not None : return
    
    if not mcp_tools: await get_all_tools()
    
    search_tool = next(
        tool
        for tool in mcp_tools
        if tool.name == "tavily_search"
    )
    
async def tavily_mcp_search(query: str):
    await initialize_tavily_mcp()

    result = await search_tool.ainvoke(
        {
            "query": query
        }
    )

    return result


# Aviation tools
async def initialize_aviation_mcp():
    global aviation_tools
    
    if not mcp_tools: await get_all_tools()
    
    for tool in mcp_tools :
        if tool.name in ["list_airports", "list_airlines"]:
            aviation_tools.append(tool)
            if len(aviation_tools) == 2 : break

async def aviation_mcp_call(tool_name : str , tool_args: dict = None):
    await initialize_aviation_mcp()
    tool = next(
        tool
        for tool in aviation_tools
        if tool.name == tool_name
    )
    result = await tool.ainvoke(
        tool_args or {}
    )

    return result


# Weather tools

async def initialize_weather_mcp():
    global weather_tool
    global forecast_tool
    
    if not mcp_tools: await get_all_tools()
    
    if weather_tool is not None and forecast_tool is not None : return
    
    for tool in mcp_tools :
        if tool.name == "get_current_weather":
            weather_tool = tool
        elif tool.name == "get_current_forecast":
            forecast_tool = tool
            
async def weather_mcp_search(city : str):
    await initialize_weather_mcp()
    
    result = await weather_tool.ainvoke({
        "city":city
    })
    return result

async def forecast_mcp_search(city: str):
    await initialize_weather_mcp()

    result = await forecast_tool.ainvoke({
            "city": city
        }
    )

    return result

