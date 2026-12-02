from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.models import District, Population
from app.schemas import PopulationOut, DistrictOut

router = APIRouter(prefix="/api/population", tags=["Population Data"])


@router.get("/districts", response_model=List[DistrictOut])
def list_districts(db: Session = Depends(get_db)):
    return db.query(District).all()


@router.get("/{district_id}", response_model=PopulationOut)
def get_population(district_id: int, db: Session = Depends(get_db)):
    pop = db.query(Population).filter(Population.district_id == district_id).first()
    if not pop:
        raise HTTPException(status_code=404, detail="Population data not found.")
    return pop


@router.get("/compare/districts")
def compare_population(db: Session = Depends(get_db)):
    districts = db.query(District).all()
    result = []
    for d in districts:
        pop = d.population
        if pop:
            result.append({
                "district_id": d.id,
                "name_zh": d.name_zh,
                "name_en": d.name_en,
                "total_population": pop.total_population,
                "population_density": pop.population_density,
                "working_population": pop.working_population,
                "median_household_income": pop.median_household_income,
            })
    return sorted(result, key=lambda x: x["total_population"], reverse=True)


@router.get("/compare/age-distribution")
def age_distribution(db: Session = Depends(get_db)):
    districts = db.query(District).all()
    return [{
        "district_id": d.id,
        "name_zh": d.name_zh,
        "age_0_14": d.population.age_0_14,
        "age_15_24": d.population.age_15_24,
        "age_25_44": d.population.age_25_44,
        "age_45_64": d.population.age_45_64,
        "age_65_plus": d.population.age_65_plus,
    } for d in districts if d.population]


@router.get("/density/map")
def density_map(db: Session = Depends(get_db)):
    districts = db.query(District).all()
    return [{
        "district_id": d.id,
        "name": d.name_zh,
        "lat": d.latitude,
        "lng": d.longitude,
        "density": d.population.population_density if d.population else 0,
        "total": d.population.total_population if d.population else 0,
    } for d in districts]
