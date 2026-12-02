"""年龄环境匹配：参考分布不是餐厅实际顾客年龄结构。"""
import json
import math
from functools import lru_cache
from pathlib import Path

@lru_cache(maxsize=1)
def load_age_reference():
    path = Path(__file__).resolve().parents[1] / 'data' / 'age_structure_reference.json'
    return json.loads(path.read_text(encoding='utf-8-sig'))

def age_similarity(actual, reference):
    if len(actual) != 4 or len(reference) != 4:
        raise ValueError('年龄结构必须有四组')
    for values in (actual, reference):
        if any(not math.isfinite(v) or v < 0 for v in values) or sum(values) <= 0:
            raise ValueError('年龄结构存在无效数值')
    actual = [v / sum(actual) * 100 for v in actual]
    reference = [v / sum(reference) * 100 for v in reference]
    difference = sum(abs(a-b) for a,b in zip(actual, reference))
    return max(0.0, min(1.0, 1-difference/200)), difference

def score_age_structure(district_name, cuisine_type, maximum=20 / 3):
    data = load_age_reference()
    if district_name not in data['districts']:
        raise ValueError(f'缺少{district_name}的真实四组年龄数据')
    if cuisine_type not in data['references']:
        raise ValueError(f'缺少{cuisine_type}的参考年龄结构')
    actual = data['districts'][district_name]
    ref = data['references'][cuisine_type]
    similarity, difference = age_similarity(actual, ref['shares'])
    def describe(values):
        return '；'.join(f'{label} {value:.2f}%' for label,value in zip(data['labels'],values))
    return similarity*maximum, {
        'age_rule_version': 'age-structure-match-v1',
        'age_score': similarity*maximum,
        'age_max_score': maximum,
        'age_actual': actual,
        'age_reference': ref['shares'],
        'age_similarity': similarity,
        'age_absolute_difference': difference,
        'age_sample_count': ref['sample_count'],
        'age_actual_text': f"{district_name}，2025年："+describe(actual),
        'age_rule': (
            f"参考结构（按{cuisine_type}的{ref['sample_count']}家样本数量加权）："
            + describe(ref['shares'])
            + f'。四组绝对差合计{difference:.4f}个百分点；(20÷3)×(1−绝对差合计÷200)。'
            + '年龄比例先归一至合计100%，评分按未四舍五入值计算；参考结构并非顾客画像。'
        ),
    }
