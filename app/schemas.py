from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List, Dict, Any
from datetime import datetime


# ---------- 通用 ----------
class Msg(BaseModel):
    message: str


# ---------- 认证 ----------
class UserRegister(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=6)
    full_name: Optional[str] = ""
    phone: Optional[str] = ""


class UserLogin(BaseModel):
    username: str
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    username: Optional[str] = None


# ---------- 用户 ----------
class UserBase(BaseModel):
    username: str
    email: EmailStr
    full_name: Optional[str] = ""
    phone: Optional[str] = ""


class UserOut(UserBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class UserProfileUpdate(BaseModel):
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    phone: Optional[str] = None


# ---------- 区域 ----------
class DistrictOut(BaseModel):
    id: int
    code: str
    name_zh: str
    name_en: str
    region: str
    latitude: float
    longitude: float
    area_km2: float

    class Config:
        from_attributes = True


# ---------- 人口 ----------
class PopulationOut(BaseModel):
    id: int
    district_id: int
    total_population: int
    population_density: int
    age_0_14: float
    age_15_24: float
    age_25_44: float
    age_45_64: float
    age_65_plus: float
    working_population: float
    median_household_income: int
    avg_household_size: float

    class Config:
        from_attributes = True


# ---------- 租金统计 ----------
class RentStatOut(BaseModel):
    id: int
    district_id: int
    avg_rent_per_sqft: float
    avg_monthly_rent: float
    avg_shop_area: float
    min_rent_per_sqft: float
    max_rent_per_sqft: float

    class Config:
        from_attributes = True


# ---------- 商铺 ----------
class ShopBase(BaseModel):
    name: str
    address: str
    district_id: int
    latitude: float
    longitude: float
    area_sqft: float
    monthly_rent: float
    rent_per_sqft: float
    shop_type: str = "街铺"
    status: str = "available"


class ShopCreate(ShopBase):
    pass


class ShopOut(ShopBase):
    id: int
    district: Optional[DistrictOut] = None
    nearby_competitors: Optional[int] = 0

    class Config:
        from_attributes = True


# ---------- 竞争对手 ----------
class CompetitorOut(BaseModel):
    id: int
    name: str
    address: str
    district_id: int
    latitude: float
    longitude: float
    cuisine_type: str
    price_range: str

    class Config:
        from_attributes = True


# ---------- 周边设施 ----------
class FacilityOut(BaseModel):
    id: int
    name: str
    district_id: int
    latitude: float
    longitude: float
    facility_type: str

    class Config:
        from_attributes = True


class FacilityTypeOut(BaseModel):
    facility_type: str
    label: str
    color: str


# ---------- 选址项目 ----------
class ProjectBase(BaseModel):
    name: str
    cuisine_type: str
    target_district_id: Optional[int] = None
    monthly_rent_budget: float = Field(..., gt=0)
    shop_area_min: float = 200
    shop_area_max: float = 1500
    target_customer: Optional[str] = ""
    expected_daily_traffic: int = 100
    business_budget: Optional[float] = 0


class ProjectCreate(ProjectBase):
    pass


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    cuisine_type: Optional[str] = None
    target_district_id: Optional[int] = None
    monthly_rent_budget: Optional[float] = None
    shop_area_min: Optional[float] = None
    shop_area_max: Optional[float] = None
    target_customer: Optional[str] = None
    expected_daily_traffic: Optional[int] = None
    business_budget: Optional[float] = None
    status: Optional[str] = None


class ProjectOut(ProjectBase):
    id: int
    user_id: int
    status: str
    created_at: datetime
    target_district: Optional[DistrictOut] = None

    class Config:
        from_attributes = True


# ---------- 评分 ----------
class ScoreResultOut(BaseModel):
    id: int
    project_id: int
    shop_id: int
    total_score: float
    population_score: float
    traffic_score: float
    competition_score: float
    rent_score: float
    facility_score: float
    created_at: datetime
    shop: Optional[ShopOut] = None

    class Config:
        from_attributes = True


class ScoreBreakdown(BaseModel):
    dimension: str
    weight: float
    score: float
    max_score: float
    details: Dict[str, Any]


class ScoreExplain(BaseModel):
    total_score: float
    project_id: int
    shop_id: int
    shop_name: str
    breakdown: List[ScoreBreakdown]


class ScoreEvaluate(BaseModel):
    project_id: int
    shop_id: int
    weights: Optional[List[float]] = None


class ScoreBatchEvaluate(BaseModel):
    project_id: int
    shop_ids: List[int]
    weights: Optional[List[float]] = None


# ---------- 收藏 ----------
class FavoriteCreate(BaseModel):
    shop_id: int
    note: Optional[str] = ""


class FavoriteOut(BaseModel):
    id: int
    user_id: int
    shop_id: int
    note: str
    created_at: datetime
    shop: Optional[ShopOut] = None

    class Config:
        from_attributes = True


# ---------- 搜索历史 ----------
class SearchHistoryCreate(BaseModel):
    query: Optional[str] = ""
    filters: Optional[Dict[str, Any]] = {}


class SearchHistoryOut(BaseModel):
    id: int
    user_id: Optional[int]
    query: str
    filters: Optional[Dict[str, Any]]
    created_at: datetime

    class Config:
        from_attributes = True


# ---------- 地图搜索筛选 ----------
class ShopSearchParams(BaseModel):
    district_id: Optional[int] = None
    cuisine_type: Optional[str] = None
    rent_min: Optional[float] = None
    rent_max: Optional[float] = None
    area_min: Optional[float] = None
    area_max: Optional[float] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    radius: Optional[float] = 2000  # 米
    limit: int = 200


class BudgetCompare(BaseModel):
    district_id: int
    monthly_budget: float
    area_sqft: float


class NearbyQuery(BaseModel):
    lat: float
    lng: float
    radius: Optional[float] = 500
    facility_type: Optional[str] = None
