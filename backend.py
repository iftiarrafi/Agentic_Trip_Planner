import os 
import asyncio
import certifi
import operator
from dotenv import load_dotenv
from langgraph.graph.message import add_messages
from typing import TypedDict, Annotated
import uuid
import psycopg
from psycopg.rows import dict_row
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.postgres import PostgresSaver
from langchain_core.messages import BaseMessage,AnyMessage,HumanMessage,AIMessage,SystemMessage
from langchain_groq import ChatGroq
from langchain_google_genai import ChatGoogleGenerativeAI

from mcp_client import tavily_mcp_search , aviation_mcp_call , weather_mcp_search , forecast_mcp_search

load_dotenv()

os.environ["SSL_CERT_FILE"] = certifi.where()
os.environ["REQUESTS_CA_BUNDLE"] = certifi.where()

DB_URL = os.getenv("DB_URL")

# llm = ChatGroq(
#     model="openai/gpt-oss-120b" ,
#     api_key=os.getenv('GROQ_API_KEY') ,
# )

llm = ChatGoogleGenerativeAI(
    api_key = os.getenv("GOOGLE_API_KEY") ,
    model="gemini-3.1-flash-lite",
    temperature=0.3,
    max_tokens=2048
)

#---------------------- STATE---------------------
class TravelState(TypedDict):
    messages: Annotated[list[BaseMessage] , add_messages]
    user_query : str
    flight_results : str
    hotel_results : str
    weather_results : str
    itinerary : str
    llm_calls : Annotated[int, operator.add]
    


#-------------------- Agents ----------------------

# 1. FLight agent
FLIGHT_AGENT_PROMPT = """
    You are a travel flight expert.

    User Query:
    {query}

    Airport Information:
    {airport_data}

    Airline Information:
    {airline_data}

    Generate:

    1. Likely departure airport
    2. Likely arrival airport
    3. Airlines serving this route
    4. Typical flight duration
    5. Estimated airfare range
    6. Peak season pricing warning
    7. Booking advice

    Return concise travel guidance.
"""

def flight_agent(state: TravelState):
    query = state['user_query']
    try:
        airports = asyncio.run(aviation_mcp_call("list_airports"))
        
        airlines = asyncio.run(aviation_mcp_call("list_airlines"))
        
        prompt = FLIGHT_AGENT_PROMPT.format(
            query=query,
            airport_data=str(airports)[:3000],
            airline_data=str(airlines)[:3000]
        )
        response = llm.invoke([
            SystemMessage(content="You are an expert travel flight planner."),
            HumanMessage(content=prompt)
        ])
        
        flight_data = response.content
        
    except Exception as e:
        flight_data = f"Flight information unavailable: {str(e)}"
    
    return {
        "messages": [
            AIMessage(
                content="Flight recommendations generated"
            )
        ],
        "flight_results": get_text_content(flight_data),
        "llm_calls": 1
    }


# 1. Hotel search agent

def hotel_agent(state:TravelState)-> dict:
    
    query = f"Best hotel for {state['user_query']}" 
    
    hotel_results = asyncio.run(tavily_mcp_search(query))
    
    return {
        "messages" :[
            AIMessage(content="Hotel Information has been fetched")
        ],
        "hotel_results" : get_text_content(hotel_results),
        "llm_calls" : 1
    }


# 3. New Weather Search agent

def extract_city(query : str):
    """Function is used to extract destination city / country name from user prompt"""
    prompt = f"""
    Extract only the destination city or country.

    Query:
    {query}

    Return only destination name.
    """
    
    response = llm.invoke(prompt)
    
    if isinstance(response.content , list):
        return str(response.content).strip()
    
    return response.content.strip()

def weather_agent(state : TravelState) -> dict :
    
    city = extract_city(state['user_query'])
    
    weather_data = asyncio.run(weather_mcp_search(city=city))
    forecast_data = asyncio.run(forecast_mcp_search(city=city))

    data = f""""
    Current Weather : {weather_data}
    Current Forecast : {forecast_data}
    """
    
    return {
        "weather_results" : data,
        "messages" : [AIMessage(content="Weather information fetched")],
        "llm_calls" : 1
    }
    

# 3. itinerary agent

def itinerary_agent(state: TravelState) -> dict :
    prompt = f"""
        create a complete travel itinerary.
        
        user query : {state['user_query']} 
        
        flight results : {state['flight_results']}
        
        hotel results : {state['hotel_results']}
        
        weather results : {state['weather_results']}
        
        Make the itinerary practical, budget-aware, and easy to follow.
    """
    
    
    response = llm.invoke([
        SystemMessage(content="You are an expert Travel planner."),
        HumanMessage(content=prompt)
    ])
    
    return {
        #"itinerary": response.content,
        "itinerary": get_text_content(response.content),
        "messages": [response],
        "llm_calls": 1
    }
    
    
# 4. Final agents

def final_agent(state: TravelState):
    final_prompt = f"""
        Generate the final travel response for the user.

        User Request:
        {state['user_query']}

        Flights:
        {state['flight_results']}

        Hotels:
        {state['hotel_results']}
        
        Weather:
        {state['weather_results']}

        Itinerary:
        {state['itinerary']}

        Format the final answer beautifully using these sections:

        1. Trip Summary
        2. Flight Information
        3. Hotel Suggestions
        4. Day-by-Day Itinerary
        5. Estimated Budget
        6. Final Recommendations

        Important:
        - Be clear and practical.
        - Mention that live flight API may not provide ticket prices if pricing is unavailable.
        - Keep the response useful for real travel planning.
"""

    response = llm.invoke([
        SystemMessage(content="You are a professional AI travel booking assistant."),
        HumanMessage(content=final_prompt)
    ])

    return {
        "messages": [response],
        "llm_calls": 1
    }
    
    

graph = StateGraph(TravelState)

graph.add_node("flight_agent", flight_agent)
graph.add_node("hotel_agent", hotel_agent)
graph.add_node("weather_agent", weather_agent)
graph.add_node("itinerary_agent", itinerary_agent)
graph.add_node("final_agent", final_agent)

graph.add_edge(START, "flight_agent")
graph.add_edge(START, "hotel_agent")
graph.add_edge(START, "weather_agent")
graph.add_edge("flight_agent", "itinerary_agent")
graph.add_edge("hotel_agent" , "itinerary_agent")
graph.add_edge("weather_agent", "itinerary_agent")
graph.add_edge("itinerary_agent", "final_agent")
graph.add_edge("final_agent", END)


_conn = psycopg.connect(
    DB_URL, autocommit=True,row_factory=dict_row
)

checkpointer = PostgresSaver(_conn)

travel_graph = graph.compile(checkpointer=checkpointer)

# Now main function for FASTAPI

def get_text_content(content):
    if isinstance(content, str):
        return content

    if isinstance(content, list):
        return "".join(
            block.get("text", "") if isinstance(block, dict)
            else str(block)
            for block in content
        )

    return str(content)

def run_travel_agent(user_input : str , thread_id : str | None = None):
    
    if not thread_id : 
        thread_id = f"user_{uuid.uuid4().hex}"
        
    config = {
        "configurable" :{
            "thread_id" : thread_id
        }
    }
    
    data = {
        "messages" :[HumanMessage(content=user_input)],
        "user_query": user_input,
        "flight_results":"",
        "weather_results": "",
        "hotel_results":"",
        "itinerary":"",
        "llm_calls":0,
    }
    
    result = travel_graph.invoke(data,config=config)
    
    #final_answer = result["messages"][-1].content
    final_answer = get_text_content(result["messages"][-1].content)
    
    return {
    "thread_id": thread_id,
    "answer": final_answer,
    "flight_results": result.get("flight_results", ""),
    "hotel_results": result.get("hotel_results", ""),
    "weather_results": result.get("weather_results", ""),
    "itinerary": result.get("itinerary", ""),
    "llm_calls": result.get("llm_calls", 0),
    }