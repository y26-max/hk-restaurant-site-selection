from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional

from app.database import get_db
from app.models import District, RentStat, Shop
from app.schemas import RentStatOut, BudgetCompare

router = APIRouter(prefix="/api/rent", tags=["Rent Analysis"])


@router.get("/{district_id}", response_model=RentStatOut)
def get_rent_stat(district_id: int, db: Session = Depends(get_db)):
    stat = db.query(RentStat).filter(RentStat.district_id == district_id).first()
    if not stat:
        raise HTTPException(status_code=404, detail="Rent data not found.")
    return stat


@router.get("/compare/districts")
def compare_district_rent(db: Session = Depends(get_db)):
    rows = db.query(District, RentStat).outerjoin(
        RentStat, RentStat.district_id == District.id
    ).order_by(District.id).all()
    fields = (
        "avg_rent_per_sqft", "avg_monthly_rent", "avg_shop_area",
        "min_rent_per_sqft", "max_rent_per_sqft",
    )
    return [{
        "district_id": district.id,
        "name_zh": district.name_zh,
        **{field: getattr(stat, field, None) for field in fields},
    } for district, stat in rows]


@router.get("/compare/areas")
def compare_area_rent():
    # 来源：28hse_rent_by_area.xlsx
    # 建筑Area段、有效挂牌数、Average Monthly Asking Rent、每sq ft平均Monthly Rent
    area_stats = [
        ("≤300 sqft",      127,  14618.80, 74.44),
        ("301–500 sqft",    64,  30281.56, 74.41),
        ("501–800 sqft",   107,  38220.19, 56.24),
        ("801–1,200 sqft",  98,  51800.48, 51.40),
        (">1,200 sqft",    202, 127159.94, 41.79),
    ]

    return [
        {
            "range": label,
            "count": count,
            "avg_monthly_rent": monthly_rent,
            "avg_rent_per_sqft": rent_per_sqft,
        }
        for label, count, monthly_rent, rent_per_sqft in area_stats
    ]


@router.post("/budget-compare")
def budget_compare(payload: BudgetCompare, db: Session = Depends(get_db)):
    district = db.query(District).filter(District.id == payload.district_id).first()
    if not district:
        raise HTTPException(status_code=404, detail="District not found.")

    stat = district.rent_stats
    if stat is None:
        raise HTTPException(status_code=404, detail="No rent samples are available for this district.")
    market_rent = stat.avg_rent_per_sqft * payload.area_sqft
    budget_psf = payload.monthly_budget / payload.area_sqft

    return {
        "district_id": district.id,
        "district_name": district.name_zh,
        "monthly_budget": payload.monthly_budget,
        "area_sqft": payload.area_sqft,
        "budget_per_sqft": round(budget_psf, 2),
        "market_avg_monthly_rent": round(market_rent, 2),
        "market_avg_per_sqft": round(stat.avg_rent_per_sqft, 2),
        "min_per_sqft": round(stat.min_rent_per_sqft, 2),
        "max_per_sqft": round(stat.max_rent_per_sqft, 2),
        "budget_sufficient": payload.monthly_budget >= market_rent,
        "difference": round(payload.monthly_budget - market_rent, 2),
    }


@router.get("/map/distribution")
def rent_map_distribution(db: Session = Depends(get_db)):
    stats = db.query(RentStat).all()
    return [{
        "district_id": s.district_id,
        "name": s.district.name_zh,
        "lat": s.district.latitude,
        "lng": s.district.longitude,
        "avg_rent_per_sqft": s.avg_rent_per_sqft,
        "avg_monthly_rent": s.avg_monthly_rent,
    } for s in stats]
