"""English printable score report, using the existing scoring results."""
import re
from html import escape
from decimal import Decimal, ROUND_FLOOR
from app.scoring import RAW_MAX_SCORES
from app.ui_labels import english_label


def money(value):
    return f"HK${value:,.2f}".removesuffix(".00")


def band_label(value):
    value = str(value).replace("家及以上", "or more").replace("个及以上", "or more")
    return re.sub(r"[\u3400-\u9fff]+", "", value).strip()


def display_lines(text):
    return '<br>'.join(escape(line) for line in str(text).splitlines())


def factor_rows(result, cuisine):
    pop, traffic, comp, rent, facility = (i["details"] for i in result["breakdown"])
    population = []
    if not pop.get("reason"):
        ceiling = pop["population_factor_max"]
        population = [
            ("Population Density Match", f"{pop['density']:,.0f} people/km²",
             f"Reference: {pop['density_q25']:,.0f}–{pop['density_q75']:,.0f} people/km²\nFull credit inside the interval; decreases with deviation outside it.", pop['density_score'], ceiling),
            ("Age Profile Match", '\n'.join(f"{label}: {share:.2f}%" for label,share in zip(("Ages 0–14", "Ages 15–24", "Ages 25–64", "Ages 65+"), pop['age_actual'])),
             "Compare four age groups with the cuisine reference profile.\nScore rate = 1 − total absolute percentage-point difference ÷ 200.", pop['age_score'], ceiling),
            ("Household Income Match", f"{pop['income_year']} median monthly household income\n{money(pop['actual_income'])}",
             f"Reference: {money(pop['income_q25'])}–{money(pop['income_q75'])}\nFull credit inside the interval; decreases with deviation outside it.", pop['income_score'], ceiling),
        ]
    def distance_text(value):
        return "No valid station record" if value is None else f"{value:g} m (straight-line distance)"
    distance_rule = "<100 / 100–<300 / 300–<500 m: 100% / 80% / 60%\n500–<800 / 800–1000 / >1000 m: 40% / 20% / 0%\nNo station record: 0%."
    transport = []
    for label, kind, count, maximum, score in (
        ("MTR Station Count", 'mtr', 'nearby_mtr_count', 'max_mtr_count', 'mtr_score'),
        ("Bus Stop Count", 'bus', 'nearby_bus_count', 'max_bus_count', 'bus_score'),
    ):
        transport.append((label, f"Within 500 m: {traffic[count]}\nCandidate maximum: {traffic[maximum]}\nComparison sample: {traffic['sample_count']} premises",
                          "Local count ÷ candidate maximum × component ceiling.\nA zero benchmark receives zero points.", traffic[score], 5))
    transport.extend([
        ("Nearest MTR Station", distance_text(traffic['nearest_mtr_distance_m']), distance_rule, traffic['mtr_distance_score'], 5),
        ("Nearest Bus Stop", distance_text(traffic['nearest_bus_distance_m']), distance_rule, traffic['bus_distance_score'], 5),
    ])
    q = ' / '.join(str(v) for v in comp['same_type_thresholds'])
    market = [
        ("Same-cuisine Competition", f"Within 500 m: {comp['nearby_same_type_count']} {english_label(cuisine)} restaurants",
         f"Positive-count Q25 / Q50 / Q75: {q}\nCurrent band: {band_label(comp['same_type_band'])} restaurants\nLower competition counts earn more points.", comp['same_type_score'], 12),
        ("Other Restaurant Clustering", f"Within 1 km: {comp['nearby_total_count']} total\nLess same-cuisine: {comp['nearby_same_type_count_1km']}\nOther restaurants: {comp['nearby_other_count']}",
         f"Current band: {band_label(comp['density_band'])} restaurants\nUses preset thresholds for the selected cuisine.", comp['density_score'], 8),
    ]
    if rent['comparable_median_psf'] is not None:
        actual = f"Property: {money(rent['rent_per_sqft'])}/sq ft/month\nComparable median: {money(rent['comparable_median_psf'])}/sq ft/month\nRatio: {rent['comparable_ratio']:.2%}"
        rule = "Same district, floor area ±30%; at least five other listings.\nScore rate = (1.2 − rent ratio) ÷ 0.4, limited to 0–100%."
    else:
        actual = f"Valid comparable listings: {rent['comparable_count']}"
        rule = "Fewer than five comparables, or invalid floor area.\nReceives a neutral 50% of the component ceiling."
    costs = [
        ("Budget Fit", f"Monthly rent: {money(rent['monthly_rent'])}\nBudget: {money(rent['budget'])}\nRent / budget: {rent['budget_ratio']:.2%}",
         "Rent / budget ≤80%: full credit; at 100%: 80% credit.\nLinear decrease across 80–100% and 100–120%; ≥120%: zero.", rent['budget_score'], 10),
        ("Comparable Asking Rents", actual, rule, rent['value_score'], 10),
    ]
    amenities = []
    for label, key, score in (("Office Buildings",'offices','office_score'),("Education",'schools','school_score'),("Shopping Malls",'malls','mall_score'),("Residential Buildings",'residential','residential_score')):
        baseline = facility[key+'_baseline']
        if not baseline:
            rule = "No comparison data or all candidate counts are zero.\nThis component receives zero points."
        else:
            name = "Sample maximum" if facility[key+'_fallback'] else "Candidate Q75"
            rule = f"Benchmark: {name} = {baseline}\nCount ÷ benchmark × component ceiling, capped at full credit."
        amenities.append((label, f"Within 500 m: {facility[key]}\nComparison sample: {facility['sample_count']} premises", rule, facility[score], facility["factor_max"]))
    return population, transport, market, costs, amenities


def display_component_values(values, total, limits=None):
    """Allocate two-decimal display values so they sum to the displayed category.

    This is presentation-only. Full precision is retained in scoring.
    Optional limits prevent a displayed earned score exceeding its ceiling.
    """
    exact = [Decimal(str(value)) * 100 for value in values]
    cents = [int(value.to_integral_value(rounding=ROUND_FLOOR)) for value in exact]
    target = int(Decimal(f"{total:.2f}") * 100)
    fractions = [value - base for value, base in zip(exact, cents)]
    delta = target - sum(cents)
    order = sorted(range(len(cents)), key=lambda i: (-fractions[i], i))
    while delta > 0:
        changed = False
        for i in order:
            if delta == 0:
                break
            if limits is None or cents[i] < limits[i]:
                cents[i] += 1
                delta -= 1
                changed = True
        if not changed:
            raise ValueError("Component display total exceeds its available ceilings")
    while delta < 0:
        changed = False
        for i in reversed(order):
            if delta == 0:
                break
            if cents[i] > 0:
                cents[i] -= 1
                delta += 1
                changed = True
        if not changed:
            raise ValueError("Invalid component display total")
    return cents


def render_score_report(project, shop, result):
    dimensions = result["breakdown"]
    total_max = sum(item["max_score"] for item in dimensions)
    palette = ("#235baf", "#16756e", "#93450c", "#7041a5", "#a73363")
    overview = []
    legend = []
    sections = []

    for index, (item, factors) in enumerate(
        zip(dimensions, factor_rows(result, project.cuisine_type))
    ):
        name = escape(english_label(item["dimension"]))
        score = item["score"]
        maximum = item["max_score"]
        color = palette[index]
        score_label = f"{score:.2f} / {maximum:g} pts"

        if maximum:
            overview.append(
                f'<div class="segment" style="flex:{maximum};--series:{color}">'
                f'<div class="track" aria-hidden="true">'
                f'<i style="width:{score / maximum:.5%}"></i></div></div>'
            )
        legend.append(f'<li style="--series:{color}"><b>{name}</b> {score_label}</li>')

        scale = maximum / RAW_MAX_SCORES[index]
        ceilings = display_component_values(
            [factor[4] * scale for factor in factors], maximum
        ) if factors else []
        scores = display_component_values(
            [factor[3] * scale for factor in factors], score, ceilings
        ) if factors else []
        cards = []
        for factor_index, (label, actual, rule, points, ceiling) in enumerate(factors):
            rate = points / ceiling
            weighted_label = (
                f"{scores[factor_index] / 100:.2f} / "
                f"{ceilings[factor_index] / 100:.2f} pts"
            )
            cards.append(f"""
<article style="--series:{color}">
  <div class="row">
    <h3>{escape(label)}</h3>
    <b>{weighted_label}</b>
  </div>
  <div class="track" aria-hidden="true"><i style="width:{rate:.5%}"></i></div>
  <div class="steps">
    <div><small>Observed Data</small>{display_lines(actual)}</div>
    <div>
      <small>Scoring Rule</small>{display_lines(rule)}<br>

    </div>
    <div><small>Weighted Score</small>{weighted_label}</div>
  </div>
</article>""")

        detail = "".join(cards) or (
            '<div class="steps"><div><small>Observed Data</small>District population data unavailable</div>'
            '<div><small>Scoring Rule</small>This category receives zero points</div>'
            f'<div><small>Weighted Score</small>{score_label}</div></div>'
        )
        sections.append(f"<section><h2>{name} · {score_label}</h2>{detail}</section>")

    project_name = escape(project.name)
    shop_name = escape(shop.name)
    cuisine = escape(english_label(project.cuisine_type))

    return f"""<!doctype html>
<html lang="en-HK">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Location Score Report</title>
<style>
body {{
  margin: 2rem auto;
  padding: 0 1rem;
  max-width: 880px;
  color: #16263f;
  font: 15px/1.7 system-ui, sans-serif;
  background: #f5f7fb;
}}
h1, h2, h3, p {{ margin: 0; }}
section {{ margin-top: 1.5rem; background: white; padding: 1.5rem; border: 1px solid #e2e8f0; border-radius: 16px; }}
h1 {{ font-size: 28px; margin-bottom: .65rem; }}
h2 {{ font-size: 21px; margin-bottom: .7rem; }}
h3 {{ font-size: 17px; }}
small {{ display: block; color: #435873; margin-bottom: .25rem; }}
.stack {{ display: flex; margin: 1rem 0 .7rem; }}
.segment {{ min-width: 0; }}
.legend {{
  display: flex;
  flex-wrap: wrap;
  gap: .45rem 1rem;
  padding: 0;
  list-style: none;
}}
.legend li {{ border-left: .3rem solid var(--series); padding-left: .4rem; }}
.segment + .segment .track {{ border-left: 2px solid white; }}
.track {{ background: #e2e8f0; height: .45rem; border-radius: 5px; overflow: hidden; }}
.track i {{
  display: block;
  height: 100%;
  background: var(--series);
  print-color-adjust: exact;
}}
article {{ padding: .9rem 0; border-bottom: 1px solid #d6dfec; break-inside: avoid; }}
.row {{
  display: flex;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: .35rem 1rem;
  margin-bottom: .4rem;
}}
.steps {{
  display: grid;
  grid-template-columns: 1.2fr 1.6fr .75fr;
  gap: .5rem;
  margin-top: .65rem;
}}
.steps > div {{ background: #f0f4fa; padding: .85rem; border-radius: 9px; overflow-wrap: anywhere; }}
.steps > div + div small::before {{ content: "→ "; }}
@media print {{ body {{ background: white; margin: 0; }} section {{ box-shadow: none; }} }}
@media (max-width: 700px) {{ .steps {{ grid-template-columns: 1fr; }} }}
</style>
</head>
<body>
<h1>Location Score Report</h1>
<p>Project: {project_name} · Cuisine: {cuisine} · Property: {shop_name}</p>
<section>
<h2>Overall Score {result["total_score"]:.2f} / {total_max:g} pts</h2>
<p>Segment width represents the category weight. The filled portion shows the score earned.</p>
<div class="stack" aria-hidden="true">{"".join(overview)}</div>
<ul class="legend">{"".join(legend)}</ul>
<p><small>Component ceilings scale with project weights. Bars show the proportion earned.</small></p>
<p><small>Component figures are rounded with a small balancing adjustment so they sum to their category totals. Full-precision scoring is unchanged.</small></p>
</section>
{"".join(sections)}
</body>
</html>"""