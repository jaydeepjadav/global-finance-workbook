"""Adds geography + advanced-chart datasets on top of the base package.
Run AFTER generate_data.py. Reads data/*.csv, writes new files into data/.
Everything reconciles to fact_pnl.csv (country revenue sums back to region-line revenue exactly)."""
import numpy as np, pandas as pd, math

rng = np.random.default_rng(11)
D = "data"

# ------------------------------------------------------------------ country master
C = [  # country, iso3, region, lat, lon, base share of region revenue
    ("United States", "USA", "North America", 39.8, -98.6, 0.78),
    ("Canada", "CAN", "North America", 56.1, -106.3, 0.15),
    ("Mexico", "MEX", "North America", 23.6, -102.5, 0.07),
    ("United Kingdom", "GBR", "EMEA", 54.0, -2.0, 0.22),
    ("Germany", "DEU", "EMEA", 51.2, 10.4, 0.20),
    ("France", "FRA", "EMEA", 46.6, 2.2, 0.14),
    ("Netherlands", "NLD", "EMEA", 52.2, 5.3, 0.08),
    ("Spain", "ESP", "EMEA", 40.2, -3.7, 0.08),
    ("Sweden", "SWE", "EMEA", 62.0, 15.0, 0.06),
    ("United Arab Emirates", "ARE", "EMEA", 24.0, 54.0, 0.08),
    ("South Africa", "ZAF", "EMEA", -29.0, 24.0, 0.06),
    ("Saudi Arabia", "SAU", "EMEA", 24.0, 45.0, 0.08),
    ("Australia", "AUS", "APAC", -25.3, 134.0, 0.22),
    ("Japan", "JPN", "APAC", 36.2, 138.3, 0.25),
    ("India", "IND", "APAC", 21.0, 78.0, 0.18),
    ("Singapore", "SGP", "APAC", 1.35, 103.8, 0.15),
    ("South Korea", "KOR", "APAC", 36.5, 127.9, 0.12),
    ("China", "CHN", "APAC", 35.0, 103.0, 0.08),
    ("Brazil", "BRA", "LATAM", -10.0, -52.0, 0.55),
    ("Argentina", "ARG", "LATAM", -34.0, -64.0, 0.15),
    ("Chile", "CHL", "LATAM", -35.7, -71.5, 0.15),
    ("Colombia", "COL", "LATAM", 4.6, -74.1, 0.15),
]
cdf = pd.DataFrame(C, columns=["country", "iso3", "region", "latitude", "longitude", "base_share"])
cdf[["country", "iso3", "region", "latitude", "longitude"]].to_csv(f"{D}/dim_country.csv", index=False)
by_region = {r: g for r, g in cdf.groupby("region")}

tilt = {  # applied to FY2025 actuals only (stories)
    ("EMEA", "Subscription"): {"Germany": 1.18, "United Arab Emirates": 1.20, "Saudi Arabia": 0.90, "United Kingdom": 1.05},
    ("LATAM", "Subscription"): {"Brazil": 0.88, "Argentina": 0.95},
    ("APAC", "Hardware"): {"Japan": 0.92, "South Korea": 0.90},
    ("North America", "Subscription"): {"United States": 1.02, "Canada": 0.97},
}

def alloc(total, weights):
    """integer allocation that sums exactly to total"""
    w = np.array(weights, float); w = w / w.sum()
    raw = total * w
    fl = np.floor(raw).astype(np.int64)
    rem = int(total - fl.sum())
    order = np.argsort(-(raw - fl))
    for i in range(rem):
        fl[order[i]] += 1
    return fl

p = pd.read_csv(f"{D}/fact_pnl.csv", parse_dates=["month_start"])
rev = p[p.account_group == "Revenue"].copy().sort_values("month_start")

out, act_by_key = [], {}
for _, r in rev.iterrows():
    g = by_region[r.region]
    names = list(g.country); base = g.base_share.values
    noise = np.exp(rng.normal(0, 0.03, len(g)))
    t = np.array([tilt.get((r.region, r.product_line), {}).get(n, 1.0) if r.fiscal_year == 2025 else 1.0 for n in names])
    act = alloc(r.actual_usd, base * noise * t)
    bud = alloc(r.budget_usd, base)
    act_by_key[(r.month_start, r.region, r.product_line)] = dict(zip(names, act))
    if r.fiscal_year == 2025:
        prev = act_by_key[(r.month_start - pd.DateOffset(years=1), r.region, r.product_line)]
        py = np.array([prev[n] for n in names])
        assert py.sum() == r.prior_year_actual_usd, "PY mismatch"
    else:
        py = alloc(r.prior_year_actual_usd, base * np.exp(rng.normal(0, 0.03, len(g))))
    for i, n in enumerate(names):
        out.append(dict(month_start=r.month_start.strftime("%Y-%m-%d"), fiscal_year=r.fiscal_year,
                        fiscal_quarter=r.fiscal_quarter, region=r.region, country=n, product_line=r.product_line,
                        budget_usd=int(bud[i]), actual_usd=int(act[i]), prior_year_actual_usd=int(py[i])))
rc = pd.DataFrame(out).sort_values(["month_start", "region", "country", "product_line"])
rc.to_csv(f"{D}/fact_revenue_country.csv", index=False)
chk = rc.groupby(["month_start", "region", "product_line"])[["budget_usd", "actual_usd", "prior_year_actual_usd"]].sum().reset_index()
m = chk.merge(rev.assign(month_start=rev.month_start.dt.strftime("%Y-%m-%d"))[["month_start", "region", "product_line", "budget_usd", "actual_usd", "prior_year_actual_usd"]],
              on=["month_start", "region", "product_line"], suffixes=("", "_pnl"))
assert (m.actual_usd == m.actual_usd_pnl).all() and (m.budget_usd == m.budget_usd_pnl).all() and (m.prior_year_actual_usd == m.prior_year_actual_usd_pnl).all()
print("country revenue reconciles to fact_pnl:", len(rc), "rows")

# ------------------------------------------------------------------ AR: add country per customer
ar = pd.read_csv(f"{D}/fact_ar_invoices.csv")
if "country" not in ar.columns:
    rng2 = np.random.default_rng(7)
    cust = ar[["customer_id", "region"]].drop_duplicates().sort_values("customer_id")
    cmap = {}
    for _, c in cust.iterrows():
        g = by_region[c.region]
        cmap[c.customer_id] = rng2.choice(g.country.values, p=g.base_share.values / g.base_share.sum())
    ar.insert(ar.columns.get_loc("region") + 1, "country", ar.customer_id.map(cmap))
    ar.to_csv(f"{D}/fact_ar_invoices.csv", index=False)

# ------------------------------------------------------------------ shipments: hubs, lanes, great-circle paths
HUBS = {"Shenzhen": (22.54, 114.06, "Manufacturing"), "Memphis": (35.15, -90.05, "Distribution centre"),
        "Rotterdam": (51.92, 4.48, "Distribution centre"), "Singapore": (1.35, 103.82, "Distribution centre")}
pd.DataFrame([dict(hub=k, latitude=v[0], longitude=v[1], hub_role=v[2]) for k, v in HUBS.items()]).to_csv(f"{D}/dim_hub.csv", index=False)

cc = cdf.set_index("country")
serve = {"Memphis": ["Canada", "Mexico", "Brazil", "Argentina", "Chile", "Colombia"],
         "Rotterdam": ["United Kingdom", "Germany", "France", "Netherlands", "Spain", "Sweden", "United Arab Emirates", "South Africa", "Saudi Arabia"],
         "Singapore": ["Australia", "Japan", "India", "South Korea", "China"]}
def hav(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))
def gc_points(a, b, n=16):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    v1 = np.array([math.cos(la1) * math.cos(lo1), math.cos(la1) * math.sin(lo1), math.sin(la1)])
    v2 = np.array([math.cos(la2) * math.cos(lo2), math.cos(la2) * math.sin(lo2), math.sin(la2)])
    om = math.acos(np.clip(v1 @ v2, -1, 1))
    pts = []
    for t in np.linspace(0, 1, n):
        v = (math.sin((1 - t) * om) * v1 + math.sin(t * om) * v2) / math.sin(om)
        pts.append((math.degrees(math.asin(v[2])), math.degrees(math.atan2(v[1], v[0]))))
    return pts
def segments(pts):
    """split at the antimeridian so Tableau does not draw a line across the whole map"""
    segs, cur = [], [pts[0]]
    for a, b in zip(pts[:-1], pts[1:]):
        if abs(b[1] - a[1]) > 180:
            edge = 180 if a[1] > 0 else -180
            f = (edge - a[1]) / ((b[1] + (360 if a[1] > 0 else -360)) - a[1])
            lat = a[0] + f * (b[0] - a[0])
            cur.append((lat, edge)); segs.append(cur); cur = [(lat, -edge)]
        cur.append(b)
    segs.append(cur)
    return segs

lanes = []  # lane_id, type, origin, dest, dest_country, region, dist
for dc, cs in serve.items():
    lanes.append(("Shenzhen", dc, None, cc.loc[cs[0]].region if dc != "Memphis" else "North America"))
for dc, cs in serve.items():
    for c in cs:
        lanes.append((dc, c, c, cc.loc[c].region))
paths, lane_rows = [], []
for i, (o, d, country, region) in enumerate(lanes, 1):
    lane_id = f"L{i:02d}"
    a = HUBS[o][:2]
    b = HUBS[d][:2] if d in HUBS else (cc.loc[d].latitude, cc.loc[d].longitude)
    ltype = "Manufacturing to DC" if o == "Shenzhen" else "DC to Market"
    pts = gc_points(a, b)
    for s, seg in enumerate(segments(pts), 1):
        for k, (la, lo) in enumerate(seg, 1):
            paths.append(dict(lane_id=lane_id, path_id=f"{lane_id}-{s}", path_order=k, latitude=round(la, 4), longitude=round(lo, 4)))
    lane_rows.append(dict(lane_id=lane_id, lane_name=f"{o} to {d}", lane_type=ltype, origin_hub=o, destination=d,
                          country=country if country else "", region=region, distance_km=round(hav(a, b))))
lanes_df = pd.DataFrame(lane_rows)
pp = pd.DataFrame(paths).merge(lanes_df, on="lane_id")
pp = pp[["lane_id", "lane_name", "lane_type", "origin_hub", "destination", "country", "region", "distance_km", "path_id", "path_order", "latitude", "longitude"]]
pp.to_csv(f"{D}/dim_shipping_lanes_paths.csv", index=False)

# monthly lane facts: hardware units from country hardware revenue (ASP 1,200)
ASP = 1200
hw = rc[rc.product_line == "Hardware"].groupby(["month_start", "country"]).actual_usd.sum().reset_index()
hw["units"] = (hw.actual_usd / ASP).round().astype(int)
units = {(r.month_start, r.country): r.units for r in hw.itertuples()}
dc_of = {c: dc for dc, cs in serve.items() for c in cs}
dc_of.update({"United States": "Memphis", "Singapore": "Singapore"})
pen = {"Brazil": .06, "Argentina": .07, "Chile": .05, "Colombia": .05, "United Arab Emirates": .04, "Saudi Arabia": .04,
       "South Africa": .05, "India": .03, "Mexico": .02}
months = sorted(rc.month_start.unique())
facts = []
for ln in lanes_df.itertuples():
    for ms in months:
        if ln.lane_type == "DC to Market":
            u = units[(ms, ln.country)]
        else:
            u = sum(v for (m_, c), v in units.items() if m_ == ms and dc_of.get(c) == ln.destination)
        yr = int(ms[:4]); mo = int(ms[5:7])
        per_unit = (6 if ln.lane_type == "Manufacturing to DC" else 8) + (0.0015 if ln.lane_type == "Manufacturing to DC" else 0.0040) * ln.distance_km
        if ln.origin_hub in ("Singapore",) or ln.destination == "Singapore":
            if (yr, mo) >= (2025, 4):
                per_unit *= 1.15          # story: APAC freight cost pressure
        per_unit *= float(np.exp(rng.normal(0, 0.04)))
        shipments = max(1, int(math.ceil(u / 8)))   # ~8 units per consignment
        otp = 0.955 - pen.get(ln.country if ln.country else "", 0) - (0.04 if (ln.region == "APAC" and yr == 2025 and mo >= 7) else 0)
        on_time = int(np.clip(round(shipments * (otp + rng.normal(0, 0.015))), 0, shipments))
        transit = ln.distance_km / 650 + 4 + (2 if ln.region == "LATAM" else 0)
        tot_days = int(round(shipments * transit * float(np.exp(rng.normal(0, 0.05)))))
        facts.append(dict(lane_id=ln.lane_id, month_start=ms, fiscal_year=yr, units=u, freight_cost_usd=int(round(u * per_unit)),
                          shipments=shipments, on_time_shipments=on_time, total_transit_days=tot_days))
pd.DataFrame(facts).to_csv(f"{D}/fact_shipments_monthly.csv", index=False)
print("lanes:", len(lanes_df), "path rows:", len(pp), "lane-month rows:", len(facts))

# ------------------------------------------------------------------ Sankey (polygon geometry), FY2025 actuals
FY = 2025
d = p[(p.fiscal_year == FY)]
revp = d[d.account_group == "Revenue"].groupby("product_line").actual_usd.sum()
cogs = d[d.account_group == "COGS"].actual_usd.sum()
opx = d[d.account_group == "Opex"].groupby("department").actual_usd.sum()
R = revp.sum(); GP = R - cogs; OI = GP - opx.sum()
nodes = [  # name, column, value, colour group
    ("Subscription", 0, revp["Subscription"], "Revenue"), ("Services", 0, revp["Services"], "Revenue"),
    ("Hardware", 0, revp["Hardware"], "Revenue"),
    ("Total revenue", 1, R, "Revenue"),
    ("COGS", 2, cogs, "Cost"), ("Gross profit", 2, GP, "Profit"),
    ("R&D", 3, opx["R&D"], "Cost"), ("Sales", 3, opx["Sales"], "Cost"), ("Customer Success", 3, opx["Customer Success"], "Cost"),
    ("Marketing", 3, opx["Marketing"], "Cost"), ("G&A", 3, opx["G&A"], "Cost"), ("Operating income", 3, OI, "Profit"),
]
links = [(s, "Total revenue", revp[s], "Revenue") for s in ["Subscription", "Services", "Hardware"]]
links += [("Total revenue", "COGS", cogs, "Cost"), ("Total revenue", "Gross profit", GP, "Profit")]
links += [("Gross profit", n, opx[n], "Cost") for n in ["R&D", "Sales", "Customer Success", "Marketing", "G&A"]]
links += [("Gross profit", "Operating income", OI, "Profit")]
GAP = R * 0.04
col_x = {0: 0.0, 1: 1.0, 2: 2.0, 3: 3.0}; NW = 0.05
ypos = {}
colh = {}
for c in range(4):
    ns = [n for n in nodes if n[1] == c]
    colh[c] = sum(n[2] for n in ns) + GAP * (len(ns) - 1)
H = max(colh.values())
for c in range(4):
    ns = [n for n in nodes if n[1] == c]
    top = (H + colh[c]) / 2  # centred; y increases upward
    for n in ns:
        ypos[n[0]] = [top, top - n[2]]   # [top, bottom]
        top -= n[2] + GAP
out_off = {k: v[0] for k, v in ypos.items()}  # next free top for outgoing
in_off = {k: v[0] for k, v in ypos.items()}
rows = []
def sig(n=40):
    t = np.linspace(-6, 6, n); return 1 / (1 + np.exp(-t))
S = sig()
for li, (s, t, v, grp) in enumerate(links, 1):
    ys_top, ys_bot = out_off[s], out_off[s] - v; out_off[s] -= v
    yt_top, yt_bot = in_off[t], in_off[t] - v; in_off[t] -= v
    x0 = col_x[[n for n in nodes if n[0] == s][0][1]] + NW; x1 = col_x[[n for n in nodes if n[0] == t][0][1]]
    xs = x0 + (x1 - x0) * np.linspace(0, 1, len(S))
    top_curve = ys_top + (yt_top - ys_top) * S; bot_curve = ys_bot + (yt_bot - ys_bot) * S
    poly = list(zip(xs, top_curve)) + list(zip(xs[::-1], bot_curve[::-1]))
    for k, (x, y) in enumerate(poly, 1):
        rows.append(dict(element_type="link", element_id=f"link_{li:02d}", label=f"{s} to {t}", point_order=k, x=round(x, 4),
                         y=round(y), value_usd=int(v), source=s, target=t, colour_group=grp))
for n in nodes:
    top, bot = ypos[n[0]]; x0 = col_x[n[1]]
    for k, (x, y) in enumerate([(x0, top), (x0 + NW, top), (x0 + NW, bot), (x0, bot)], 1):
        rows.append(dict(element_type="node", element_id=f"node_{n[0]}", label=n[0], point_order=k, x=round(x, 4), y=round(y),
                         value_usd=int(n[2]), source="", target="", colour_group=n[3]))
    # label anchor: right of node for last column, left of node otherwise
    lx = x0 + NW + 0.03 if n[1] < 3 else x0 + NW + 0.03
    rows.append(dict(element_type="label", element_id=f"label_{n[0]}", label=f"{n[0]}  ${n[2]/1e6:,.1f}M", point_order=1,
                     x=round(lx, 4), y=round((top + bot) / 2), value_usd=int(n[2]), source="", target="", colour_group=n[3]))
pd.DataFrame(rows).to_csv(f"{D}/sankey_pnl_fy2025.csv", index=False)
print("sankey rows:", len(rows), "OI", int(OI), "GP", int(GP), "R", int(R))
