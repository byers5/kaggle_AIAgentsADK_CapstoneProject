import os
import requests
import json
import pytz
from datetime import datetime, timedelta
from requests.auth import HTTPBasicAuth
from timezonefinder import TimezoneFinder

# python planner_agent/get_weather_data.py
import dotenv
dotenv.load_dotenv()

# Credentials for the Meteomatics API
METEOMATICS_API_URL = os.getenv("METEOMATICS_API_URL")
METEOMATICS_API_USERNAME = os.getenv("METEOMATICS_API_USERNAME")
METEOMATICS_API_PASSWORD = os.getenv("METEOMATICS_API_PASSWORD")

def get_weather_data(dateutc: str, location: str) -> dict:
    """
    Calls the Meteomatics API using HTTP Basic Authentication.
    """
    try:
        # 📞 Make the GET request with the authentication credentials
        response = requests.get(
            METEOMATICS_API_URL.format(dateutc=dateutc, location=location),
            auth=HTTPBasicAuth(METEOMATICS_API_USERNAME, METEOMATICS_API_PASSWORD)
        )

        # 🚨 Check if the request was successful (status code 200)
        response.raise_for_status()

        # 📄 Parse the JSON response
        data = response.json()
        print(data)
        return simplify_weather_json(data)

    except requests.exceptions.HTTPError as errh:
        print(f"HTTP Error: {errh}")
        # Print the response content for more detail on why it failed
        if response.content:
            print(f"Response content: {response.text}")
        return None
    except requests.exceptions.ConnectionError as errc:
        print(f"Error Connecting: {errc}")
        return None
    except requests.exceptions.Timeout as errt:
        print(f"Timeout Error: {errt}")
        return None
    except requests.exceptions.RequestException as err:
        print(f"An unexpected error occurred: {err}")
        return None

def get_timezone_offset(location: str) -> int:
    """
    Returns the current UTC/GMT offset (e.g., -4, 2) for the given coordinates.
    """
    latitude = location.split(",")[0]
    longitude = location.split(",")[1]
    # 1. Get the IANA Timezone ID (e.g., 'America/Toronto')
    tf = TimezoneFinder()
    timezone_id = tf.timezone_at(lng=longitude, lat=latitude)
    
    if not timezone_id:
        return "Timezone not found for these coordinates."

    # 2. Get the timezone object
    try:
        tz = pytz.timezone(timezone_id)
    except pytz.exceptions.UnknownTimeZoneError:
        return f"Unknown Timezone ID: {timezone_id}"
    
    # 3. Create an 'aware' datetime object for the *current* time in that zone
    now_aware = datetime.now(tz)
    
    # 4. Calculate the UTC offset (a timedelta object)
    utc_offset: timedelta = now_aware.utcoffset()
    
    # 5. Convert timedelta to hours and format the string
    total_seconds = utc_offset.total_seconds()
    
    # Convert seconds to hours
    hours = int(total_seconds // 3600)
    
    # Determine the sign
    sign = "+" if hours >= 0 else "-"
    
    # Format the final string
    # We use |hours| for the absolute value
    return hours

def simplify_weather_json(api_response: dict) -> dict:
    """
    Takes a verbose weather API response and flattens the data points
    into a simpler, more concise JSON structure.

    It extracts the parameter name and its corresponding value, applying
    specific renamings for temperature and precipitation data.
    
    Args:
        api_response: The dictionary loaded from the verbose API JSON output.

    Returns:
        A dictionary containing the simplified, flattened data.
    """
    # 1. Initialize the result with top-level metadata
    simplified_data = {
        "version": api_response.get("version"),
        "status": api_response.get("status")
    }

    # 2. Define custom key mapping based on the user's request (t_2m:C -> temperature:celcius, etc.)
    KEY_MAPPING = {
        "t_2m:C": "temperature:celcius",
        "precip_24h:mm": "precip:mm",
        # Parameters not in this map (like 'sunrise:sql', 'sunset:sql') will use their original key.
    }

    # 3. Iterate through the 'data' array and extract the relevant value
    if "data" in api_response and isinstance(api_response["data"], list):
        for item in api_response["data"]:
            parameter = item.get("parameter")
            value = None

            # Attempt to safely navigate the deep nested structure: coordinates[0]['dates'][0]['value']
            try:
                # Assumes the structure coordinates -> dates -> value is present and non-empty,
                # which the user guarantees ("lat", "lon" are always the same for a call)
                value = item["coordinates"][0]["dates"][0]["value"]
            except (IndexError, TypeError, KeyError) as e:
                # Fallback for unexpected or missing nested data
                print(f"Warning: Could not extract value for parameter '{parameter}'. Error: {e}")
                continue

            # 4. Determine the output key and add the pair to the simplified dictionary
            if parameter:
                # Use the custom mapped key, or the original parameter name if no mapping exists
                output_key = KEY_MAPPING.get(parameter, parameter)
                simplified_data[output_key] = value

    return simplified_data

# --- Main execution ---
weather_data = get_weather_data("2025-11-22T20:50:00.000Z", "-8.0584933,-34.8848193")
offset = get_timezone_offset("-8.0584933,-34.8848193")

if weather_data:
    print("✅ Successfully retrieved weather data:")
    # 💡 Use json.dumps for pretty printing the output
    print(json.dumps(weather_data, indent=4))
    print("*****")
    print(f"Current GMT/UTC Offset: {str(offset)} hours")