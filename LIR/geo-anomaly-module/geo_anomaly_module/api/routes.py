from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import requests
from src.services.anomaly_service import detect_anomaly
from src.services.map_service import get_map_image

router = APIRouter()


class DriverInput(BaseModel):
    lat: float
    lng: float
    speed: float
    bearing: Optional[float] = 0
    ride_id: Optional[str] = None
    driver_id: Optional[str] = None
    route: Optional[List[List[float]]] = []


class MapRequest(BaseModel):
    lat: float
    lng: float
    zoom: int = 15
    markers: Optional[List[dict]] = None


@router.get("/")
def home():
    return {"message": "Geo Anomaly Detection API Running 🚀"}


@router.post("/detect-anomaly")
def detect(data: DriverInput):
    try:
        return detect_anomaly(data.model_dump(), data.route)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/get-map")
def get_map(payload: MapRequest):
    result = get_map_image(
        lat=payload.lat,
        lng=payload.lng,
        zoom=payload.zoom,
        markers=payload.markers
    )

    if result["status"] == "fallback":
        # Return fallback response without raising exception
        return result
    else:
        return result