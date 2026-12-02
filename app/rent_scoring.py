"""Rental affordability and same-district similar-area asking-rent comparison."""
import math
from statistics import median
from app.models import Shop

def affordability_score(rent, budget):
    if not math.isfinite(budget) or budget <= 0:
        raise ValueError('Monthly rent budget must be greater than zero.')
    if not math.isfinite(rent) or rent < 0:
        raise ValueError('Monthly rent must be a finite non-negative number.')
    r = rent / budget
    if r <= 0.8:
        score = 10
    elif r <= 1.0:
        score = 10 - (r - 0.8) / 0.2 * 2
    elif r <= 1.2:
        score = 8 - (r - 1.0) / 0.2 * 8
    else:
        score = 0
    return max(0.0, min(10.0, score)), r

def relative_rent_score(ratio):
    return max(0.0, min(10.0, 10 * (1.2-ratio) / 0.4))

def score_rent(db, shop, project):
    budget, rent = float(project.monthly_rent_budget), float(shop.monthly_rent)
    budget_score, budget_ratio = affordability_score(rent, budget)
    area = float(shop.area_sqft or 0)
    area_valid = math.isfinite(area) and area > 0
    area_min = area * 0.7 if area_valid else None
    area_max = area * 1.3 if area_valid else None
    psf = rent / area if area_valid else None
    peer_values = []
    if area_valid:
        # Peer pool is independent of project budget, area and target-district filters.
        peers = db.query(Shop).filter(
            Shop.status == 'available',
            Shop.id != shop.id,
            Shop.district_id == shop.district_id,
            Shop.area_sqft.between(area_min, area_max),
            Shop.monthly_rent > 0,
        ).all()
        seen = set()
        for peer in peers:
            if peer.id in seen:
                continue
            seen.add(peer.id)
            peer_area, peer_rent = float(peer.area_sqft), float(peer.monthly_rent)
            if math.isfinite(peer_area) and math.isfinite(peer_rent) and peer_area > 0 and peer_rent > 0:
                peer_values.append(peer_rent / peer_area)
    count = len(peer_values)
    benchmark = median(peer_values) if count >= 5 else None
    if benchmark is not None:
        ratio = psf / benchmark
        value_score = relative_rent_score(ratio)
        comparison_rule = (
            f'同区面积{area_min:.1f}–{area_max:.1f}平方尺的其他有效挂牌共{count}个，'
            f'每尺月租中位数HK${benchmark:.4f}；本铺比值{ratio:.6f}。'
            '得分=10×(1.2−比值)÷0.4，限制在0–10分。'
        )
        status = 'valid'
    else:
        ratio = None
        value_score = 5.0
        comparison_rule = (
            f'找到{count}个可比挂牌，少于5个，不能形成足够样本的参考中位数；暂给中性5分。'
            if area_valid else '商铺面积无效，无法计算每尺租金或可比样本；暂给中性5分。'
        )
        status = 'insufficient_samples' if area_valid else 'invalid_area'
    budget_rule = (
        f'r=月租÷预算={budget_ratio:.6f}。'
        'r≤0.8：10分；0.8<r≤1：10−(r−0.8)÷0.2×2；'
        '1<r≤1.2：8−(r−1)÷0.2×8；r>1.2：0分。'
        '按未四舍五入的比值计算。'
    )
    return budget_score + value_score, {
        'rent_rule_version': 'rent-affordability-comparables-v1',
        'monthly_rent': rent,
        'budget': budget,
        'budget_score': budget_score,
        'budget_ratio': budget_ratio,
        'budget_rule': budget_rule,
        'rent_per_sqft': psf,
        'comparable_area_min': area_min,
        'comparable_area_max': area_max,
        'comparable_count': count,
        'comparable_median_psf': benchmark,
        'comparable_ratio': ratio,
        'comparison_status': status,
        'comparison_rule': comparison_rule,
        'value_score': value_score,
    }
