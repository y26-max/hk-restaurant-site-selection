"""人口密度参考值来自用户的十八区餐厅人口整合表；不是最佳经营密度。"""
import math

# 菜系: (加权Q25, 加权中位数, 加权Q75)，单位人/平方公里。
DENSITY_REFERENCES = {
    "中式快餐": (10080, 18480, 43160),
    "茶餐厅": (4890, 18480, 43160),
    "粤菜": (6680, 18480, 43160),
    "川菜": (15440, 43160, 43160),
    "日式料理": (10080, 18480, 43160),
    "韩式料理": (15440, 18480, 42750),
    "西式简餐": (6680, 18480, 43160),
    "咖啡店": (10080, 18480, 43160),
    "奶茶店": (10080, 28240, 43160),
    "火锅": (15440, 42750, 43160),
    "烧烤": (15440, 42750, 43160),
    "甜品店": (15440, 42750, 43160),
}


def score_population_density(density, cuisine_type, maximum=20 / 3):
    reference = DENSITY_REFERENCES.get(cuisine_type)
    if reference is None:
        raise ValueError(f"未配置{cuisine_type}的人口密度参考区间")
    if density is None or not math.isfinite(density) or density <= 0:
        raise ValueError("人口密度必须为有效正数")
    lower, median, upper = reference
    # 备用尺度等于当前十八区对数密度范围的一半。
    scale = math.log(upper / lower) if upper > lower else math.log(59400 / 1090) / 2
    if lower <= density <= upper:
        points = maximum
        band = "参考区间内"
    else:
        deviation = math.log(lower / density) if density < lower else math.log(density / upper)
        points = maximum / (1 + deviation / scale)
        band = "低于参考区间" if density < lower else "高于参考区间"
    rule = (
        f"按{cuisine_type}餐厅数量加权，Q25={lower:,}、中位数={median:,}、Q75={upper:,}人/平方公里。"
        "区间内20÷3分；区间外：(20÷3)÷(1+对数偏离÷衰减尺度)。"
        "低于区间偏离=ln(Q25/实际密度)，高于区间偏离=ln(实际密度/Q75)。"
        "衰减尺度=ln(Q75/Q25)；两分位数相同时使用备用尺度。"
        "参考区间来自2025年人口密度与当前OSM餐厅样本，降分公式为模型设定。"
    )
    return points, {
        "density_rule_version": "density-weighted-iqr-v1",
        "density_q25": lower,
        "density_median": median,
        "density_q75": upper,
        "density_scale": scale,
        "density_band": band,
        "density_rule": rule,
    }
