"""
# Setup virtual environment instructions:

# Windows
   virtualenv .venv --python=python3.11
   ./.venv/Scripts/activate

# MacOS
   python3 -m venv .venv
   source .venv/bin/activate

# First Time
    python.exe -m pip install --upgrade pip
    pip install google-adk
    pip install geopy
    adk create planner-agent --model gemini-2.5-flash --api_key <api_key>

# Next Times
    lsof -ti:8001 | xargs kill -9 2>/dev/null; source .venv/bin/activate && adk web --port 8001

# Example Request
    I will stay 3 days at Recife, Brazil in November 22-23-24 and November 25 in Porto de Galinhas can you suggest me some activities?
"""

from geopy.geocoders import Nominatim

from google.adk.agents.llm_agent import Agent
from google.adk.models.google_llm import Gemini
from google.genai import types
from google.adk.tools.function_tool import FunctionTool

from .query_analyzer_agent import travel_query_date_location_analyzer_tool
from . import get_weather_data

# Build a retry config only if the google.genai.types is available
retry_config = types.HttpRetryOptions(
    attempts=5,  # Maximum retry attempts
    exp_base=7,  # Delay multiplier
    initial_delay=1,
    http_status_codes=[429, 500, 503, 504],  # Retry on these HTTP errors
)

def get_latitude_longitude_from_city(city_country_name: str) -> str:
    """
    Given a city and country name, return its latitude and longitude as a string "lat,lon".
    
    Args:
        city_country_name: City and country name, e.g., "Recife, Brazil"
    
    Returns:
        Latitude and longitude as string, e.g., "-8.0584933,-34.8848193"
        Returns "NOT_FOUND" if location cannot be geocoded
    """
    try:
        # Initialize Nominatim API with a user agent and timeout
        geolocator = Nominatim(user_agent="city_to_coords_app", timeout=10)

        # Geocode the city name with timeout protection
        location = geolocator.geocode(city_country_name)

        if location:
            lat = location.latitude
            lon = location.longitude
            return f"{lat:.7f},{lon:.7f}"
        else:
            # Return error message instead of default coords to help debug
            return f"NOT_FOUND: Could not geocode '{city_country_name}'. Please check spelling."
    except Exception as e:
        # Handle timeout or network errors gracefully
        return f"ERROR: Failed to geocode '{city_country_name}': {str(e)}"

# Create root_agent with travel planning instructions and wire MCP weather toolset
root_agent = Agent(
    name="agents",
    model=Gemini(model="gemini-2.5-flash", retry_options=retry_config, temperature=0),
    instruction="""You are a travel activity scheduler that MUST follow a strict multi-step workflow.

⚠️ CRITICAL: You MUST complete ALL 4 steps in order. Do NOT skip any step. Do NOT provide final answers until ALL steps are complete.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
STEP 1: ANALYZE THE QUERY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Action: Call analyze_query with the user's complete travel query
Purpose: Extract all destinations with locations and dates
Example result: 
  - Destination 1: Recife, Brazil on [2025-11-18, 2025-11-19, 2025-11-20]
  - Destination 2: Porto de Galinhas, Brazil on [2025-11-21]

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
STEP 2: GET COORDINATES FOR EACH LOCATION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Action: For EACH unique location from Step 1, call get_latitude_longitude_from_city
Required calls: One call PER unique location (count the locations from Step 1)
Example: 
  - get_latitude_longitude_from_city("Recife, Brazil")
  - get_latitude_longitude_from_city("Porto de Galinhas, Brazil")

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
STEP 3: GET TEMPERATURE FOR EACH DATE AT EACH LOCATION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Action: For EACH date at EACH location, call get_temperature
Required calls: Total number of dates across ALL destinations
Format: Extract city name from location, use YYYY-MM-DD format for dates
Example (4 total dates):
  - get_weather_data(city="Recife", date_utc="2025-11-17T20:00:00.000Z")
  - get_weather_data(city="Recife", date_utc="2025-11-18T20:00:00.000Z")
  - get_weather_data(city="Recife", date_utc="2025-11-20T20:00:00.000Z")
  - get_weather_data(city="Porto de Galinhas", date_utc="2025-11-21T20:00:00.000Z")

⚠️ MANDATORY: You MUST make get_weather_data calls equal to the total count of dates!

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
STEP 4: SUGGEST ACTIVITIES BASED ON ALL COLLECTED DATA
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Now that you have ALL the data (locations, coordinates, and temperatures), suggest activities:
  - Warm weather (>20°C): Beaches, hiking, outdoor markets, parks, sightseeing
  - Moderate (15-20°C): Flexible outdoor/indoor mix
  - Cold (<15°C): Museums, indoor attractions, cozy restaurants
  - Rainy: Indoor activities only

Format your response by destination and date, mentioning the temperature, precipitation for each day and split activities by AM, PM, Night like that:

London, United Kingdom
- November 18, 2025 (26.6°C, 0mm): 
	- AM: Explore the British Museum
	- PM: Walk along the Thames
	- Night: Visit Covent Garden for shopping and street performances

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🚫 FORBIDDEN ACTIONS:
- Skipping any tool calls
- Providing activity suggestions before getting ALL temperatures
- Using generic weather assumptions instead of actual get_temperature calls
- Answering based on partial data

✅ REQUIRED BEHAVIOR:
- Execute ALL steps in sequence
- Make the exact number of required tool calls
- Only provide final recommendations after ALL data is collected""",
    tools=[travel_query_date_location_analyzer_tool,
           FunctionTool(func=get_latitude_longitude_from_city),
           FunctionTool(func=get_weather_data.get_weather_data),
           FunctionTool(func=get_weather_data.get_timezone_offset),
           ],
)
