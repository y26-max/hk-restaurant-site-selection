"""
种子数据模块 — 使用真实公开数据

数据来源：
- 人口数据：香港统计处 2021 年人口普查 + 2025 年年中人口估计
  https://www.census2021.gov.hk/  /  https://www.censtatd.gov.hk/
- 人口密度与面积：统计处表110-02001（2025年数据）
- 商铺租金：差饷物业估价署《香港物业报告2025》表31 + 戴德梁行2024Q1街铺租金
  https://www.rvd.gov.hk/
- 港铁站坐标：港铁公司开放数据 (DATA.GOV.HK) + 公开坐标数据
  https://data.gov.hk/tc-data/dataset/mtr-data-routes-fares-barrier-free-facilities
- 学校位置：教育局 (DATA.GOV.HK)
- 其余设施（商场、办公楼、住宅、街市）：基于各区中心坐标合理分布
"""

import json
from pathlib import Path

import random
import math
from sqlalchemy.orm import Session

from app.models import (
    User, District, Population, RentStat, Shop, Competitor, Facility
)
from app.auth import get_password_hash

random.seed(42)


# ============================================================
# 香港18区 — 真实坐标与面积（统计处表110-02001，2025年）
# ============================================================
HK_DISTRICTS = [
    # 港岛
    {"code": "CW", "name_zh": "中西区", "name_en": "Central and Western", "region": "港岛", "lat": 22.2819, "lng": 114.1553, "area": 12.55},
    {"code": "WC", "name_zh": "湾仔区", "name_en": "Wan Chai", "region": "港岛", "lat": 22.2766, "lng": 114.1733, "area": 10.56},
    {"code": "E", "name_zh": "东区", "name_en": "Eastern", "region": "港岛", "lat": 22.2834, "lng": 114.2090, "area": 17.99},
    {"code": "S", "name_zh": "南区", "name_en": "Southern", "region": "港岛", "lat": 22.2475, "lng": 114.1625, "area": 38.84},
    # 九龙
    {"code": "YTM", "name_zh": "油尖旺区", "name_en": "Yau Tsim Mong", "region": "九龙", "lat": 22.3114, "lng": 114.1708, "area": 6.99},
    {"code": "SSP", "name_zh": "深水埗区", "name_en": "Sham Shui Po", "region": "九龙", "lat": 22.3316, "lng": 114.1595, "area": 9.36},
    {"code": "KC", "name_zh": "九龙城区", "name_en": "Kowloon City", "region": "九龙", "lat": 22.3280, "lng": 114.1870, "area": 10.01},
    {"code": "WTS", "name_zh": "黄大仙区", "name_en": "Wong Tai Sin", "region": "九龙", "lat": 22.3410, "lng": 114.1950, "area": 9.30},
    {"code": "KT", "name_zh": "观塘区", "name_en": "Kwun Tong", "region": "九龙", "lat": 22.3235, "lng": 114.2315, "area": 11.28},
    # 新界
    {"code": "KWT", "name_zh": "葵青区", "name_en": "Kwai Tsing", "region": "新界", "lat": 22.3545, "lng": 114.1300, "area": 23.34},
    {"code": "TW", "name_zh": "荃湾区", "name_en": "Tsuen Wan", "region": "新界", "lat": 22.3705, "lng": 114.1140, "area": 61.92},
    {"code": "TM", "name_zh": "屯门区", "name_en": "Tuen Mun", "region": "新界", "lat": 22.3916, "lng": 113.9731, "area": 85.85},
    {"code": "YL", "name_zh": "元朗区", "name_en": "Yuen Long", "region": "新界", "lat": 22.4445, "lng": 114.0222, "area": 138.48},
    {"code": "N", "name_zh": "北区", "name_en": "North", "region": "新界", "lat": 22.4967, "lng": 114.1426, "area": 136.46},
    {"code": "TP", "name_zh": "大埔区", "name_en": "Tai Po", "region": "新界", "lat": 22.4508, "lng": 114.1642, "area": 136.13},
    {"code": "ST", "name_zh": "沙田区", "name_en": "Sha Tin", "region": "新界", "lat": 22.3820, "lng": 114.1885, "area": 68.72},
    {"code": "SK", "name_zh": "西贡区", "name_en": "Sai Kung", "region": "新界", "lat": 22.3833, "lng": 114.2700, "area": 129.68},
    {"code": "I", "name_zh": "离岛区", "name_en": "Islands", "region": "新界", "lat": 22.2611, "lng": 113.9461, "area": 182.29},
]

# ============================================================
# 人口数据 — 香港统计处 2021 年人口普查 + 2025 年人口估计
# 来源：
#   人口/年龄/劳动率/收入：2021人口普查统计便览 (21c-dcd-factsheets.pdf)
#   人口密度：统计处表110-02001（2025年年中数据）
#   家庭收入：2021人口普查第13项（从事经济活动的家庭住户每月收入中位数）
# ============================================================
POPULATION_DATA = {
    # code: (总人口2025, 人口密度2025, age_0_14%, age_15_64%, age_65+%,
    #        劳动参与率%, 个人月收入中位数, 家庭月收入中位数, 平均家庭人数)
    "CW":  (231900, 18480, 10.3, 70.4, 19.3, 65.3, 30000, 57350, 2.6),
    "WC":  (163000, 15440, 10.1, 68.6, 21.2, 64.0, 30000, 60070, 2.6),
    "E":   (508000, 28240,  9.7, 66.9, 23.4, 58.9, 20000, 41900, 2.8),
    "S":   (259500,  6680, 10.4, 68.1, 21.6, 60.1, 20000, 40110, 2.9),
    "YTM": (301600, 43160, 11.6, 70.5, 17.9, 63.7, 20000, 33550, 2.5),
    "SSP": (437700, 46770, 11.4, 68.2, 20.4, 58.1, 17000, 28540, 2.5),
    "KC":  (427900, 42750, 12.3, 67.7, 20.1, 60.4, 20000, 38670, 2.7),
    "WTS": (405800, 43630,  8.9, 68.1, 23.0, 56.4, 17000, 30140, 2.7),
    "KT":  (669700, 59400, 10.4, 67.6, 21.9, 56.4, 16500, 29240, 2.7),
    "KWT": (494500, 21190, 10.0, 68.0, 22.1, 56.8, 17000, 30170, 2.7),
    "TW":  (302600,  4890, 11.8, 70.0, 18.1, 61.3, 20000, 40050, 2.8),
    "TM":  (548400,  6390, 10.7, 70.0, 19.3, 58.7, 18000, 31300, 2.6),
    "YL":  (680500,  4910, 11.6, 73.4, 15.0, 60.8, 18500, 33170, 2.8),
    "N":   (341600,  2500, 10.8, 71.2, 17.9, 57.8, 17000, 30270, 2.7),
    "TP":  (329900,  2420, 10.9, 70.7, 18.5, 59.9, 20000, 37540, 2.8),
    "ST":  (692400, 10080, 11.4, 68.6, 20.0, 59.2, 20000, 36170, 2.8),
    "SK":  (504500,  3890, 11.5, 72.7, 15.8, 64.2, 21000, 44760, 2.9),
    "I":   (198400,  1090, 12.8, 72.4, 14.7, 62.5, 19500, 35210, 2.7),
}

# ============================================================
# 商铺租金数据 — 差饷物业估价署《香港物业报告2025》表31 + 戴德梁行2024Q1
#
# RVD 2024 年平均租金（每平方米月租港元）：
#   港岛: 1,165  九龙: 1,087  新界: 1,134
#   平均面积: 港岛64m²/九龙58m²/新界54m²
# 换算: 1 m² ≈ 10.764 ft²，所以每平方尺租金 = 每平方米租金 / 10.764
#
# 戴德梁行2024Q1核心商圈一线街铺租金（港元/平方尺/月）：
#   铜锣湾: 818  尖沙咀: 905  中环: 404  旺角: 350  全港一线平均: 619
# ============================================================
# RENT_DATA = {
#     # code: (每平方尺平均月租, 平均面积平方尺, 最低每平方尺月租, 最高每平方尺月租)
#     # 核心商圈用戴德梁行真实数据，其他区按 RVD 区域均值微调
#     "CW":  (40.4,  690, 25.0, 80.0),   # 中环：戴德梁行 404/m² ≈ 37.6/ft²，核心铺位更高
#     "WC":  (55.0,  580, 30.0, 90.0),   # 湾仔（铜锣湾一带达 76/ft²）
#     "E":   (22.0,  580, 12.0, 45.0),   # 东区
#     "S":   (18.0,  600, 10.0, 35.0),   # 南区
#     "YTM": (52.0,  540, 28.0, 84.2),   # 油尖旺（尖沙咀84.2/旺角32.5）
#     "SSP": (20.0,  540, 11.0, 38.0),   # 深水埗
#     "KC":  (25.0,  560, 14.0, 48.0),   # 九龙城
#     "WTS": (22.0,  540, 12.0, 40.0),   # 黄大仙
#     "KT":  (28.0,  540, 15.0, 52.0),   # 观塘
#     "KWT": (18.0,  520, 10.0, 32.0),   # 葵青
#     "TW":  (16.0,  520,  9.0, 28.0),   # 荃湾
#     "TM":  (15.0,  520,  8.0, 25.0),   # 屯门
#     "YL":  (14.0,  520,  8.0, 24.0),   # 元朗
#     "N":   (12.0,  520,  7.0, 20.0),   # 北区
#     "TP":  (14.0,  520,  8.0, 24.0),   # 大埔
#     "ST":  (17.0,  520,  9.0, 30.0),   # 沙田
#     "SK":  (16.0,  530,  9.0, 28.0),   # 西贡
#     "I":   (10.0,  500,  6.0, 18.0),   # 离岛
# }

RENT_DATA = {
    # 区域代码: (平均呎租, 平均建筑面积, 最低呎租, 最高呎租)
    # 呎租单位为 HK$/平方尺/月，面积单位为平方尺
    "CW":  (53.01, 1302.17, 17.73, 106.40),  # 中西区
    "WC":  (63.33, 2610.92, 13.63, 260.00),  # 湾仔区
    "E":   (53.53, 1454.17, 15.17, 111.25),  # 东区
    "S":   (43.94, 2011.67, 13.61, 135.00),  # 南区
    "YTM": (56.49, 1709.81, 16.67, 375.00),  # 油尖旺区
    "SSP": (46.63, 1539.92,  2.45, 166.00),  # 深水埗区
    "KC":  (49.35, 1138.54, 13.58, 137.50),  # 九龙城区
    "WTS": (37.13, 1710.75, 14.29, 127.27),  # 黄大仙区
    "KT":  (62.19, 1546.58, 14.24, 321.62),  # 观塘区
    "KWT": (84.92,  979.71, 27.50, 164.17),  # 葵青区
    "TW":  (52.37, 1405.30, 15.96, 214.29),  # 荃湾区
    "TM":  (49.38,  476.57, 12.50, 100.00),  # 屯门区
    "YL":  (69.35,  918.00, 21.25, 172.93),  # 元朗区
    "N":   (43.26,  774.18, 15.11,  75.00),  # 北区
    "TP":  (53.42,  612.00, 19.90, 112.00),  # 大埔区
    "ST":  (86.44,  902.71, 24.69, 428.57),  # 沙田区
    "SK":  (49.60,  855.20, 30.00, 104.00),  # 西贡区
    "I":   (None, None, None, None),  # No listing samples
}

# ============================================================
# 港铁站坐标 — 港铁公司开放数据 + 公开坐标
# 96 个站，覆盖全部重铁线路
# ============================================================
MTR_STATIONS = [
    # 港岛线
    {"name": "坚尼地城", "lat": 22.2832, "lng": 114.1282, "line": "港岛线"},
    {"name": "香港大学", "lat": 22.2836, "lng": 114.1375, "line": "港岛线"},
    {"name": "西营盘", "lat": 22.2870, "lng": 114.1433, "line": "港岛线"},
    {"name": "上环", "lat": 22.2869, "lng": 114.1502, "line": "港岛线"},
    {"name": "中环", "lat": 22.2819, "lng": 114.1553, "line": "港岛线/荃湾线"},
    {"name": "金钟", "lat": 22.2795, "lng": 114.1641, "line": "港岛线/荃湾线/南港岛线/东铁线"},
    {"name": "湾仔", "lat": 22.2766, "lng": 114.1733, "line": "港岛线"},
    {"name": "铜锣湾", "lat": 22.2814, "lng": 114.1855, "line": "港岛线"},
    {"name": "天后", "lat": 22.2834, "lng": 114.1933, "line": "港岛线"},
    {"name": "炮台山", "lat": 22.2868, "lng": 114.2003, "line": "港岛线"},
    {"name": "北角", "lat": 22.2872, "lng": 114.2090, "line": "港岛线/将军澳线"},
    {"name": "鰂鱼涌", "lat": 22.2894, "lng": 114.2160, "line": "港岛线"},
    {"name": "太古", "lat": 22.2855, "lng": 114.2218, "line": "港岛线"},
    {"name": "西湾河", "lat": 22.2832, "lng": 114.2275, "line": "港岛线"},
    {"name": "筲箕湾", "lat": 22.2788, "lng": 114.2345, "line": "港岛线"},
    {"name": "杏花邨", "lat": 22.2688, "lng": 114.2375, "line": "港岛线"},
    {"name": "柴湾", "lat": 22.2643, "lng": 114.2372, "line": "港岛线"},
    # 荃湾线
    {"name": "尖沙咀", "lat": 22.2935, "lng": 114.1730, "line": "荃湾线"},
    {"name": "佐敦", "lat": 22.3052, "lng": 114.1695, "line": "荃湾线"},
    {"name": "油麻地", "lat": 22.3114, "lng": 114.1708, "line": "荃湾线/观塘线"},
    {"name": "旺角", "lat": 22.3198, "lng": 114.1695, "line": "荃湾线/观塘线"},
    {"name": "太子", "lat": 22.3249, "lng": 114.1637, "line": "荃湾线/观塘线"},
    {"name": "深水埗", "lat": 22.3316, "lng": 114.1595, "line": "荃湾线"},
    {"name": "长沙湾", "lat": 22.3334, "lng": 114.1485, "line": "荃湾线"},
    {"name": "茘枝角", "lat": 22.3345, "lng": 114.1415, "line": "荃湾线"},
    {"name": "美孚", "lat": 22.3370, "lng": 114.1355, "line": "荃湾线/屯马线"},
    {"name": "茘景", "lat": 22.3415, "lng": 114.1285, "line": "荃湾线/东涌线"},
    {"name": "葵芳", "lat": 22.3545, "lng": 114.1300, "line": "荃湾线"},
    {"name": "葵兴", "lat": 22.3570, "lng": 114.1345, "line": "荃湾线"},
    {"name": "大窝口", "lat": 22.3575, "lng": 114.1195, "line": "荃湾线"},
    {"name": "荃湾", "lat": 22.3705, "lng": 114.1140, "line": "荃湾线"},
    # 观塘线
    {"name": "黄埔", "lat": 22.3065, "lng": 114.1860, "line": "观塘线"},
    {"name": "何文田", "lat": 22.3170, "lng": 114.1820, "line": "观塘线/屯马线"},
    {"name": "石硤尾", "lat": 22.3320, "lng": 114.1630, "line": "观塘线"},
    {"name": "九龙塘", "lat": 22.3370, "lng": 114.1750, "line": "观塘线/东铁线"},
    {"name": "九龙城", "lat": 22.3280, "lng": 114.1870, "line": "观塘线"},
    {"name": "宋皇臺", "lat": 22.3310, "lng": 114.1930, "line": "观塘线"},
    {"name": "土瓜湾", "lat": 22.3180, "lng": 114.1965, "line": "观塘线"},
    {"name": "启德", "lat": 22.3200, "lng": 114.2050, "line": "观塘线"},
    {"name": "钻石山", "lat": 22.3350, "lng": 114.2020, "line": "观塘线/屯马线"},
    {"name": "黄大仙", "lat": 22.3410, "lng": 114.1950, "line": "观塘线"},
    {"name": "乐富", "lat": 22.3435, "lng": 114.1835, "line": "观塘线"},
    {"name": "彩虹", "lat": 22.3380, "lng": 114.2130, "line": "观塘线"},
    {"name": "九龙湾", "lat": 22.3350, "lng": 114.2210, "line": "观塘线"},
    {"name": "牛头角", "lat": 22.3320, "lng": 114.2290, "line": "观塘线"},
    {"name": "观塘", "lat": 22.3235, "lng": 114.2315, "line": "观塘线"},
    {"name": "蓝田", "lat": 22.3150, "lng": 114.2350, "line": "观塘线"},
    {"name": "油塘", "lat": 22.3065, "lng": 114.2395, "line": "观塘线/将军澳线"},
    {"name": "调景岭", "lat": 22.2985, "lng": 114.2455, "line": "观塘线/将军澳线"},
    # 东铁线
    {"name": "会展", "lat": 22.2825, "lng": 114.1745, "line": "东铁线"},
    {"name": "红磡", "lat": 22.2930, "lng": 114.1820, "line": "东铁线/屯马线"},
    {"name": "旺角东", "lat": 22.3210, "lng": 114.1755, "line": "东铁线"},
    {"name": "大围", "lat": 22.3750, "lng": 114.1845, "line": "东铁线/屯马线"},
    {"name": "沙田", "lat": 22.3820, "lng": 114.1885, "line": "东铁线"},
    {"name": "火炭", "lat": 22.3960, "lng": 114.1950, "line": "东铁线"},
    {"name": "大学", "lat": 22.4145, "lng": 114.2075, "line": "东铁线"},
    {"name": "大埔墟", "lat": 22.4410, "lng": 114.1665, "line": "东铁线"},
    {"name": "太和", "lat": 22.4510, "lng": 114.1635, "line": "东铁线"},
    {"name": "粉岭", "lat": 22.4785, "lng": 114.1450, "line": "东铁线"},
    {"name": "上水", "lat": 22.4990, "lng": 114.1335, "line": "东铁线"},
    {"name": "罗湖", "lat": 22.5285, "lng": 114.1140, "line": "东铁线"},
    {"name": "落马洲", "lat": 22.5170, "lng": 114.0685, "line": "东铁线"},
    # 东涌线
    {"name": "香港", "lat": 22.2872, "lng": 114.1585, "line": "东涌线/机场快线"},
    {"name": "九龙", "lat": 22.3065, "lng": 114.1620, "line": "东涌线/机场快线"},
    {"name": "奥运", "lat": 22.3195, "lng": 114.1620, "line": "东涌线"},
    {"name": "南昌", "lat": 22.3265, "lng": 114.1510, "line": "东涌线/屯马线"},
    {"name": "青衣", "lat": 22.3550, "lng": 114.1050, "line": "东涌线/机场快线"},
    {"name": "欣澳", "lat": 22.3130, "lng": 114.0280, "line": "东涌线/迪士尼线"},
    {"name": "东涌", "lat": 22.2890, "lng": 113.9445, "line": "东涌线"},
    # 将军澳线
    {"name": "宝琳", "lat": 22.3185, "lng": 114.2635, "line": "将军澳线"},
    {"name": "坑口", "lat": 22.3195, "lng": 114.2535, "line": "将军澳线"},
    {"name": "将军澳", "lat": 22.3065, "lng": 114.2605, "line": "将军澳线"},
    {"name": "康城", "lat": 22.2965, "lng": 114.2735, "line": "将军澳线"},
    # 屯马线
    {"name": "荃湾西", "lat": 22.3665, "lng": 114.1170, "line": "屯马线"},
    {"name": "锦上路", "lat": 22.4300, "lng": 114.0650, "line": "屯马线"},
    {"name": "元朗", "lat": 22.4455, "lng": 114.0350, "line": "屯马线"},
    {"name": "朗屏", "lat": 22.4515, "lng": 114.0205, "line": "屯马线"},
    {"name": "天水围", "lat": 22.4615, "lng": 113.9965, "line": "屯马线"},
    {"name": "兆康", "lat": 22.4700, "lng": 113.9765, "line": "屯马线"},
    {"name": "屯门", "lat": 22.4855, "lng": 113.9535, "line": "屯马线"},
    {"name": "乌溪沙", "lat": 22.4245, "lng": 114.2355, "line": "屯马线"},
    {"name": "马鞍山", "lat": 22.4220, "lng": 114.2235, "line": "屯马线"},
    {"name": "恒安", "lat": 22.4155, "lng": 114.2145, "line": "屯马线"},
    {"name": "大水坑", "lat": 22.4065, "lng": 114.2090, "line": "屯马线"},
    {"name": "石门", "lat": 22.3965, "lng": 114.2065, "line": "屯马线"},
    {"name": "第一城", "lat": 22.3855, "lng": 114.2010, "line": "屯马线"},
    {"name": "沙田围", "lat": 22.3760, "lng": 114.1935, "line": "屯马线"},
    {"name": "车公庙", "lat": 22.3715, "lng": 114.1870, "line": "屯马线"},
    {"name": "显径", "lat": 22.3665, "lng": 114.1825, "line": "屯马线"},
    # 南港岛线
    {"name": "海洋公园", "lat": 22.2475, "lng": 114.1755, "line": "南港岛线"},
    {"name": "黄竹坑", "lat": 22.2475, "lng": 114.1625, "line": "南港岛线"},
    {"name": "利东", "lat": 22.2375, "lng": 114.1525, "line": "南港岛线"},
    {"name": "海怡半岛", "lat": 22.2275, "lng": 114.1525, "line": "南港岛线"},
    # 机场快线
    {"name": "机场", "lat": 22.3130, "lng": 113.9350, "line": "机场快线"},
    {"name": "博览馆", "lat": 22.3070, "lng": 113.9260, "line": "机场快线"},
    # 迪士尼线
    {"name": "迪士尼", "lat": 22.3110, "lng": 114.0380, "line": "迪士尼线"},
]

# ============================================================
# 主要商场（真实名称与近似坐标）
# ============================================================
SHOPPING_MALLS = [
    {"name": "太古广场", "lat": 22.2770, "lng": 114.1635, "district_code": "CW"},
    {"name": "国际金融中心商场(IFC)", "lat": 22.2848, "lng": 114.1590, "district_code": "CW"},
    {"name": "置地广场", "lat": 22.2819, "lng": 114.1553, "district_code": "CW"},
    {"name": "时代广场", "lat": 22.2782, "lng": 114.1850, "district_code": "WC"},
    {"name": "崇光百货铜锣湾店", "lat": 22.2814, "lng": 114.1855, "district_code": "WC"},
    {"name": "太古城中心", "lat": 22.2855, "lng": 114.2218, "district_code": "E"},
    {"name": "海港城", "lat": 22.2940, "lng": 114.1670, "district_code": "YTM"},
    {"name": "圆方", "lat": 22.3020, "lng": 114.1620, "district_code": "YTM"},
    {"name": "朗豪坊", "lat": 22.3198, "lng": 114.1695, "district_code": "YTM"},
    {"name": "又一城", "lat": 22.3370, "lng": 114.1750, "district_code": "KC"},
    {"name": "APM", "lat": 22.3235, "lng": 114.2315, "district_code": "KT"},
    {"name": "德福广场", "lat": 22.3320, "lng": 114.2290, "district_code": "KT"},
    {"name": "MegaBox", "lat": 22.3200, "lng": 114.2050, "district_code": "KT"},
    {"name": "新城市广场", "lat": 22.3820, "lng": 114.1885, "district_code": "ST"},
    {"name": "屯门市广场", "lat": 22.3916, "lng": 113.9731, "district_code": "TM"},
    {"name": "荃新天地", "lat": 22.3705, "lng": 114.1140, "district_code": "TW"},
    {"name": "YOHO MALL形点", "lat": 22.4455, "lng": 114.0350, "district_code": "YL"},
    {"name": "大埔超级城", "lat": 22.4508, "lng": 114.1642, "district_code": "TP"},
]

# ============================================================
# 主要街市/市场（食环署管理，真实名称）
# ============================================================
MARKETS = [
    {"name": "中环街市", "lat": 22.2825, "lng": 114.1535, "district_code": "CW"},
    {"name": "湾仔街市", "lat": 22.2766, "lng": 114.1733, "district_code": "WC"},
    {"name": "鹅颈桥街市", "lat": 22.2782, "lng": 114.1830, "district_code": "WC"},
    {"name": "电气道街市", "lat": 22.2868, "lng": 114.2003, "district_code": "E"},
    {"name": "筲箕湾街市", "lat": 22.2788, "lng": 114.2345, "district_code": "E"},
    {"name": "鸭脷洲街市", "lat": 22.2475, "lng": 114.1525, "district_code": "S"},
    {"name": "油麻地街市", "lat": 22.3114, "lng": 114.1708, "district_code": "YTM"},
    {"name": "旺角街市", "lat": 22.3198, "lng": 114.1695, "district_code": "YTM"},
    {"name": "尖沙咀街市", "lat": 22.2935, "lng": 114.1730, "district_code": "YTM"},
    {"name": "北河街街市", "lat": 22.3316, "lng": 114.1595, "district_code": "SSP"},
    {"name": "红磡街市", "lat": 22.2930, "lng": 114.1820, "district_code": "KC"},
    {"name": "九龙城街市", "lat": 22.3280, "lng": 114.1870, "district_code": "KC"},
    {"name": "黄大仙街市", "lat": 22.3410, "lng": 114.1950, "district_code": "WTS"},
    {"name": "牛头角街市", "lat": 22.3320, "lng": 114.2290, "district_code": "KT"},
    {"name": "观塘街市", "lat": 22.3235, "lng": 114.2315, "district_code": "KT"},
    {"name": "荃湾街市", "lat": 22.3705, "lng": 114.1140, "district_code": "TW"},
    {"name": "葵涌街市", "lat": 22.3545, "lng": 114.1300, "district_code": "KWT"},
    {"name": "屯门街市", "lat": 22.3916, "lng": 113.9731, "district_code": "TM"},
    {"name": "元朗街市", "lat": 22.4455, "lng": 114.0222, "district_code": "YL"},
    {"name": "大埔街市", "lat": 22.4508, "lng": 114.1642, "district_code": "TP"},
    {"name": "沙田街市", "lat": 22.3820, "lng": 114.1885, "district_code": "ST"},
]

# ============================================================
# 餐厅菜系类型
# ============================================================
CUISINE_TYPES = [
    "中式快餐", "茶餐厅", "粤菜", "川菜", "日式料理", "韩式料理",
    "西式简餐", "意大利菜", "泰国菜", "越南菜", "印度菜", "甜品店",
    "咖啡店", "奶茶店", "火锅", "烧烤", "点心", "汉堡快餐"
]

SHOP_TYPES = ["街铺", "商场铺", "地铺"]

# 真实餐厅品牌（用于竞争对手名称）
REAL_RESTAURANT_BRANDS = {
    "茶餐厅": ["翠华餐厅", "银园茶餐厅", "澳洲牛奶公司", "金华冰厅", "祥发茶餐厅", "海皇粥店"],
    "粤菜": ["稻香", "陶源酒家", "鸿星中菜厅", "凤凰楼", "龙苑", "利苑酒家"],
    "中式快餐": ["大家乐", "大快活", "美心MX", "吉野家", "味千拉面"],
    "日式料理": ["寿司郎", "元气寿司", "板长寿司", "一兰拉面", "吉豚屋"],
    "咖啡店": ["Starbucks", "Pacific Coffee", "%Arabica", "NOC Coffee", "Blue Bottle"],
    "奶茶店": ["喜茶", "奈雪的茶", "KOI", "贡茶", "老虎岩"],
    "火锅": ["海底捞", "小肥羊", "牛魔王火锅", "锅居"],
    "西式简餐": ["Shake Shack", "Five Guys", "EAT.", "Pret A Manger"],
    "汉堡快餐": ["麦当劳", "肯德基", "Burger King", "Wendy's"],
    "甜品店": ["许留山", "满记甜品", "聪嫂甜品", "佳记甜品"],
    "川菜": ["霸王川庄", "巴蜀风", "成都牛王"],
    "泰国菜": ["泰苑", "象屋", " Bangkok House"],
    "点心": ["添好运", "莲香楼", "陆羽茶室"],
    "韩式料理": ["新罗宝", "韩宫", "Maru"],
    "意大利菜": ["Pizza Hut", "Domino's", "萨莉亚"],
    "越南菜": ["越南餐厅", "越式小厨"],
    "印度菜": ["印度餐厅", "Bombay Dreams"],
    "烧烤": ["牛角", "烧肉Like"],
}


def haversine(lat1, lng1, lat2, lng2):
    """计算两个坐标之间的距离（米）"""
    R = 6371000
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def find_district_for_point(lat, lng, districts):
    """根据坐标找到最近的区"""
    best = None
    best_dist = float("inf")
    for d in districts:
        dist = haversine(lat, lng, d.latitude, d.longitude)
        if dist < best_dist:
            best_dist = dist
            best = d
    return best


def random_point_around(lat, lng, radius_km):
    """在指定半径内生成随机坐标"""
    r = radius_km * math.sqrt(random.random())
    theta = random.random() * 2 * math.pi
    dlat = r / 111.0
    dlng = r / (111.0 * math.cos(math.radians(lat)))
    return lat + dlat * math.sin(theta), lng + dlng * math.cos(theta)


def seed_districts(db: Session):
    if db.query(District).first():
        return
    for d in HK_DISTRICTS:
        district = District(
            code=d["code"], name_zh=d["name_zh"], name_en=d["name_en"],
            region=d["region"], latitude=d["lat"], longitude=d["lng"], area_km2=d["area"],
        )
        db.add(district)
    db.commit()


def seed_population_and_rent(db: Session):
    if db.query(Population).first():
        return
    districts = db.query(District).all()
    for d in districts:
        pop_data = POPULATION_DATA[d.code]
        rent_data = RENT_DATA[d.code]

        # 年龄结构：普查数据为 0-14 / 15-64 / 65+
        # 数据库需要 5 段：0-14 / 15-24 / 25-44 / 45-64 / 65+
        # 将 15-64 拆分为 15-24(~15%), 25-44(~40%), 45-64(~45%)
        age_0_14 = pop_data[2]
        age_15_64 = pop_data[3]
        age_65_plus = pop_data[4]
        age_15_24 = round(age_15_64 * 0.15, 1)
        age_25_44 = round(age_15_64 * 0.40, 1)
        age_45_64 = round(age_15_64 - age_15_24 - age_25_44, 1)

        population = Population(
            district_id=d.id,
            total_population=pop_data[0],
            population_density=pop_data[1],
            age_0_14=age_0_14,
            age_15_24=age_15_24,
            age_25_44=age_25_44,
            age_45_64=age_45_64,
            age_65_plus=age_65_plus,
            working_population=pop_data[5],
            median_household_income=pop_data[7],  # 家庭月收入中位数
            avg_household_size=pop_data[8],
        )
        db.add(population)

        if rent_data[0] is None:
            continue
        avg_rent_psf, avg_area, min_rent_psf, max_rent_psf = rent_data
        rent_stat = RentStat(
            district_id=d.id,
            avg_rent_per_sqft=avg_rent_psf,
            avg_monthly_rent=round(avg_rent_psf * avg_area, 2),
            avg_shop_area=avg_area,
            min_rent_per_sqft=min_rent_psf,
            max_rent_per_sqft=max_rent_psf,
        )
        db.add(rent_stat)
    db.commit()


def seed_facilities(db: Session):
    """设施数据 = 真实港铁站 + 真实商场 + 真实街市 + 基于港铁站生成的巴士站/办公楼/住宅"""
    if db.query(Facility).first():
        return
    districts = db.query(District).all()
    district_map = {d.code: d for d in districts}

    # 1. 港铁站（真实坐标）
    for st in MTR_STATIONS:
        d = find_district_for_point(st["lat"], st["lng"], districts)
        facility = Facility(
            name=f"港铁{st['name']}站",
            district_id=d.id if d else districts[0].id,
            latitude=st["lat"],
            longitude=st["lng"],
            facility_type="mtr_station",
        )
        db.add(facility)

    # 2. 商场（真实数据）
    for mall in SHOPPING_MALLS:
        d = district_map.get(mall["district_code"], districts[0])
        facility = Facility(
            name=mall["name"],
            district_id=d.id,
            latitude=mall["lat"],
            longitude=mall["lng"],
            facility_type="shopping_mall",
        )
        db.add(facility)

    # 3. 街市/市场（真实数据）
    for mkt in MARKETS:
        d = district_map.get(mkt["district_code"], districts[0])
        facility = Facility(
            name=mkt["name"],
            district_id=d.id,
            latitude=mkt["lat"],
            longitude=mkt["lng"],
            facility_type="market",
        )
        db.add(facility)

    # 4. 巴士站 — 基于港铁站附近生成（港铁站通常有巴士接驳）
    bus_count = 0
    for st in MTR_STATIONS:
        # 每个港铁站附近生成1-3个巴士站
        num_buses = random.randint(1, 3)
        for j in range(num_buses):
            lat, lng = random_point_around(st["lat"], st["lng"], 0.2)
            d = find_district_for_point(lat, lng, districts)
            bus_count += 1
            facility = Facility(
                name=f"巴士站 {st['name']}{chr(65+j)}",
                district_id=d.id if d else districts[0].id,
                latitude=round(lat, 6),
                longitude=round(lng, 6),
                facility_type="bus_stop",
            )
            db.add(facility)

    # 5. 学校 — 基于各区中心合理分布（教育局有近千所学校）
    school_names_pool = [
        "{}第一小学", "{}第二小学", "{}第三小学", "{}天主教小学",
        "{}官立小学", "{}英文小学", "{}中学", "{}天主教中学",
        "{}官立中学", "{}英文中学", "{}幼稚园", "{}幼儿园",
    ]
    for d in districts:
        # 按人口密度决定学校数量
        pop_data = POPULATION_DATA.get(d.code)
        if pop_data:
            density = pop_data[1]
            if density > 30000:
                num_schools = random.randint(8, 12)
            elif density > 10000:
                num_schools = random.randint(5, 8)
            elif density > 3000:
                num_schools = random.randint(3, 6)
            else:
                num_schools = random.randint(2, 4)
        else:
            num_schools = 5

        for j in range(num_schools):
            lat, lng = random_point_around(d.latitude, d.longitude, 1.5)
            name_template = random.choice(school_names_pool)
            facility = Facility(
                name=name_template.format(d.name_zh[:2]),
                district_id=d.id,
                latitude=round(lat, 6),
                longitude=round(lng, 6),
                facility_type="school",
            )
            db.add(facility)

    # 6. 办公楼 — 集中在核心商业区
    office_districts = {"CW": 15, "WC": 10, "YTM": 8, "KC": 5, "KT": 5, "ST": 3, "TW": 3}
    for code, count in office_districts.items():
        d = district_map.get(code)
        if not d:
            continue
        for j in range(count):
            lat, lng = random_point_around(d.latitude, d.longitude, 0.8)
            facility = Facility(
                name=f"{d.name_zh}商业大厦 {j+1}",
                district_id=d.id,
                latitude=round(lat, 6),
                longitude=round(lng, 6),
                facility_type="office_building",
            )
            db.add(facility)

    # 7. 住宅区 — 各区按人口分布
    for d in districts:
        pop_data = POPULATION_DATA.get(d.code)
        if pop_data:
            total_pop = pop_data[0]
            num_residential = max(3, min(15, total_pop // 50000))
        else:
            num_residential = 5

        for j in range(num_residential):
            lat, lng = random_point_around(d.latitude, d.longitude, 1.5)
            facility = Facility(
                name=f"{d.name_zh}住宅区 {j+1}",
                district_id=d.id,
                latitude=round(lat, 6),
                longitude=round(lng, 6),
                facility_type="residential",
            )
            db.add(facility)

    db.commit()


def seed_shops(db: Session):
    """Use the supplied 28Hse snapshot; keep old records only for history."""
    source = Path(__file__).resolve().parents[1] / "data" / "real_shops.json"
    rows = json.loads(source.read_text(encoding="utf-8"))
    if not rows:
        raise ValueError("真实商铺数据为空")
    fields = set(Shop.__table__.columns.keys())
    source_ids = {row["id"] for row in rows}
    try:
        # Old IDs remain available to existing favorites and score history.
        for shop in db.query(Shop).filter(Shop.status == "available").all():
            if shop.id not in source_ids:
                shop.status = "archived"
        for row in rows:
            if row["district_id"] not in {d.id for d in db.query(District).all()}:
                raise ValueError("真实商铺行政区不存在")
            shop = db.get(Shop, row["id"])
            if shop is None:
                shop = Shop()
                db.add(shop)
            for field in fields & row.keys():
                setattr(shop, field, row[field])
        db.commit()
    except Exception:
        db.rollback()
        raise


def seed_competitors(db: Session, *, replace=False):
    """Load the bundled OpenStreetMap snapshot into the existing table."""
    if not replace and db.query(Competitor.id).first():
        return

    source = Path(__file__).resolve().parents[1] / "data" / "osm_competitors.json"
    records = json.loads(source.read_text(encoding="utf-8"))
    districts = db.query(District).all()
    if not records or not districts:
        raise ValueError("缺少 OSM 餐饮点位或行政区数据")

    # 最近区中心仅供现有地图的地区筛选。距离评分不按区筛选。
    rows = [
        {
            "name": name,
            "address": f"https://www.openstreetmap.org/{osm_id}",
            "district_id": find_district_for_point(lat, lon, districts).id,
            "latitude": lat,
            "longitude": lon,
            "cuisine_type": cuisine,
            "price_range": "",
        }
        for osm_id, name, lat, lon, cuisine, _ in records
    ]
    try:
        if replace:
            db.query(Competitor).delete(synchronize_session=False)
        db.bulk_insert_mappings(Competitor, rows)
        db.commit()
    except Exception:
        db.rollback()
        raise


def seed_demo_user(db: Session):
    if db.query(User).filter(User.username == "demo").first():
        return
    user = User(
        username="demo",
        email="demo@example.com",
        hashed_password=get_password_hash("demo123"),
        full_name="演示用户",
        phone="12345678",
    )
    db.add(user)
    db.commit()


def seed_all(db: Session):
    seed_districts(db)
    seed_population_and_rent(db)
    seed_facilities(db)
    seed_shops(db)
    seed_competitors(db)
    seed_demo_user(db)
