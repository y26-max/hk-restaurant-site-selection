from app.rent_scoring import score_rent
from app.income_match import score_income_match
from app.age_structure import score_age_structure
from app.population_density import score_population_density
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


# 原始计算量表与用户权重分开：最终贡献分 = 原始得分率 × 用户权重。
RAW_MAX_SCORES = (20, 20, 20, 20, 20)
POPULATION_FACTOR_MAX = RAW_MAX_SCORES[0] / 3
FACILITY_FACTOR_MAX = RAW_MAX_SCORES[4] / 4
DEFAULT_WEIGHTS = (20, 20, 20, 20, 20)
SCORE_FIELDS = (
    "population_score", "traffic_score", "competition_score", "rent_score", "facility_score",
)


def validate_weights(weights):
    if weights is None:
        return DEFAULT_WEIGHTS
    if len(weights) != len(DEFAULT_WEIGHTS) or any(
        not math.isfinite(weight) or not 0 <= weight <= 100 for weight in weights
    ) or not math.isclose(sum(weights), 100, rel_tol=0, abs_tol=1e-8):
        raise ValueError("Enter five weights from 0 to 100 totaling 100%.")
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
        weights = validate_weights(weights)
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
        traffic_score, traffic_details = self._score_traffic(
            shop, facilities, project
        )
        competition_score, competition_details = self._score_competition(shop, project, competitors)
        rent_score, rent_details = self._score_rent(shop, project, rent_stat)
        facility_score, facility_details = self._score_facilities(shop, facilities, project)

        breakdown = [
            {"dimension": "人口及潜在顾客", "weight": 0.20, "score": pop_score, "max_score": 20, "details": pop_details},
            {"dimension": "交通便利性", "weight": 0.20, "score": traffic_score, "max_score": 20, "details": traffic_details},
            {"dimension": "竞争环境", "weight": 0.20, "score": competition_score, "max_score": 20, "details": competition_details},
            {"dimension": "租金及成本", "weight": 0.20, "score": rent_score, "max_score": 20, "details": rent_details},
            {"dimension": "周边商业设施", "weight": 0.20, "score": facility_score, "max_score": 20, "details": facility_details},
        ]
        #计算每个子项的得分
        for item, raw_maximum, maximum in zip(breakdown, RAW_MAX_SCORES, weights):
            item["raw_score"] = item["score"] #原始分数
            item["raw_max_score"] = raw_maximum #这个维度的原始满分
            item["score_rate"] = item["score"] / raw_maximum #计算原始得分率
            item["score"] = item["score_rate"] * maximum #把得分率换算到新的满分标准下。例如得分率是 0.75，新满分是 20，换算后的分数就是 15 分。
            item["max_score"] = maximum
            item["weight"] = maximum / 100 #更新该维度的最终满分和权重。比如最终满分是 20 分，权重就是 20 ÷ 100 = 0.20。

        return {
            "total_score": round(sum(item["score"] for item in breakdown), 2),
            **{field: round(item["score"], 2) for field, item in zip(SCORE_FIELDS, breakdown)},
            "breakdown": breakdown,
        }

    def _score_population(self, population: Population, cuisine_type: str):
        if not population:
            return 0, {"reason": "无人口数据"}

        # 人口密度：按菜系加权分位数区间匹配，满分20÷3分。
        density_score, density_details = score_population_density(
            population.population_density, cuisine_type, maximum=POPULATION_FACTOR_MAX
        )

        # 用真实四组年龄结构替代工作人口占比，满分20÷3分。
        age_district = self.db.get(District, population.district_id)
        age_score, age_details = score_age_structure(
            age_district.name_zh if age_district else "", cuisine_type, maximum=POPULATION_FACTOR_MAX
        )

        # 三项各占人口维度的1/3，不对6.666...提前取整。
        income_score, income_details = score_income_match(
            age_district.name_zh if age_district else "", cuisine_type, maximum=POPULATION_FACTOR_MAX
        )
        score = density_score + age_score + income_score
        return score, {
            "population_rule_version": "population-equal-thirds-v1",
            "population_factor_max": POPULATION_FACTOR_MAX,
            "density": population.population_density,
            "density_score": density_score,
            **density_details,
            **age_details,
            **income_details,
        }

    @staticmethod
    def _traffic_distance_score(distance):
        """根据未经四舍五入的直线距离评分。"""
        if distance is None or distance > 1000:
            return 0
        if distance < 100:
            return 5
        if distance < 300:
            return 4
        if distance < 500:
            return 3
        if distance < 800:
            return 2
        return 1

    def _traffic_metrics(self, shop):
        """统计500米内站点数量，并计算最近站点距离。"""
        if not hasattr(self, "_transport_points"):
            # 不按行政区限制站点，避免漏掉区界另一侧的设施。
            self._transport_points = self.db.query(Facility).filter(
                Facility.facility_type.in_(
                    ("mtr_station", "bus_stop")
                ),
                Facility.latitude.isnot(None),
                Facility.longitude.isnot(None),
                Facility.latitude.between(-90, 90),
                Facility.longitude.between(-180, 180),
            ).all()

            self._traffic_metrics_cache = {}

        key = (
            shop.id,
            shop.latitude,
            shop.longitude,
        )

        if key not in self._traffic_metrics_cache:
            counts = {
                "mtr_station": 0,
                "bus_stop": 0,
            }

            nearest = {
                "mtr_station": None,
                "bus_stop": None,
            }

            for point in self._transport_points:
                distance = haversine(
                    shop.latitude,
                    shop.longitude,
                    point.latitude,
                    point.longitude,
                )

                kind = point.facility_type

                if distance <= 500:
                    counts[kind] += 1

                if (
                    nearest[kind] is None
                    or distance < nearest[kind]
                ):
                    nearest[kind] = distance

            self._traffic_metrics_cache[key] = (
                counts,
                nearest,
            )

        return self._traffic_metrics_cache[key]

    def _traffic_reference(self, project):
        """
        获取符合当前项目条件的全部候选商铺，
        计算各商铺500米内港铁、巴士数量的最大值。

        不受前端显示10家或加载100家的限制。
        """
        if not hasattr(self, "_traffic_reference_cache"):
            self._traffic_reference_cache = {}

        key = (
            project.id,
            project.target_district_id,
            project.monthly_rent_budget,
            project.shop_area_min,
            project.shop_area_max,
        )

        if key not in self._traffic_reference_cache:
            query = self.db.query(Shop).filter(
                Shop.status == "available",
                Shop.latitude.isnot(None),
                Shop.longitude.isnot(None),
                Shop.latitude.between(-90, 90),
                Shop.longitude.between(-180, 180),
            )

            if project.target_district_id:
                query = query.filter(
                    Shop.district_id
                    == project.target_district_id
                )

            # 与项目页面的候选筛选条件保持一致。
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

            shops = query.all()

            maximum = {
                "mtr_station": 0,
                "bus_stop": 0,
            }

            for candidate in shops:
                counts, _ = self._traffic_metrics(candidate)

                for kind in maximum:
                    maximum[kind] = max(
                        maximum[kind],
                        counts[kind],
                    )

            self._traffic_reference_cache[key] = (
                len(shops),
                maximum,
            )

        return self._traffic_reference_cache[key]

    def _score_traffic(self, shop, facilities, project):
        
        # 四项各5分，总分20分。
        # facilities参数保留以配合现有调用结构；
        # 交通数据由_traffic_metrics独立查询。
        
        sample_count, maximum = self._traffic_reference(
            project
        )

        counts, nearest = self._traffic_metrics(shop)

        mtr_score = (
            clamp(
                counts["mtr_station"]
                / maximum["mtr_station"]
                * 5,
                0,
                5,
            )
            if maximum["mtr_station"] > 0
            else 0
        )

        bus_score = (
            clamp(
                counts["bus_stop"]
                / maximum["bus_stop"]
                * 5,
                0,
                5,
            )
            if maximum["bus_stop"] > 0
            else 0
        )

        mtr_distance_score = self._traffic_distance_score(
            nearest["mtr_station"]
        )

        bus_distance_score = self._traffic_distance_score(
            nearest["bus_stop"]
        )

        total = (
            mtr_score
            + bus_score
            + mtr_distance_score
            + bus_distance_score
        )

        return total, {
            "traffic_rule_version": "traffic-four-five-v1",
            "sample_count": sample_count,
            "nearby_mtr_count": counts["mtr_station"],
            "nearby_bus_count": counts["bus_stop"],
            "max_mtr_count": maximum["mtr_station"],
            "max_bus_count": maximum["bus_stop"],
            "nearest_mtr_distance_m": (
                round(nearest["mtr_station"], 1)
                if nearest["mtr_station"] is not None
                else None
            ),
            "nearest_bus_distance_m": (
                round(nearest["bus_stop"], 1)
                if nearest["bus_stop"] is not None
                else None
            ),
            "mtr_score": mtr_score,
            "bus_score": bus_score,
            "mtr_distance_score": mtr_distance_score,
            "bus_distance_score": bus_distance_score,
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
        # rent_stat remains in the signature; comparison now uses live listings.
        return score_rent(self.db, shop, project)

    def _facility_counts(self, shop):
        if not hasattr(self, "_facility_count_cache"):
            self._facility_count_cache = {}
        key = (shop.id, shop.latitude, shop.longitude)
        if key not in self._facility_count_cache:
            lat_range = 500 / 110000
            lon_range = lat_range / max(
                math.cos(math.radians(shop.latitude)), 0.01
            )
            points = self.db.query(Facility).filter(
                Facility.facility_type.in_((
                    "office_building", "school",
                    "shopping_mall", "residential",
                )),
                Facility.latitude.between(
                    shop.latitude-lat_range, shop.latitude+lat_range
                ),
                Facility.longitude.between(
                    shop.longitude-lon_range, shop.longitude+lon_range
                ),
            ).all()
            counts = dict.fromkeys((
                "office_building", "school",
                "shopping_mall", "residential",
            ), 0)
            for point in self._nearby(
                shop.latitude, shop.longitude, points, 500
            ):
                counts[point.facility_type] += 1
            self._facility_count_cache[key] = counts
        return self._facility_count_cache[key]

    def _facility_reference(self, project):
        if not hasattr(self, "_facility_reference_cache"):
            self._facility_reference_cache = {}
        key = (
            project.id, project.target_district_id,
            project.monthly_rent_budget,
            project.shop_area_min, project.shop_area_max,
        )
        if key not in self._facility_reference_cache:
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
                    Shop.monthly_rent <= project.monthly_rent_budget * 1.5
                )
            if project.shop_area_min is not None:
                query = query.filter(Shop.area_sqft >= project.shop_area_min)
            if project.shop_area_max is not None:
                query = query.filter(Shop.area_sqft <= project.shop_area_max)
            shops = query.all()
            metrics = [self._facility_counts(s) for s in shops]
            reference = {}
            for kind in (
                "office_building", "school",
                "shopping_mall", "residential",
            ):
                values = sorted(item[kind] for item in metrics)
                q75 = values[math.ceil(len(values)*0.75)-1] if values else 0
                maximum = max(values, default=0)
                reference[kind] = {
                    "q75": q75,
                    "baseline": q75 if q75 > 0 else maximum,
                    "fallback": q75 == 0 and maximum > 0,
                }
            self._facility_reference_cache[key] = (len(shops), reference)
        return self._facility_reference_cache[key]

    def _score_facilities(self, shop, facilities, project):
        sample_count, reference = self._facility_reference(project)
        counts = self._facility_counts(shop)
        details = {
            "facility_rule_version": "facility-q75-v1",
            "sample_count": sample_count,
            "factor_max": FACILITY_FACTOR_MAX,
        }
        total = 0.0
        for kind, count_key, score_key in (
            ("office_building", "offices", "office_score"),
            ("school", "schools", "school_score"),
            ("shopping_mall", "malls", "mall_score"),
            ("residential", "residential", "residential_score"),
        ):
            info = reference[kind]
            baseline = info["baseline"]
            points = min(counts[kind]/baseline, 1)*FACILITY_FACTOR_MAX if baseline > 0 else 0.0
            details[count_key] = counts[kind]
            details[score_key] = points
            details[count_key+"_q75"] = info["q75"]
            details[count_key+"_baseline"] = baseline
            details[count_key+"_fallback"] = info["fallback"]
            total += points
        return total, details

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
