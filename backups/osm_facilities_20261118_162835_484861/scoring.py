import math
from sqlalchemy.orm import Session
from typing import List

from app.models import Project, Shop, District, Population, RentStat, Competitor, Facility, ScoreResult


def competitor_candidates(db, latitude, longitude, radius):
    lat_radius = radius / 110_000
    lon_radius = lat_radius / max(math.cos(math.radians(latitude)), 0.01)
    return db.query(Competitor).filter(
        Competitor.latitude.between(latitude - lat_radius, latitude + lat_radius),
        Competitor.longitude.between(longitude - lon_radius, longitude + lon_radius),
    ).all()


def haversine(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    R = 6371000
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


DEFAULT_WEIGHTS = (25, 20, 20, 20, 15)
SCORE_FIELDS = (
    "population_score", "traffic_score", "competition_score", "rent_score", "facility_score",
)


def validate_weights(weights):
    if weights is None:
        return DEFAULT_WEIGHTS
    if len(weights) != len(DEFAULT_WEIGHTS) or any(
        not math.isfinite(weight) or not 0 <= weight <= 100 for weight in weights
    ) or not math.isclose(sum(weights), 100, rel_tol=0, abs_tol=1e-8):
        raise ValueError("请填写五个 0 至 100 的权重，合计必须为 100%")
    return tuple(weights)


CUISINE_TARGET_INCOME = {
    "中式快餐": 20000,
    "茶餐厅": 25000,
    "粤菜": 35000,
    "川菜": 30000,
    "日式料理": 50000,
    "韩式料理": 40000,
    "西式简餐": 45000,
    "意大利菜": 60000,
    "泰国菜": 35000,
    "越南菜": 30000,
    "印度菜": 30000,
    "甜品店": 25000,
    "咖啡店": 35000,
    "奶茶店": 20000,
    "火锅": 40000,
    "烧烤": 30000,
    "点心": 30000,
    "汉堡快餐": 22000,
}


def clamp(value: float, min_val: float = 0, max_val: float = 100) -> float:
    return max(min_val, min(max_val, value))


OTHER_CUISINE_THRESHOLDS = {'中式快餐': (65, 147, 345), '茶餐厅': (77, 168, 386), '粤菜': (43, 99, 223), '川菜': (79, 173, 402), '日式料理': (74, 167, 375), '韩式料理': (78, 172, 397), '西式简餐': (71, 160, 363), '意大利菜': (79, 173, 403), '泰国菜': (79, 173, 403), '越南菜': (79, 173, 403), '印度菜': (79, 173, 403), '甜品店': (79, 172, 397), '咖啡店': (70, 145, 351), '奶茶店': (77, 172, 400), '火锅': (78, 169, 402), '烧烤': (78, 171, 399), '点心': (79, 173, 403), '汉堡快餐': (79, 173, 403)}

class ScoringEngine:
    def __init__(self, db: Session):
        self.db = db

    def _nearby(self, lat: float, lng: float, items: list, radius: float = 500) -> list:
        return [i for i in items if haversine(lat, lng, i.latitude, i.longitude) <= radius]

    def evaluate(self, project: Project, shop: Shop, weights=DEFAULT_WEIGHTS) -> dict:
        district = self.db.query(District).filter(District.id == shop.district_id).first()
        population = district.population if district else None
        rent_stat = district.rent_stats if district else None

        # 预加载同一区竞争者、设施
        competitors = competitor_candidates(self.db, shop.latitude, shop.longitude, 1000)
        # OSM facilities: bounding box first, exact radius in each scoring method.
        lat_radius = 1000 / 110_000
        lon_radius = lat_radius / max(math.cos(math.radians(shop.latitude)), 0.01)
        facilities = self.db.query(Facility).filter(
            Facility.latitude.between(shop.latitude - lat_radius, shop.latitude + lat_radius),
            Facility.longitude.between(shop.longitude - lon_radius, shop.longitude + lon_radius),
        ).all()

        pop_score, pop_details = self._score_population(population, project.cuisine_type)
        traffic_score, traffic_details = self._score_traffic(shop, facilities)
        competition_score, competition_details = self._score_competition(shop, project, competitors)
        rent_score, rent_details = self._score_rent(shop, project, rent_stat)
        facility_score, facility_details = self._score_facilities(shop, facilities)

        breakdown = [
            {"dimension": "人口及潜在顾客", "weight": 0.25, "score": pop_score, "max_score": 25, "details": pop_details},
            {"dimension": "交通便利性", "weight": 0.20, "score": traffic_score, "max_score": 20, "details": traffic_details},
            {"dimension": "竞争环境", "weight": 0.20, "score": competition_score, "max_score": 20, "details": competition_details},
            {"dimension": "租金及成本", "weight": 0.20, "score": rent_score, "max_score": 20, "details": rent_details},
            {"dimension": "周边商业设施", "weight": 0.15, "score": facility_score, "max_score": 15, "details": facility_details},
        ]

        for item, maximum in zip(breakdown, weights):
            if maximum != item["max_score"]:
                item["score"] = item["score"] * maximum / item["max_score"]
            item["max_score"] = maximum
            item["weight"] = maximum / 100

        return {
            "total_score": round(sum(item["score"] for item in breakdown), 2),
            **{field: round(item["score"], 2) for field, item in zip(SCORE_FIELDS, breakdown)},
            "breakdown": breakdown,
        }

    def _score_population(self, population: Population, cuisine_type: str):
        if not population:
            return 0, {"reason": "无人口数据"}

        # 人口密度满分 10，按观塘最高密度约 60000 归一化
        density_score = clamp(population.population_density / 60000 * 10, 0, 10)

        # 工作人口占比满分 8
        working_ratio = population.working_population / 100
        working_score = clamp(working_ratio / 0.65 * 8, 0, 8)

        # 目标客户收入匹配满分 7
        target_income = CUISINE_TARGET_INCOME.get(cuisine_type, 30000)
        actual_income = population.median_household_income
        ratio = min(target_income, actual_income) / max(target_income, actual_income)
        income_score = clamp(ratio * 7, 0, 7)

        score = density_score + working_score + income_score
        return score, {
            "density": population.population_density,
            "density_score": round(density_score, 2),
            "working_ratio": round(working_ratio, 3),
            "working_score": round(working_score, 2),
            "target_income": target_income,
            "actual_income": actual_income,
            "income_score": round(income_score, 2),
        }

    def _score_traffic(self, shop: Shop, facilities: List[Facility]):
        mtr_stations = [f for f in facilities if f.facility_type == "mtr_station"]
        bus_stops = [f for f in facilities if f.facility_type == "bus_stop"]

        nearby_mtr = self._nearby(shop.latitude, shop.longitude, mtr_stations, 500)
        nearby_bus = self._nearby(shop.latitude, shop.longitude, bus_stops, 500)

        mtr_score = clamp(len(nearby_mtr) * 2.5, 0, 10)
        bus_score = clamp(len(nearby_bus) * 1.0, 0, 6)

        # 最近地铁站距离
        nearest_mtr_distance = min(
            [haversine(shop.latitude, shop.longitude, m.latitude, m.longitude) for m in mtr_stations],
            default=9999
        )
        if nearest_mtr_distance <= 100:
            distance_score = 4
        elif nearest_mtr_distance <= 500:
            distance_score = 4 * (500 - nearest_mtr_distance) / 400
        else:
            distance_score = 0
        distance_score = clamp(distance_score, 0, 4)

        score = mtr_score + bus_score + distance_score
        return score, {
            "nearby_mtr_count": len(nearby_mtr),
            "nearby_bus_count": len(nearby_bus),
            "nearest_mtr_distance_m": round(nearest_mtr_distance, 1),
            "mtr_score": round(mtr_score, 2),
            "bus_score": round(bus_score, 2),
            "distance_score": round(distance_score, 2),
        }

    def _get_same_type_thresholds(self, project):
        
        # 计算当前项目候选商铺周边同类餐厅数量的四分位数。

        # 样本范围：
        # 1. 状态为 available；
        # 2. 符合项目目标行政区；
        # 3. 面积符合项目要求；
        # 4. 月租不超过项目预算的 1.5 倍；
        # 5. 经纬度有效。

        # 只对“同类餐厅数量大于0”的样本计算分位数。
        # 本次 ScoringEngine 实例中缓存，避免批量评分时重复计算。
        
        cache = getattr(self, "_same_type_threshold_cache", None)
        if cache is None:
            cache = {}
            self._same_type_threshold_cache = cache

        cache_key = (
            project.id,
            project.cuisine_type,
            project.target_district_id,
            project.monthly_rent_budget,
            project.shop_area_min,
            project.shop_area_max,
        )

        if cache_key in cache:
            return cache[cache_key]

        query = self.db.query(Shop).filter(
            Shop.status == "available",
            Shop.latitude.isnot(None),
            Shop.longitude.isnot(None),
            Shop.latitude.between(-90, 90),
            Shop.longitude.between(-180, 180),
        )

        if project.target_district_id:
            query = query.filter(
                Shop.district_id == project.target_district_id
            )

        if project.monthly_rent_budget is not None:
            query = query.filter(
                Shop.monthly_rent
                <= project.monthly_rent_budget * 1.5
            )

        if project.shop_area_min is not None:
            query = query.filter(
                Shop.area_sqft >= project.shop_area_min
            )

        if project.shop_area_max is not None:
            query = query.filter(
                Shop.area_sqft <= project.shop_area_max
            )

        candidate_shops = query.all()

        # 一个点位可以有多个分类，以英文分号分隔。
        same_type_restaurants = [
            item
            for item in self.db.query(Competitor).all()
            if item.latitude is not None
            and item.longitude is not None
            and project.cuisine_type in {
                category.strip()
                for category in (item.cuisine_type or "").split(";")
            }
        ]

        counts = []

        for candidate in candidate_shops:
            count = len(
                self._nearby(
                    candidate.latitude,
                    candidate.longitude,
                    same_type_restaurants,
                    500,
                )
            )
            counts.append(count)

        positive_counts = sorted(
            count for count in counts if count > 0
        )

        def nearest_rank_quantile(values, proportion):
            # 最近秩法：取排序后 ceil(n * proportion) 位置的值。
            index = max(
                0,
                math.ceil(len(values) * proportion) - 1,
            )
            return values[index]

        if positive_counts:
            thresholds = tuple(
                nearest_rank_quantile(
                    positive_counts, proportion
                )
                for proportion in (0.25, 0.50, 0.75)
            )
        else:
            thresholds = (0, 0, 0)

        result = {
            "thresholds": thresholds,
            "sample_count": len(counts),
            "positive_sample_count": len(positive_counts),
        }

        cache[cache_key] = result
        return result

    @staticmethod
    def _same_type_score_from_count(count, thresholds):
        """
        0家：12分。
        非零样本按四分位阈值：9、6、3、0分。
        数量相同的商铺始终得到相同分数。
        """
        q25, q50, q75 = thresholds

        if count == 0:
            return 12, "0 家"

        if count <= q25:
            return 9, f"1–{q25} 家"

        if count <= q50:
            return 6, f"{q25 + 1}–{q50} 家"

        if count <= q75:
            return 3, f"{q50 + 1}–{q75} 家"

        return 0, f"{q75 + 1} 家及以上"

    def _score_competition(
        self,
        shop: Shop,
        project: Project,
        competitors: List[Competitor],
    ):
        nearby_all = self._nearby(
            shop.latitude,
            shop.longitude,
            competitors,
            1000,
        )

        nearby_500m = self._nearby(
            shop.latitude,
            shop.longitude,
            nearby_all,
            500,
        )

        def is_same_type(item):
            categories = {
                category.strip()
                for category in (item.cuisine_type or "").split(";")
            }
            return project.cuisine_type in categories

        # 同类竞争：候选商铺500米内的同类型餐饮。
        same_count = sum(
            is_same_type(item) for item in nearby_500m
        )

        # 其他餐饮集聚：1公里内全部餐饮减去同类餐饮。
        total_count = len(nearby_all)

        same_1km = sum(
            is_same_type(item) for item in nearby_all
        )

        other_count = total_count - same_1km

        # 使用当前项目候选商铺样本计算同类竞争阈值。
        sample = self._get_same_type_thresholds(project)

        same_type_score, same_type_band = (
            self._same_type_score_from_count(
                same_count,
                sample["thresholds"],
            )
        )

        # 保留原来的“其他餐饮集聚”评分规则。
        thresholds = OTHER_CUISINE_THRESHOLDS.get(
            project.cuisine_type,
            (79, 173, 403),
        )

        if other_count == 0:
            density_score = 0
            density_band = "0 个"
        else:
            band = sum(
                other_count > threshold
                for threshold in thresholds
            )

            density_score = (2, 4, 6, 8)[band]

            lower = (
                1
                if band == 0
                else thresholds[band - 1] + 1
            )

            density_band = (
                f"{lower}–{thresholds[band]} 个"
                if band < 3
                else f"{lower} 个及以上"
            )

        return same_type_score + density_score, {
            "nearby_same_type_count": same_count,
            "nearby_total_count": total_count,
            "nearby_same_type_count_1km": same_1km,
            "nearby_other_count": other_count,
            "same_type_score": same_type_score,
            "same_type_band": same_type_band,
            "same_type_thresholds": list(
                sample["thresholds"]
            ),
            "same_type_sample_count": sample["sample_count"],
            "same_type_positive_sample_count": (
                sample["positive_sample_count"]
            ),
            "density_score": density_score,
            "density_band": density_band,
        }

    def _score_rent(self, shop: Shop, project: Project, rent_stat: RentStat):
        # 预算匹配度
        budget = project.monthly_rent_budget
        rent = shop.monthly_rent
        if rent <= budget * 0.8:
            budget_score = 10
        elif rent <= budget:
            budget_score = 7
        elif rent <= budget * 1.2:
            budget_score = 3
        else:
            budget_score = 0

        # 性价比
        if rent_stat and rent_stat.avg_rent_per_sqft > 0:
            ratio = shop.rent_per_sqft / rent_stat.avg_rent_per_sqft
            if ratio <= 0.7:
                value_score = 10
            elif ratio <= 0.9:
                value_score = 8
            elif ratio <= 1.0:
                value_score = 6
            elif ratio <= 1.2:
                value_score = 3
            else:
                value_score = 0
        else:
            ratio = 1
            value_score = 5

        score = budget_score + value_score
        return score, {
            "monthly_rent": shop.monthly_rent,
            "budget": budget,
            "budget_score": budget_score,
            "rent_per_sqft": shop.rent_per_sqft,
            "district_avg_psf": rent_stat.avg_rent_per_sqft if rent_stat else None,
            "ratio_to_avg": round(ratio, 2),
            "value_score": value_score,
        }

    def _score_facilities(self, shop: Shop, facilities: List[Facility]):
        nearby = self._nearby(shop.latitude, shop.longitude, facilities, 500)

        offices = len([f for f in nearby if f.facility_type == "office_building"])
        schools = len([f for f in nearby if f.facility_type == "school"])
        malls = len([f for f in nearby if f.facility_type == "shopping_mall"])
        residential = len([f for f in nearby if f.facility_type == "residential"])

        office_score = clamp(offices * 1.0, 0, 5)
        school_score = clamp(schools * 1.0, 0, 3)
        mall_score = clamp(malls * 1.5, 0, 4)
        residential_score = clamp(residential * 0.5, 0, 3)

        score = office_score + school_score + mall_score + residential_score
        return score, {
            "offices": offices,
            "schools": schools,
            "malls": malls,
            "residential": residential,
            "office_score": round(office_score, 2),
            "school_score": round(school_score, 2),
            "mall_score": round(mall_score, 2),
            "residential_score": round(residential_score, 2),
        }

    def evaluate_batch(self, project: Project, shop_ids: List[int], weights=DEFAULT_WEIGHTS) -> List[dict]:
        results = []
        for shop_id in shop_ids:
            shop = self.db.query(Shop).filter(Shop.id == shop_id).first()
            if not shop:
                continue
            result = self.evaluate(project, shop, weights)
            result["shop_id"] = shop_id
            result["shop_name"] = shop.name
            results.append(result)
        return sorted(results, key=lambda x: x["total_score"], reverse=True)

    def save_result(self, project: Project, shop: Shop, result: dict) -> ScoreResult:
        score_result = ScoreResult(
            project_id=project.id,
            shop_id=shop.id,
            total_score=result["total_score"],
            population_score=result["population_score"],
            traffic_score=result["traffic_score"],
            competition_score=result["competition_score"],
            rent_score=result["rent_score"],
            facility_score=result["facility_score"],
        )
        self.db.add(score_result)
        self.db.commit()
        self.db.refresh(score_result)
        return score_result
