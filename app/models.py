from sqlalchemy import Column, Integer, String, Float, Text, DateTime, ForeignKey, JSON, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100))
    phone = Column(String(20))
    created_at = Column(DateTime, default=datetime.utcnow)

    projects = relationship("Project", back_populates="user", cascade="all, delete-orphan")
    favorites = relationship("Favorite", back_populates="user", cascade="all, delete-orphan")
    search_history = relationship("SearchHistory", back_populates="user", cascade="all, delete-orphan")


class District(Base):
    __tablename__ = "districts"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(20), unique=True, nullable=False)
    name_zh = Column(String(50), nullable=False)
    name_en = Column(String(100), nullable=False)
    region = Column(String(20), nullable=False)  # 港岛 / 九龙 / 新界
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    area_km2 = Column(Float, nullable=False)

    shops = relationship("Shop", back_populates="district")
    competitors = relationship("Competitor", back_populates="district")
    facilities = relationship("Facility", back_populates="district")
    population = relationship("Population", back_populates="district", uselist=False)
    rent_stats = relationship("RentStat", back_populates="district", uselist=False)
    projects = relationship("Project", back_populates="target_district")


class Population(Base):
    __tablename__ = "populations"

    id = Column(Integer, primary_key=True, index=True)
    district_id = Column(Integer, ForeignKey("districts.id"), nullable=False, unique=True)
    total_population = Column(Integer, nullable=False)
    population_density = Column(Integer, nullable=False)
    age_0_14 = Column(Float, nullable=False)
    age_15_24 = Column(Float, nullable=False)
    age_25_44 = Column(Float, nullable=False)
    age_45_64 = Column(Float, nullable=False)
    age_65_plus = Column(Float, nullable=False)
    working_population = Column(Float, nullable=False)
    median_household_income = Column(Integer, nullable=False)
    avg_household_size = Column(Float, nullable=False)

    district = relationship("District", back_populates="population")


class RentStat(Base):
    __tablename__ = "rent_stats"

    id = Column(Integer, primary_key=True, index=True)
    district_id = Column(Integer, ForeignKey("districts.id"), nullable=False, unique=True)
    avg_rent_per_sqft = Column(Float, nullable=False)
    avg_monthly_rent = Column(Float, nullable=False)
    avg_shop_area = Column(Float, nullable=False)
    min_rent_per_sqft = Column(Float, nullable=False)
    max_rent_per_sqft = Column(Float, nullable=False)

    district = relationship("District", back_populates="rent_stats")


class Shop(Base):
    __tablename__ = "shops"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    address = Column(String(300), nullable=False)
    district_id = Column(Integer, ForeignKey("districts.id"), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    area_sqft = Column(Float, nullable=False)
    monthly_rent = Column(Float, nullable=False)
    rent_per_sqft = Column(Float, nullable=False)
    shop_type = Column(String(50), default="街铺")  # 街铺 / 商场铺 / 地铺
    status = Column(String(20), default="available")  # available / leased

    district = relationship("District", back_populates="shops")
    score_results = relationship("ScoreResult", back_populates="shop")
    favorites = relationship("Favorite", back_populates="shop")


class Competitor(Base):
    __tablename__ = "competitors"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    address = Column(String(300), nullable=False)
    district_id = Column(Integer, ForeignKey("districts.id"), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    cuisine_type = Column(String(100), nullable=False)
    price_range = Column(String(10), default="$$")  # $ / $$ / $$$

    district = relationship("District", back_populates="competitors")


class Facility(Base):
    __tablename__ = "facilities"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    district_id = Column(Integer, ForeignKey("districts.id"), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    facility_type = Column(String(50), nullable=False)
    # mtr_station / bus_stop / school / office_building / shopping_mall / residential / market

    district = relationship("District", back_populates="facilities")


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String(200), nullable=False)
    cuisine_type = Column(String(100), nullable=False)
    target_district_id = Column(Integer, ForeignKey("districts.id"), nullable=True)
    monthly_rent_budget = Column(Float, nullable=False)
    shop_area_min = Column(Float, default=200)
    shop_area_max = Column(Float, default=1500)
    target_customer = Column(String(200), default="")
    expected_daily_traffic = Column(Integer, default=100)
    business_budget = Column(Float, default=0)
    status = Column(String(20), default="active")
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="projects")
    target_district = relationship("District", back_populates="projects")
    score_results = relationship("ScoreResult", back_populates="project", cascade="all, delete-orphan")


class ScoreResult(Base):
    __tablename__ = "score_results"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    shop_id = Column(Integer, ForeignKey("shops.id"), nullable=False)
    total_score = Column(Float, nullable=False)
    population_score = Column(Float, nullable=False)
    traffic_score = Column(Float, nullable=False)
    competition_score = Column(Float, nullable=False)
    rent_score = Column(Float, nullable=False)
    facility_score = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="score_results")
    shop = relationship("Shop", back_populates="score_results")


class Favorite(Base):
    __tablename__ = "favorites"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    shop_id = Column(Integer, ForeignKey("shops.id"), nullable=False)
    note = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="favorites")
    shop = relationship("Shop", back_populates="favorites")


class SearchHistory(Base):
    __tablename__ = "search_history"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    query = Column(String(300), default="")
    filters = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="search_history")
