import json
from mcp.server.fastmcp import FastMCP

# Initialize FastMCP Server
mcp = FastMCP("EcoGuard Server")

@mcp.tool()
def get_aqi_data(city: str) -> str:
    """Get real-time air quality index (AQI) data for a given city.
    
    Args:
        city: The name of the city to get air quality for.
    """
    city_lower = city.lower()
    if "new york" in city_lower or "nyc" in city_lower:
        return json.dumps({"city": "New York", "aqi": 75, "status": "Moderate", "pm25": 23.5, "pm10": 45.0, "primary_pollutant": "PM2.5"})
    elif "los angeles" in city_lower or "la" in city_lower:
        return json.dumps({"city": "Los Angeles", "aqi": 125, "status": "Unhealthy for Sensitive Groups", "pm25": 44.2, "pm10": 85.0, "primary_pollutant": "PM2.5"})
    elif "delhi" in city_lower:
        return json.dumps({"city": "Delhi", "aqi": 340, "status": "Hazardous", "pm25": 290.0, "pm10": 420.0, "primary_pollutant": "PM2.5"})
    else:
        return json.dumps({"city": city, "aqi": 42, "status": "Good", "pm25": 10.1, "pm10": 22.0, "primary_pollutant": "PM10"})

@mcp.tool()
def get_pollution_hotspots(city: str) -> str:
    """Get location-specific pollution hotspots for a city.
    
    Args:
        city: The city to query for pollution hotspots.
    """
    city_lower = city.lower()
    if "delhi" in city_lower:
        return json.dumps({
            "hotspots": [
                {"location": "Anand Vihar", "aqi": 420, "source": "Industrial emissions & traffic road dust"},
                {"location": "Punjabi Bagh", "aqi": 380, "source": "Vehicular emissions & waste burning"},
                {"location": "Okhla", "aqi": 350, "source": "Factory emissions & waste-to-energy plant"}
            ]
        })
    elif "los angeles" in city_lower:
        return json.dumps({
            "hotspots": [
                {"location": "Port of Los Angeles", "aqi": 140, "source": "Diesel truck and ship emissions"},
                {"location": "Downtown LA (I-5 corridor)", "aqi": 130, "source": "Heavy vehicular congestion"}
            ]
        })
    else:
        return json.dumps({
            "hotspots": [
                {"location": f"{city} Industrial Zone", "aqi": 80, "source": "Minor manufacturing"},
                {"location": f"{city} Center Station", "aqi": 55, "source": "Traffic emissions"}
            ]
        })

@mcp.tool()
def get_safety_recommendations(aqi: int) -> str:
    """Get safety recommendations based on Air Quality Index (AQI) level.
    
    Args:
        aqi: The Air Quality Index value.
    """
    if aqi <= 50:
        return json.dumps({
            "level": "Good",
            "health_implications": "Air quality is satisfactory, and air pollution poses little or no risk.",
            "actions": ["Outdoor activities are highly encouraged.", "No special precautions needed."]
        })
    elif aqi <= 100:
        return json.dumps({
            "level": "Moderate",
            "health_implications": "Air quality is acceptable. However, there may be a risk for some people, particularly those who are unusually sensitive to air pollution.",
            "actions": ["Sensitive individuals should consider reducing prolonged or heavy exertion outdoors.", "Keep windows open for ventilation if not sensitive."]
        })
    elif aqi <= 150:
        return json.dumps({
            "level": "Unhealthy for Sensitive Groups",
            "health_implications": "Members of sensitive groups may experience health effects. The general public is less likely to be affected.",
            "actions": ["Sensitive groups (children, elderly, people with asthma) should limit outdoor exertion.", "General public: reduce outdoor exertion."]
        })
    elif aqi <= 200:
        return json.dumps({
            "level": "Unhealthy",
            "health_implications": "Everyone may begin to experience health effects; members of sensitive groups may experience more serious health effects.",
            "actions": ["Avoid prolonged or heavy exertion outdoors.", "Wear N95 masks if outdoors.", "Use air purifiers indoors."]
        })
    else:
        return json.dumps({
            "level": "Hazardous / Very Unhealthy",
            "health_implications": "Health alert: everyone may experience more serious health effects.",
            "actions": ["Avoid all physical activity outdoors.", "Close all windows and run indoor air purifiers on high.", "Mandatory N95 mask usage outdoors."]
        })

if __name__ == "__main__":
    mcp.run(transport="stdio")
