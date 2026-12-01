import os
import requests
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP
load_dotenv()

mcp = FastMCP("Weather MCP Server")

OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")

url = "https://api.openweathermap.org/data/2.5"

@mcp.tool()
def get_current_weather(city : str) :
    
    response = requests.get(
        url=f"{url}/weather",
        params={
            "q":city , "appid": OPENWEATHER_API_KEY , "units":"metric"
        }
    )
    data = response.json()
    
    if response.status_code != 200 : return data
    
    return {
        "city": data["name"],
        "temperature_c": data["main"]["temp"],
        "feels_like_c": data["main"]["feels_like"],
        "humidity": data["main"]["humidity"],
        "condition": data["weather"][0]["description"],
        "wind_speed": data["wind"]["speed"]
    }

@mcp.tool()
def get_current_forecast(city : str) :
    
    response = requests.get(
        url = f"{url}/forecast",
        params={
            "q":city , "appid": OPENWEATHER_API_KEY , "units":"metric"
        }
    )

    data = response.json()

    forecast = []

    for item in data["list"][:5]:

        forecast.append(
            {
                "datetime": item["dt_txt"],
                "temperature": item["main"]["temp"],
                "weather": item["weather"][0]["description"]
            }
        )

    return {
        "city": city,
        "forecast": forecast
    }


if __name__ == "__main__":
    mcp.run()