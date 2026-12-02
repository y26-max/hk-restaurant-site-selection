# Hong Kong Restaurant Site Selection Platform

A full-stack web application for exploring and comparing potential restaurant locations across Hong Kong's 18 districts. The platform combines rental listings, demographic references, restaurant locations, and nearby facilities in an interactive map and an explainable scoring workflow.

Developed as an academic project, with platform implementation completed independently using AI-assisted development with OpenAI Codex.

## Features

- **Project-based search** - specify cuisine, district, monthly rental budget, and floor-area requirements.
- **Interactive maps** - explore candidate premises, restaurants, transport stops, and surrounding amenities with Leaflet.js.
- **District analysis** - review population, density, income, age structure, and rental indicators.
- **Configurable site scoring** - compare five dimensions and adjust their weights to reflect project priorities.
- **Explainable reports** - download HTML reports showing observed inputs, scoring rules, and component scores.
- **User workspace** - registration, login, saved projects, favourites, and search history.
- **Input safeguards** - validate weights and handle insufficient rental comparables explicitly.

## Screenshots

### Map Search
Explore candidate premises, restaurants, transport stops, and nearby amenities in Central and Western District.

<img width="1920" height="1016" alt="download" src="https://github.com/user-attachments/assets/e4602075-4a7f-4e47-b51f-e622d2c507b7" />

### Site Scoring
Rank candidate premises for a Chinese fast food project with a HK$200,000 monthly rent budget and 200–1,500 sq ft area range. The example assigns weights of 35% to population and 20% to each other factor, except amenities at 5%.

<img width="1920" height="1020" alt="download" src="https://github.com/user-attachments/assets/3703df70-fc6d-4d67-bba8-fcdd3070a8d0" />

### Score Report
Review the top-ranked site’s overall score, component scores, observed data, and scoring rules.

<img width="1920" height="1010" alt="download" src="https://github.com/user-attachments/assets/ebd40b07-20f9-46c2-9fb4-973c3d9af63a" />
<img width="1920" height="910" alt="download" src="https://github.com/user-attachments/assets/5a677950-2f4e-463e-957b-54da869f6f44" />
<img width="1920" height="910" alt="download" src="https://github.com/user-attachments/assets/e41d5e66-461e-4309-a0b8-a7b3c40300dc" />
<img width="1920" height="910" alt="download" src="https://github.com/user-attachments/assets/5b6cbd12-294b-422f-aba3-0d431f5a0698" />
<img width="1920" height="910" alt="download" src="https://github.com/user-attachments/assets/be7dd107-05f9-4ec3-879d-9626d79b8151" />
<img width="1920" height="910" alt="download" src="https://github.com/user-attachments/assets/9c0b4ec1-d43f-40bb-9d06-f060252a152c" />
<img width="1920" height="910" alt="download" src="https://github.com/user-attachments/assets/aba63478-22f0-4cf0-af24-28d692218b0e" />

## User Workflow

1. Register or sign in.
2. Create a project with cuisine, location, budget, and area preferences.
3. Explore candidate premises and nearby features on the map.
4. Evaluate sites with the default weights or a custom weighting scheme.
5. Compare component scores and inspect the supporting data.
6. Save preferred locations and download a score report.

## Technology Stack

| Layer | Technologies |
| --- | --- |
| Backend | Python, FastAPI, Pydantic |
| Database | SQLite, SQLAlchemy |
| Frontend | Jinja2, Tailwind CSS, JavaScript |
| Maps and charts | Leaflet.js, OpenStreetMap, Chart.js |
| Authentication | JWT, bcrypt |

## Data Sources and Preparation

| Dataset | Source and preparation | Role |
| --- | --- | --- |
| Commercial rental listings | 28Hse listings, cleaned and standardised for monthly rent and floor area | Candidate sites and rent comparisons |
| Address coordinates | Hong Kong Address Lookup Service (ALS) | Geocoding and district assignment |
| Restaurants and facilities | Hong Kong OpenStreetMap extract, with coordinate extraction and deduplication | Competition, transport, and amenity analysis |
| District demographics | Census and Statistics Department references, including 2021 Census indicators and 2025 population/density references documented in the source code | Population, income, and age matching |

The presentation records **626 initially collected shop listings**. Cleaning, deduplication, geocoding, and availability filtering produce smaller analysis datasets. Counts depend on the processing stage and snapshot; the bundled data files determine what is available in a local run.

Processing includes standardising rent and area, calculating monthly rent per square foot, assigning points to districts, and grouping restaurant records into cuisine categories. Proximity calculations use geographic coordinates and straight-line distance.

Data snapshots combine different reference periods. Seed routines also contain fallback/demo data paths, so the provenance of each layer should be checked before interpreting a deployment as fully observed data. Listing availability reflects the collected snapshot.

## Scoring Methodology

### Overall Score

Each dimension has a raw maximum of **20 points**. The current implementation uses equal default weights.

| Dimension | Default contribution |
| --- | --- |
| Population and potential customers | 20 points |
| Transport accessibility | 20 points |
| Competition environment | 20 points |
| Rent and costs | 20 points |
| Nearby amenities | 20 points |
| **Total** | **100 points** |

Users may provide five weights between 0 and 100 that sum to 100. Each contribution is rescaled from its raw score.

```text
Dimension contribution = (raw dimension score / 20) * selected weight
Overall score = sum of the five dimension contributions
```

The sections below describe raw scores before custom weighting.

### 1. Population and Potential Customers

Three components each contribute one third of the 20-point dimension.

**Population density and household income**

District values are weighted by restaurant counts for the selected cuisine to construct Q25, Q50, and Q75 reference values. A district receives the full component score when its value falls within the Q25-Q75 interval. Values outside the interval receive a declining score.

```text
Score = M / (1 + d / s)
M = component maximum
 d = absolute logarithmic deviation from the nearest interval boundary
 s = ln(Q75 / Q25), with a fallback scale when the bounds coincide
```

**Age structure**

A cuisine-weighted reference profile is compared with the district's shares for ages 0-14, 15-24, 25-64, and 65+.

```text
Similarity = 1 - sum(abs(actual percentage - reference percentage)) / 200
Age score = similarity * component maximum
```

These references describe observed restaurant distribution patterns and district demographics. Their usefulness for predicting business outcomes requires separate validation.

### 2. Transport Accessibility

Four components contribute up to five points each.

- Number of MTR stations within 500 metres.
- Number of bus stops within 500 metres.
- Distance to the nearest MTR station.
- Distance to the nearest bus stop.

Count scores use separate maxima from eligible candidate premises.

```text
Count score = min(site count / candidate-sample maximum, 1) * 5
```

A zero reference maximum yields zero count points. Distance scores use unrounded straight-line distances.

| Nearest-stop distance | Points |
| --- | --- |
| Below 100 m | 5 |
| 100 m to below 300 m | 4 |
| 300 m to below 500 m | 3 |
| 500 m to below 800 m | 2 |
| 800 m to 1,000 m inclusive | 1 |
| Above 1,000 m or unavailable | 0 |

### 3. Competition Environment

**Same-cuisine competition - up to 12 points**

Count same-cuisine restaurants within 500 metres. Quartiles are calculated from positive counts among eligible candidate premises using the nearest-rank method. Semicolon-separated cuisine tags are matched as complete categories.

| Same-cuisine count n | Points |
| --- | --- |
| n = 0 | 12 |
| 0 < n <= Q25 | 9 |
| Q25 < n <= Q50 | 6 |
| Q50 < n <= Q75 | 3 |
| n > Q75 | 0 |

**Other-cuisine clusters - up to 8 points**

Count all restaurants within 1 km and subtract same-cuisine restaurants within that radius. Compare the result with stored cuisine-specific thresholds.

| Other-cuisine count n | Points |
| --- | --- |
| n = 0 | 0 |
| 0 < n <= Q25 | 2 |
| Q25 < n <= Q50 | 4 |
| Q50 < n <= Q75 | 6 |
| n > Q75 | 8 |

The implemented boundary rule gives six points at exactly Q75 and eight above Q75. This resolves the overlapping boundary labels in the presentation.

### 4. Rent and Costs

**Budget fit - up to 10 points**

Let r be monthly asking rent divided by the user's monthly budget.

```text
r <= 0.8        -> 10
0.8 < r <= 1.0  -> 10 - ((r - 0.8) / 0.2) * 2
1.0 < r <= 1.2  -> 8 - ((r - 1.0) / 0.2) * 8
r > 1.2         -> 0
```

For example, rent at 90%, 100%, 110%, and 120% of budget earns 9, 8, 4, and 0 points respectively.

**Relative asking rent - up to 10 points**

Comparable premises must be available in the same district, exclude the subject property, have positive rent and floor area, and fall within 70%-130% of its area. Their median monthly rent per square foot forms the benchmark, independently of the user's search budget.

```text
t = subject rent per square foot / comparable median
Score = clamp(10 * (1.2 - t) / 0.4, 0, 10)
```

Fewer than five comparables, or an invalid subject area, produces a neutral five-point fallback with an explanatory status. Asking rents represent advertised prices.

### 5. Nearby Amenities

Count office buildings, educational facilities, shopping malls, and residential features within 500 metres. Each category contributes up to five points.

```text
Category score = min(site count / category Q75, 1) * 5
```

References are calculated from eligible candidate premises. If Q75 is zero but positive counts exist, use the sample maximum. If every count is zero or the sample is empty, award zero points.

## Local Setup

Use a Python environment compatible with the pinned dependencies in `requirements.txt`. Run commands from the project root.

```bash
python -m venv .venv
```

Activate the environment on Windows PowerShell.

```powershell
.\.venv\Scripts\Activate.ps1
```

Or on macOS/Linux.

```bash
source .venv/bin/activate
```

Install dependencies and start the application.

```bash
python -m pip install -r requirements.txt
python main.py
```

Open the application at http://localhost:8000 and interactive API documentation at http://localhost:8000/docs.

Keep the required JSON reference files under `data/` and create the directory if necessary. Startup creates database tables and runs the seed routines. The local demo account is `demo` / `demo123`.

For deployment, configure a private `SECRET_KEY` through environment settings, review debug and CORS settings, and remove demo access. Keep `.env`, account databases, and personal records out of public repository uploads.

## Project Structure

```text
.
|-- main.py                    # FastAPI application and startup
|-- config.py                  # Application settings
|-- requirements.txt           # Python dependencies
|-- app/
|   |-- database.py            # Database engine and sessions
|   |-- models.py              # SQLAlchemy models
|   |-- schemas.py             # Request and response schemas
|   |-- auth.py                # Authentication helpers
|   |-- seed_data.py           # Dataset loading and seed routines
|   |-- scoring.py             # Scoring orchestration
|   |-- population_density.py  # Density matching
|   |-- income_match.py        # Income matching
|   |-- age_structure.py       # Age-profile matching
|   |-- rent_scoring.py        # Budget and comparable-rent rules
|   |-- score_report.py        # Explainable HTML reports
|   |-- pages_router.py        # Page routes
|   `-- routers/               # API endpoints
|-- data/                      # Reference JSON files and local database
|-- templates/                 # Jinja2 page templates
`-- static/                    # JavaScript and CSS
```

## Interpretation and Limitations

- Scores support comparison under explicitly chosen rules and weights. Profitability and recommendation accuracy have not been established through outcome validation.
- Straight-line proximity can differ from walking routes and travel times.
- District demographics aggregate neighbourhood variation; OSM coverage and cuisine tags may be incomplete.
- Candidate-relative transport, competition, and amenity benchmarks may change when filters or data snapshots change.
- Fallback values indicate limited evidence and should be read with their report explanations.
- This README was checked against the supplied presentation and source code. A clean-install execution test remains to be completed.

## Data Attribution

- Rental listing source: 28Hse.
- Geocoding source: Hong Kong Address Lookup Service.
- Demographic references: Hong Kong Census and Statistics Department.
- Map and point-of-interest data: OpenStreetMap contributors, https://www.openstreetmap.org/copyright.

Check the applicable source terms before redistributing collected datasets. Record collection dates and processing-stage counts when publishing a refreshed data snapshot.
