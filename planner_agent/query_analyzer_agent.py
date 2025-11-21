"""
Query Analyzer Tool
Direct LLM-based function to extract dates, locations, and other travel details.
"""

from google.genai import Client
from google.adk.tools.function_tool import FunctionTool
from datetime import datetime, timezone
import json
import os


def analyze_query(query: str) -> str:
    """Analyze a travel query and extract structured information."""
    current_year = datetime.now(timezone.utc).year
    
    prompt = f"""You are a travel query analyzer. Extract structured information from this travel query.

Current date: {datetime.now(timezone.utc).strftime('%Y-%m-%d')}
Current year: {current_year}

Extract the following information and return it as valid JSON:

1. **destinations**: Array of destination objects, where each object contains:
   - **location**: Full location with city and country (e.g., "Recife, Brazil")
   - **dates**: Array of dates in ISO 8601 UTC format (YYYY-MM-DDTHH:MM:SSZ)
   - **duration_days**: Number of days at this location (count of dates)

2. **activity_type**: Type of trip (vacation, business, weekend, etc.) or null

RULES:
- If year not mentioned, use {current_year}
- Use 00:00:00 for time
- Append 'Z' for UTC timezone
- If a location doesn't have a country, use the previous location's country
- Match dates to their corresponding locations
- Use proper capitalization

EXAMPLES:

Input: "I will stay 3 days at Recife, Brazil in November 18-19-20 and November 21 in Porto de Galinhas"
Output:
{{
  "destinations": [
    {{
      "location": "Recife, Brazil",
      "dates": ["2025-11-18T00:00:00Z", "2025-11-19T00:00:00Z", "2025-11-20T00:00:00Z"],
      "duration_days": 3
    }},
    {{
      "location": "Porto de Galinhas, Brazil",
      "dates": ["2025-11-21T00:00:00Z"],
      "duration_days": 1
    }}
  ],
  "activity_type": null
}}

Input: "Tokyo from March 5-8, then Kyoto March 9-11"
Output:
{{
  "destinations": [
    {{
      "location": "Tokyo, Japan",
      "dates": ["2025-03-05T00:00:00Z", "2025-03-06T00:00:00Z", "2025-03-07T00:00:00Z", "2025-03-08T00:00:00Z"],
      "duration_days": 4
    }},
    {{
      "location": "Kyoto, Japan",
      "dates": ["2025-03-09T00:00:00Z", "2025-03-10T00:00:00Z", "2025-03-11T00:00:00Z"],
      "duration_days": 3
    }}
  ],
  "activity_type": null
}}

Now analyze this query:
Query: "{query}"

Return ONLY the JSON object, nothing else:"""
    
    try:
        # Check if using Vertex AI or API key
        use_vertexai = os.environ.get('GOOGLE_GENAI_USE_VERTEXAI') == '1'
        
        if use_vertexai:
            # Use Vertex AI configuration
            project_id = os.environ.get('GOOGLE_CLOUD_PROJECT_ID')
            location = os.environ.get('GOOGLE_CLOUD_LOCATION', 'us-central1')
            
            if not project_id:
                return json.dumps({
                    'destinations': [],
                    'activity_type': None,
                    'error': 'GOOGLE_CLOUD_PROJECT_ID not set for Vertex AI'
                }, indent=2)
            
            client = Client(
                vertexai=True,
                project=project_id,
                location=location
            )
        else:
            # Use API key configuration
            api_key = (
                os.environ.get('GOOGLE_GENAI_API_KEY') or 
                os.environ.get('GEMINI_API_KEY') or
                os.environ.get('GOOGLE_API_KEY') or
                os.environ.get('API_KEY')
            )
            
            if not api_key:
                return json.dumps({
                    'destinations': [],
                    'activity_type': None,
                    'error': 'No API key found. Please set GOOGLE_GENAI_API_KEY or GOOGLE_API_KEY'
                }, indent=2)
            
            client = Client(api_key=api_key)
        
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt
        )
        
        json_str = response.text.strip()
        if json_str.startswith('```json'):
            json_str = json_str.split('```json')[1].split('```')[0].strip()
        elif json_str.startswith('```'):
            json_str = json_str.split('```')[1].split('```')[0].strip()
        
        parsed = json.loads(json_str)
        return json.dumps(parsed, indent=2)
        
    except Exception as e:
        # Return detailed error information
        import traceback
        error_details = {
            'destinations': [],
            'activity_type': None,
            'error': str(e),
            'error_type': type(e).__name__,
            'traceback': traceback.format_exc()
        }
        return json.dumps(error_details, indent=2)


travel_query_date_location_analyzer_tool = FunctionTool(analyze_query)
