import math
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional

from app.database import get_db
from app.models import District, Facility
from app.schemas import FacilityOut, FacilityTypeOut, NearbyQuery

router = APIRouter(prefix="/api/facilities", tags=["Nearby Amenities"])


def haversine(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    R = 6371000
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


FACILITY_LABELS = {
    "mtr_station": "MTR Stations",
    "bus_stop": "Bus Stops",
    "school": "Schools",
    "office_building": "Office Buildings",
    "shopping_mall": "Shopping Malls",
    "residential": "Residential Buildings",
}

FACILITY_COLORS = {
    "mtr_station": "#16A34A",
    "bus_stop": "#16A34A",
    "school": "#EA580C",
    "office_building": "#EA580C",
    "shopping_mall": "#EA580C",
    "residential": "#EA580C",
}


@router.get("/types", response_model=List[FacilityTypeOut])
def facility_types():
    return [
        FacilityTypeOut(facility_type=k, label=v, color=FACILITY_COLORS[k])
        for k, v in FACILITY_LABELS.items()
    ]


@router.get("/district/{district_id}", response_model=List[FacilityOut])
def district_facilities(district_id: int, db: Session = Depends(get_db)):
    district = db.query(District).filter(District.id == district_id).first()
    if not district:
        raise HTTPException(status_code=404, detail="District not found.")
    return db.query(Facility).filter(Facility.district_id == district_id).all()


@router.get("/nearby")
def nearby_facilities(
    lat: float,
    lng: float,
    radius: float = 500,
    facility_type: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(Facility)
    if facility_type:
        query = query.filter(Facility.facility_type == facility_type)

    facilities = query.all()
    nearby = [f for f in facilities if haversine(lat, lng, f.latitude, f.longitude) <= radius]

    # 按Type汇总
    summary = {}
    for f in nearby:
        summary[f.facility_type] = summary.get(f.facility_type, 0) + 1

    return {
        "lat": lat,
        "lng": lng,
        "radius": radius,
        "total_count": len(nearby),
        "summary": summary,
        "facilities": [FacilityOut.model_validate(f).model_dump() for f in nearby],
    }
