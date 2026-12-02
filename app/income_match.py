"""家庭收入环境匹配；收入为地区家庭月收入中位数，非顾客收入。"""
import json
import math
from functools import lru_cache
from pathlib import Path

@lru_cache(maxsize=1)
def load_income_reference():
    path = Path(__file__).resolve().parents[1] / 'data' / 'income_reference.json'
    return json.loads(path.read_text(encoding='utf-8-sig'))

def interval_match(value, lower, upper, fallback, maximum=20/3):
    if not all(math.isfinite(v) and v > 0 for v in (value, lower, upper)) or lower > upper:
        raise ValueError('收入及区间必须为有效正数，且下限不高于上限')
    scale = math.log(upper/lower) if upper > lower else fallback
    if not math.isfinite(scale) or scale <= 0:
        scale = math.log(2)
    if lower <= value <= upper:
        return maximum
    deviation = math.log(lower/value) if value < lower else math.log(value/upper)
    return maximum/(1+deviation/scale)

def score_income_match(district_name, cuisine_type, maximum=20/3):
    data = load_income_reference()
    if district_name not in data['districts'] or cuisine_type not in data['references']:
        raise ValueError(f'缺少{district_name}或{cuisine_type}的收入参考数据')
    value = data['districts'][district_name]
    ref = data['references'][cuisine_type]
    points = interval_match(value, ref['q25'], ref['q75'], data['fallback_scale'], maximum)
    rule = (
        f"按{cuisine_type}的{ref['sample_count']}家餐厅样本数量加权："
        f"Q25=HK${ref['q25']:,.0f}，中位数=HK${ref['median']:,.0f}，Q75=HK${ref['q75']:,.0f}。"
        '区间内20÷3分；区间外：(20÷3)÷(1+对数偏离÷尺度)。'
        '低于区间偏离=ln(Q25/收入)，高于区间偏离=ln(收入/Q75)，尺度=ln(Q75/Q25)。'
        '若Q25=Q75，使用十八区对数收入范围的一半，仍为0时用ln(2)。'
        '按未四舍五入值计算；这是地区收入环境匹配，不是顾客收入或盈利预测。'
    )
    return points, {
        'actual_income': value,
        'income_score': points,
        'income_q25': ref['q25'],
        'income_median': ref['median'],
        'income_q75': ref['q75'],
        'income_rule': rule,
        'income_rule_version': data['version'],
        'income_year': data['year'],
    }
