import requests
from src.config.config import (
    GOOGLE_MAPS_API_KEY,
    OSRM_BASE_URL
)
from src.utils.logger import logger

# ================= GOOGLE MAP =================
def get_google_route(origin, destination):
    if not GOOGLE_MAPS_API_KEY:
        logger.error("Google Maps API key not configured")
        return None

    url = "https://maps.googleapis.com/maps/api/directions/json"
    params = {
        "origin": f"{origin[0]},{origin[1]}",
        "destination": f"{destination[0]},{destination[1]}",
        "key": GOOGLE_MAPS_API_KEY,
    }

    try:
        res = requests.get(url, params=params, timeout=10)
        res.raise_for_status()
        data = res.json()
        routes = data.get("routes", [])

        if routes and len(routes) > 0:
            return routes[0].get("overview_polyline", {}).get("points")

        return None

    except requests.exceptions.HTTPError as e:
        status_code = e.response.status_code if e.response is not None else None
        if status_code in [401, 403]:
            logger.error("Google Maps authentication failed: %s", e)
        else:
            logger.error("Google Maps HTTP error: %s", e)
        return None

    except requests.exceptions.RequestException as e:
        logger.error("Google Maps request failed: %s", e)
        return None

    except Exception as e:
        logger.error("Unexpected error in get_google_route: %s", e)
        return None


# ================= OSRM FALLBACK =================
def get_osrm_route(origin, destination):
    if not OSRM_BASE_URL:
        logger.error("OSRM base URL not configured")
        return None

    url = f"{OSRM_BASE_URL}/route/v1/driving/{origin[1]},{origin[0]};{destination[1]},{destination[0]}"

    try:
        res = requests.get(url, timeout=10)
        res.raise_for_status()
        data = res.json()

        routes = data.get("routes", [])
        if routes and len(routes) > 0:
            return routes[0].get("geometry")

        return None

    except requests.exceptions.RequestException as e:
        logger.error("OSRM request failed: %s", e)
        return None

    except Exception as e:
        logger.error("Unexpected error in get_osrm_route: %s", e)
        return None


# ================= MAIN ROUTE =================
def get_route(origin, destination):
    # Try Google first
    route = get_google_route(origin, destination)

    if route:
        return route

    # Fallback to OSRM
    return get_osrm_route(origin, destination)


# ================= STATIC MAP =================
def get_map_image(lat: float, lng: float, zoom: int = 15, markers: list = None):
    """
    Fetch map image from Google Static Maps API with graceful error handling.
    Returns fallback response if API key is invalid, service unavailable or blocked.
    """
    if not GOOGLE_MAPS_API_KEY:
        logger.error("Google Maps API key not configured")
        return {
            "status": "fallback",
            "message": "Map service unavailable - API key not configured",
            "coordinates": {"lat": lat, "lng": lng}
        }

    base_url = "https://maps.googleapis.com/maps/api/staticmap"
    params = {
        "center": f"{lat},{lng}",
        "zoom": zoom,
        "size": "400x400",
        "key": GOOGLE_MAPS_API_KEY,
    }

    if markers:
        marker_strings = []
        for marker in markers:
            m_lat = marker.get("lat")
            m_lng = marker.get("lng")
            if m_lat is None or m_lng is None:
                continue
            color = marker.get("color", "red")
            label = marker.get("label", "")
            marker_str = f"color:{color}"
            if label:
                marker_str += f"|label:{label}"
            marker_str += f"|{m_lat},{m_lng}"
            marker_strings.append(marker_str)

        if marker_strings:
            params["markers"] = marker_strings

    try:
        response = requests.get(base_url, params=params, timeout=10)
        response.raise_for_status()

        return {
            "status": "success",
            "message": "Map fetched",
            "map_url": response.url,
            "image_data": response.content,
            "coordinates": {"lat": lat, "lng": lng}
        }

    except requests.exceptions.HTTPError as e:
        status_code = e.response.status_code if e.response is not None else None
        if status_code in [401, 403]:
            logger.error("Map service unavailable - Invalid API key: %s", e)
            return {
                "status": "fallback",
                "message": "Map service unavailable - Invalid API key",
                "coordinates": {"lat": lat, "lng": lng}
            }

        logger.error("Map API HTTP error %s: %s", status_code, e)
        return {
            "status": "fallback",
            "message": "Map service unavailable",
            "coordinates": {"lat": lat, "lng": lng}
        }

    except requests.exceptions.RequestException as e:
        logger.error("Map service request exception: %s", e)
        return {
            "status": "fallback",
            "message": "Map service unavailable",
            "coordinates": {"lat": lat, "lng": lng}
        }

    except Exception as e:
        logger.error("Unexpected map service error: %s", e)
        return {
            "status": "fallback",
            "message": "Map service unavailable",
            "coordinates": {"lat": lat, "lng": lng}
        }