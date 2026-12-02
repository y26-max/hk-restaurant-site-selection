import math
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from app.database import get_db
from app.scoring import competitor_candidates
from app.models import District, Shop, Competitor, Facility
from app.schemas import DistrictOut, ShopOut, CompetitorOut, FacilityOut

router = APIRouter(prefix="/api/search", tags=["Map Search"])


def haversine(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    R = 6371000  # 地球半径（米）
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


def nearby_competitors(db, lat, lng, radius):
    return [item for item in competitor_candidates(db, lat, lng, radius)
            if haversine(lat, lng, item.latitude, item.longitude) <= radius]


@router.get("/districts", response_model=List[DistrictOut])
def list_districts(db: Session = Depends(get_db)):
    return db.query(District).all()


@router.get("/shops", response_model=List[ShopOut])
def search_shops(
    district_id: Optional[int] = None,
    cuisine_type: Optional[str] = None,
    rent_min: Optional[float] = None,
    rent_max: Optional[float] = None,
    area_min: Optional[float] = None,
    area_max: Optional[float] = None,
    lat: Optional[float] = None,
    lng: Optional[float] = None,
    radius: float = 2000,
    status: Optional[str] = "available",
    limit: int = 200,
    db: Session = Depends(get_db),
):
    query = db.query(Shop)
    if district_id:
        query = query.filter(Shop.district_id == district_id)
    if status:
        query = query.filter(Shop.status == status)
    if rent_min is not None:
        query = query.filter(Shop.monthly_rent >= rent_min)
    if rent_max is not None:
        query = query.filter(Shop.monthly_rent <= rent_max)
    if area_min is not None:
        query = query.filter(Shop.area_sqft >= area_min)
    if area_max is not None:
        query = query.filter(Shop.area_sqft <= area_max)

    shops = query.limit(limit).all()

    # 按坐标半径筛选
    if lat is not None and lng is not None:
        shops = [s for s in shops if haversine(lat, lng, s.latitude, s.longitude) <= radius]

    # 补充附近Nearby Restaurants数量
    for s in shops:
        s.nearby_competitors = len(nearby_competitors(db, s.latitude, s.longitude, 500))

    return shops[:limit]


@router.get("/shops/{shop_id}", response_model=ShopOut)
def shop_detail(shop_id: int, db: Session = Depends(get_db)):
    shop = db.query(Shop).filter(Shop.id == shop_id).first()
    if not shop:
        raise HTTPException(status_code=404, detail="Premises not found.")
    shop.nearby_competitors = len(nearby_competitors(db, shop.latitude, shop.longitude, 500))
    return shop


@router.get("/shops/{shop_id}/nearby")
def shop_nearby(
    shop_id: int,
    radius: float = 500,
    db: Session = Depends(get_db),
):
    shop = db.query(Shop).filter(Shop.id == shop_id).first()
    if not shop:
        raise HTTPException(status_code=404, detail="Premises not found.")

    facilities = db.query(Facility).filter(
        Facility.district_id == shop.district_id
    ).all()

    nearby = nearby_competitors(db, shop.latitude, shop.longitude, radius)
    nearby_facilities = [f for f in facilities if haversine(
        shop.latitude, shop.longitude, f.latitude, f.longitude) <= radius]

    return {
        "shop_id": shop_id,
        "radius": radius,
        "competitors_count": len(nearby),
        "facilities_count": len(nearby_facilities),
        "competitors": [{"id": c.id, "name": c.name, "cuisine_type": c.cuisine_type,
                         "latitude": c.latitude, "longitude": c.longitude} for c in nearby],
        "facilities": [{"id": f.id, "name": f.name, "facility_type": f.facility_type,
                        "latitude": f.latitude, "longitude": f.longitude} for f in nearby_facilities],
    }


@router.get("/competitors", response_model=List[CompetitorOut])
def search_competitors(
    district_id: Optional[int] = None,
    cuisine_type: Optional[str] = None,
    lat: Optional[float] = None,
    lng: Optional[float] = None,
    radius: float = 2000,
    limit: int = 300,
    db: Session = Depends(get_db),
):
    if lat is not None and lng is not None:
        competitors = nearby_competitors(db, lat, lng, radius)
        competitors.sort(key=lambda item: haversine(lat, lng, item.latitude, item.longitude))
    else:
        query = db.query(Competitor).order_by(Competitor.id)
        if district_id:
            query = query.filter(Competitor.district_id == district_id)
        competitors = query.all()
    if cuisine_type:
        competitors = [item for item in competitors if cuisine_type in item.cuisine_type.split(";")]
    return competitors[:limit]


@router.get("/facilities", response_model=List[FacilityOut])
def search_facilities(
    district_id: Optional[int] = None,
    facility_type: Optional[str] = None,
    lat: Optional[float] = None,
    lng: Optional[float] = None,
    radius: float = 2000,
    limit: int = 300,
    db: Session = Depends(get_db),
):
    query = db.query(Facility)
    if district_id:
        query = query.filter(Facility.district_id == district_id)
    if facility_type:
        query = query.filter(Facility.facility_type == facility_type)

    facilities = query.limit(limit).all()
    if lat is not None and lng is not None:
        facilities = [f for f in facilities if haversine(lat, lng, f.latitude, f.longitude) <= radius]
    return facilities[:limit]
