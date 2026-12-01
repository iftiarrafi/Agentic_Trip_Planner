# TourBuddy AI

TourBuddy AI is a FastAPI travel-planning web app. It uses a LangGraph workflow and language model to create trip guidance, with MCP integrations for hotel web search, aviation information, and weather forecasts. The browser UI can display an answer, copy it, or download it as a PDF.

## Demo Video

[![TourBuddy AI Demo](https://youtu.be/bkiopin0Dt4)]([https://www.youtube.com/watch?v=YOUR_YOUTUBE_VIDEO_ID])

▶️ **[Watch TourBuddy AI Demo on YouTube]([https://www.youtube.com/watch?v=YOUR_YOUTUBE_VIDEO_ID](https://youtu.be/bkiopin0Dt4))**

## Features

- Generates a trip summary and itinerary from a natural-language request.
- Retrieves hotel search results through Tavily MCP.
- Retrieves airport and airline information through AviationStack MCP.
- Retrieves current weather and forecast information through a local OpenWeather MCP server.
- Saves graph state using a PostgreSQL checkpointer.
- Serves the UI and `/api/travel` endpoint from FastAPI.

## Agent workflow

The LangGraph starts the flight, hotel, and weather agents in parallel. All three feed into itinerary generation, which then feeds the final response node.

```mermaid
flowchart TD
    START([Start]) --> FLIGHT[Flight agent<br/>AviationStack airport and airline data]
    START --> HOTEL[Hotel agent<br/>Tavily hotel search]
    START --> WEATHER[Weather agent<br/>Extract destination, then OpenWeather current conditions and forecast]
    FLIGHT --> ITINERARY[Itinerary agent<br/>Build trip itinerary]
    HOTEL --> ITINERARY
    WEATHER --> ITINERARY
    ITINERARY --> FINAL[Final agent<br/>Format complete travel response]
    FINAL --> END([End])
```

The graph uses a shared state containing the user query, messages, results, and LLM call count. PostgreSQL checkpointing stores graph state by `thread_id`.

## Requirements

- Python version compatible with the packages in `requirements.txt`.
- PostgreSQL database reachable by the application.
- API credentials for Google Gemini, Tavily, AviationStack, and OpenWeather.
- `uvx` available on `PATH` to launch the AviationStack MCP server.

Install the listed Python dependencies in a virtual environment:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Configuration

Create a `.env` file in the project root with the following values:

```dotenv
DB_URL=postgresql://USER:PASSWORD@HOST:PORT/DATABASE
GOOGLE_API_KEY=your_google_api_key
TAVILY_API_KEY=your_tavily_api_key
AVIATIONSTACK_API_KEY=your_aviationstack_api_key
OPENWEATHER_API_KEY=your_openweather_api_key
```

Keep `.env` private; it contains credentials. The repository's `.gitignore` excludes it.

## Run

From the project root, start the development server:

```powershell
python app.py
```

Open <http://127.0.0.1:8000>. The API health endpoint is <http://127.0.0.1:8000/health>. Submit a request to `POST /api/travel` with JSON such as:

```json
{
  "message": "Plan a 7 day trip to Japan from Bangladesh under 200000 BDT",
  "thread_id": null
}
```

The response includes an answer, a thread ID, intermediate flight/hotel/itinerary results, and an LLM call count. Reuse the returned `thread_id` to continue the same graph conversation.

## Project layout

| Path | Purpose |
| --- | --- |
| `app.py` | FastAPI app, web routes, and request handling |
| `backend.py` | LangGraph state, agents, model configuration, and PostgreSQL checkpointing |
| `mcp_client.py` | Tavily, AviationStack, and local weather MCP client setup |
| `custom_weather_mcp_server.py` | OpenWeather MCP tools for current conditions and forecast |
| `templates/index.html` | Main web page |
| `static/script.js` | Browser interactions and API calls |
| `static/style.css` | Page styling |
| `requirements.txt` | Python dependencies |

## Current limitations and issues

These notes describe code paths visible in the current project; external service availability and credentials have not been verified.

- `backend.py` connects to PostgreSQL while importing the module. The database must be reachable and `DB_URL` must be set before starting the app.
- The code imports `ChatGoogleGenerativeAI`, but `requirements.txt` currently lists `langchain-groq` and does not list `langchain-google-genai`. A clean install may therefore fail when importing `backend.py`.
- The weather agent fetches weather and forecast data, but the itinerary and final-answer prompts do not currently include those results.
- The forecast MCP tool assumes OpenWeather returns a `list`; API errors or an invalid key can cause it to fail.
- MCP connection errors are printed and then tool lookup continues with an empty tool list, which can lead to a later lookup or invocation error.
- The graph uses synchronous `asyncio.run` calls for MCP operations. This may cause event-loop conflicts in environments that already have a running loop, and calls block request handling while they run.
- The hotel and weather agents do not provide local fallbacks for MCP/API errors, so those failures may fail the complete request.
- Model output is parsed as Markdown and inserted into the page as HTML. Treat generated content as untrusted if the app is exposed to users.
- The page footer still names Groq although the active model integration in `backend.py` is Google Gemini.

## Notes

- The included `mcp_client_test.py` is an exploratory Tavily MCP script.
- The included `test.py` prints airport data using `airportsdata`; it is not an application test suite.
- The app uses external APIs and a database, so generated prices and recommendations should be verified before booking.
