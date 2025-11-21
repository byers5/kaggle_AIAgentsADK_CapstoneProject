# Travel Activity Planner Agent

An intelligent AI-powered travel planning assistant that analyzes travel queries, retrieves real-time weather data, and suggests personalized activities based on destination, dates, and weather conditions.

## 🎯 Overview

This project is a multi-agent system built with **Google ADK (Agent Development Kit)** that helps users plan their travel activities by:
- Analyzing natural language travel queries
- Extracting destinations, dates, and trip details
- Fetching geocoding data (latitude/longitude)
- Retrieving real-time weather forecasts
- Suggesting location-appropriate activities based on weather conditions

## 🏗️ Application Architecture

### System Components

```
┌─────────────────────────────────────────────────────────────┐
│                        User Query                           │
│   "I will stay 3 days at Recife, Brazil in November        │
│    22-23-24 and November 25 in Porto de Galinhas"          │
└──────────────────┬──────────────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────────────┐
│                    Root Agent (agent.py)                    │
│  - Orchestrates the entire workflow                         │
│  - Uses Gemini 2.5 Flash model                             │
│  - Follows strict 4-step execution process                  │
└──────────────────┬──────────────────────────────────────────┘
                   │
         ┌─────────┴─────────┬──────────────┬────────────────┐
         ▼                   ▼              ▼                ▼
    ┌────────┐      ┌────────────┐   ┌───────────┐   ┌──────────┐
    │ Step 1 │      │  Step 2    │   │  Step 3   │   │  Step 4  │
    │Analyze │      │  Geocode   │   │  Weather  │   │ Suggest  │
    │ Query  │      │ Locations  │   │   Data    │   │Activities│
    └────────┘      └────────────┘   └───────────┘   └──────────┘
         │                 │               │               │
         ▼                 ▼               ▼               ▼
┌─────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────┐
│Query        │  │Geopy/        │  │Meteomatics   │  │LLM-based │
│Analyzer     │  │Nominatim     │  │Weather API   │  │Activity  │
│Agent        │  │Geocoder      │  │              │  │Planner   │
└─────────────┘  └──────────────┘  └──────────────┘  └──────────┘
```

### Workflow Steps

#### Step 1: Query Analysis
- **Tool**: `query_analyzer_agent.py`
- **Function**: `analyze_query()`
- **Purpose**: Parses natural language input using Gemini LLM to extract:
  - Destinations (city, country)
  - Dates (ISO 8601 format)
  - Trip duration
  - Activity type (optional)

#### Step 2: Geocoding
- **Tool**: `agent.py`
- **Function**: `get_latitude_longitude_from_city()`
- **API**: Geopy Nominatim
- **Purpose**: Converts city/country names to geographic coordinates

#### Step 3: Weather Data Retrieval
- **Tool**: `get_weather_data.py`
- **Function**: `get_weather_data()`
- **API**: Meteomatics Weather API
- **Purpose**: Fetches real-time weather forecast including:
  - Temperature (Celsius)
  - Precipitation (mm)
  - Sunrise/sunset times

#### Step 4: Activity Suggestions
- **Tool**: Root Agent LLM
- **Purpose**: Generates personalized activity recommendations based on:
  - **Warm weather (>20°C)**: Beaches, hiking, outdoor markets, parks
  - **Moderate (15-20°C)**: Flexible outdoor/indoor mix
  - **Cold (<15°C)**: Museums, indoor attractions, restaurants
  - **Rainy**: Indoor activities only

### File Structure

```
planner_agent/
│
├── __init__.py                    # Package initializer
├── agent.py                       # Main orchestration agent
├── query_analyzer_agent.py        # Query parsing and extraction
├── get_weather_data.py            # Weather API integration
├── date_extractor.py              # Date parsing utilities
└── __pycache__/                   # Python bytecode cache
```

## 🛠️ Requirements

### Python Dependencies

Install all dependencies from `requirements.txt`:

```bash
pip install -r requirements.txt
```

### Key Libraries

- **google-adk**: Google Agent Development Kit
- **google-genai**: Gemini LLM API client
- **geopy**: Geocoding services (Nominatim)
- **requests**: HTTP client for API calls
- **python-dotenv**: Environment variable management
- **pytz**: Timezone handling
- **timezonefinder**: Geographic timezone lookup

### Environment Variables

Create a `.env` file in the `planner_agent/` directory:

```bash
# Meteomatics Weather API Credentials
METEOMATICS_API_URL=https://api.meteomatics.com/{dateutc}/t_2m:C,precip_24h:mm,sunrise:sql,sunset:sql/{location}/json?model=mix
METEOMATICS_API_USERNAME=your_username
METEOMATICS_API_PASSWORD=your_password

# Google Gemini API Configuration
GOOGLE_GENAI_API_KEY=your_api_key

# Optional: Vertex AI Configuration
GOOGLE_GENAI_USE_VERTEXAI=0
GOOGLE_CLOUD_PROJECT_ID=your_project_id
GOOGLE_CLOUD_LOCATION=us-central1
```

## 🚀 Setup and Installation

### 1. Virtual Environment Setup

**macOS/Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows:**
```bash
virtualenv .venv --python=python3.11
.\.venv\Scripts\activate
```

### 2. Install Dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install google-adk geopy python-dotenv
```

### 3. Configure Environment Variables

Create the `.env` file with your API credentials (see Environment Variables section above).

### 4. Run the Application

```bash
# Kill any existing process on port 8001 and start the agent web server
lsof -ti:8001 | xargs kill -9 2>/dev/null; source .venv/bin/activate && adk web --port 8001
```

The application will be accessible at `http://localhost:8001`

## 📖 Usage Example

### Input Query:
```
I will stay 3 days at Recife, Brazil in November 22-23-24 
and November 25 in Porto de Galinhas can you suggest me some activities?
```

### Expected Output:

```
Recife, Brazil
- November 22, 2025 (26.4°C, 0mm):
  - AM: Visit Boa Viagem Beach for morning swim
  - PM: Explore Recife Antigo historic district
  - Night: Enjoy seafood dinner at Marco Zero

- November 23, 2025 (27.1°C, 0.2mm):
  - AM: Take a boat tour through the mangroves
  - PM: Visit the Instituto Ricardo Brennand
  - Night: Experience local nightlife in Pina

- November 24, 2025 (26.8°C, 0mm):
  - AM: Snorkeling at natural pools
  - PM: Shopping at Recife Shopping Mall
  - Night: Watch sunset at Boa Viagem promenade

Porto de Galinhas, Brazil
- November 25, 2025 (25.9°C, 1.2mm):
  - AM: Visit the famous natural pools at low tide
  - PM: Buggy ride along the coast
  - Night: Relax at beachfront restaurant
```

## 🔧 Technical Details

### Agent Configuration

- **Model**: Gemini 2.5 Flash
- **Temperature**: 0 (deterministic responses)
- **Retry Logic**: Up to 5 attempts with exponential backoff
- **HTTP Status Codes**: Handles 429, 500, 503, 504 errors

### API Integration

**Meteomatics Weather API:**
- Authentication: HTTP Basic Auth
- Parameters: Temperature (Celsius), Precipitation (mm), Sunrise/Sunset
- Format: JSON response with nested structure

**Geocoding:**
- Service: OpenStreetMap Nominatim
- User Agent: Required for API compliance
- Timeout: 10 seconds

### Error Handling

- Graceful degradation for API failures
- Detailed error messages for debugging
- Timezone offset calculation with fallback handling

## 🧪 Testing

Run the weather data module directly:

```bash
python planner_agent/get_weather_data.py
```

This will test the Meteomatics API connection and display weather data for Recife, Brazil.

## 🐛 Troubleshooting

### Common Issues:

1. **Module Import Errors:**
   - Ensure virtual environment is activated
   - Verify all dependencies are installed: `pip list`

2. **API Authentication Failures:**
   - Check `.env` file exists in correct location
   - Verify API credentials are valid
   - Confirm environment variables are loaded

3. **Port Already in Use:**
   ```bash
   lsof -ti:8001 | xargs kill -9
   ```

4. **Geocoding Errors:**
   - Verify location names are spelled correctly
   - Check internet connection
   - Ensure Nominatim service is accessible

## 📝 License

This project is created for educational purposes as part of a Kaggle Capstone Project.

## 👥 Contributing

This is a personal capstone project. For questions or suggestions, please contact the repository owner.

## 🔗 Resources

- [Google ADK Documentation](https://developers.google.com/adk)
- [Gemini API Reference](https://ai.google.dev/docs)
- [Meteomatics Weather API](https://www.meteomatics.com/en/api/)
- [Geopy Documentation](https://geopy.readthedocs.io/)
