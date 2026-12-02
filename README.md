# 香港餐饮选址平台

基于 Python + FastAPI + SQLAlchemy + Leaflet.js 的餐饮选址 Web 应用，支持地图搜索、人口/租金/设施数据分析以及智能选址评分。

## 功能模块

1. **用户管理**：注册、登录、个人资料、我的选址项目、收藏地点、搜索历史
2. **选址项目**：创建项目，设定餐饮类型、目标区域、租金预算、面积、目标客户等
3. **地图搜索**：香港18区候选商铺、竞争对手、交通设施、商业设施可视化
4. **人口分析**：各区人口、密度、年龄分布、收入等数据
5. **租金分析**：各区租金水平、面积段租金、预算与市场租金比较
6. **周边设施**：地铁站、巴士站、学校、办公楼、商场、住宅区等分布
7. **智能评分**：100分制综合评分（人口25%、交通20%、竞争20%、租金20%、设施15%）

## 技术栈

- 后端：FastAPI + SQLAlchemy + SQLite
- 前端：Jinja2 + Tailwind CSS + Leaflet.js + Chart.js
- 认证：JWT + bcrypt
- 地图：OpenStreetMap（无需 API Key）

## 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 启动服务
python main.py

# 3. 访问
http://localhost:8000

# 演示账号
demo / demo123
```

## 项目结构

```
.
├── main.py                 # 应用入口
├── requirements.txt        # Python 依赖
├── config.py               # 配置
├── app/
│   ├── database.py         # 数据库连接
│   ├── models.py           # ORM 模型
│   ├── schemas.py          # Pydantic 模型
│   ├── auth.py             # JWT 认证
│   ├── seed_data.py        # 香港18区模拟数据
│   ├── scoring.py          # 智能评分算法
│   ├── pages_router.py     # 页面路由
│   └── routers/            # API 路由
├── templates/              # HTML 模板
└── static/                 # CSS/JS 静态资源
```

## API 文档

启动后访问：http://localhost:8000/docs

## 说明

- 数据为模拟数据，仅供演示参考
- 地图使用 OpenStreetMap，无需额外 API Key
- 评分算法与权重可在 `app/scoring.py` 中调整
