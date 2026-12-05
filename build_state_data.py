"""State / province level financials. Run AFTER generate_data.py and build_geo_data.py.
Revenue by state sums EXACTLY to fact_revenue_country for the 8 covered countries.
State weights are approximate relative economic size (illustrative), NOT real company data.
COGS by state = state revenue x the region's COGS ratio for that product and month, so gross margin
differs between states only through product mix and the planted stories."""
import numpy as np, pandas as pd

rng = np.random.default_rng(21)
D = "data"

# (state_province [English/ASCII], local name, ISO 3166-2 code, type, weight)
US = [("Alabama","Alabama","US-AL",320),("Alaska","Alaska","US-AK",75),("Arizona","Arizona","US-AZ",560),("Arkansas","Arkansas","US-AR",160),
("California","California","US-CA",3870),("Colorado","Colorado","US-CO",590),("Connecticut","Connecticut","US-CT",340),("Delaware","Delaware","US-DE",100),
("District of Columbia","District of Columbia","US-DC",160),("Florida","Florida","US-FL",1500),("Georgia","Georgia","US-GA",830),("Hawaii","Hawaii","US-HI",110),
("Idaho","Idaho","US-ID",120),("Illinois","Illinois","US-IL",1100),("Indiana","Indiana","US-IN",500),("Iowa","Iowa","US-IA",240),("Kansas","Kansas","US-KS",220),
("Kentucky","Kentucky","US-KY",280),("Louisiana","Louisiana","US-LA",310),("Maine","Maine","US-ME",100),("Maryland","Maryland","US-MD",560),
("Massachusetts","Massachusetts","US-MA",780),("Michigan","Michigan","US-MI",700),("Minnesota","Minnesota","US-MN",510),("Mississippi","Mississippi","US-MS",150),
("Missouri","Missouri","US-MO",440),("Montana","Montana","US-MT",80),("Nebraska","Nebraska","US-NE",170),("Nevada","Nevada","US-NV",220),
("New Hampshire","New Hampshire","US-NH",120),("New Jersey","New Jersey","US-NJ",800),("New Mexico","New Mexico","US-NM",130),("New York","New York","US-NY",2200),
("North Carolina","North Carolina","US-NC",780),("North Dakota","North Dakota","US-ND",70),("Ohio","Ohio","US-OH",850),("Oklahoma","Oklahoma","US-OK",290),
("Oregon","Oregon","US-OR",330),("Pennsylvania","Pennsylvania","US-PA",1000),("Rhode Island","Rhode Island","US-RI",80),("South Carolina","South Carolina","US-SC",330),
("South Dakota","South Dakota","US-SD",70),("Tennessee","Tennessee","US-TN",520),("Texas","Texas","US-TX",2700),("Utah","Utah","US-UT",300),("Vermont","Vermont","US-VT",45),
("Virginia","Virginia","US-VA",740),("Washington","Washington","US-WA",830),("West Virginia","West Virginia","US-WV",100),("Wisconsin","Wisconsin","US-WI",450),("Wyoming","Wyoming","US-WY",50)]
CA = [("Ontario","Ontario","CA-ON",900),("Quebec","Québec","CA-QC",560),("Alberta","Alberta","CA-AB",440),("British Columbia","British Columbia","CA-BC",410),
("Manitoba","Manitoba","CA-MB",90),("Saskatchewan","Saskatchewan","CA-SK",110),("Nova Scotia","Nova Scotia","CA-NS",50),("New Brunswick","New Brunswick","CA-NB",40),
("Newfoundland and Labrador","Newfoundland and Labrador","CA-NL",40),("Prince Edward Island","Prince Edward Island","CA-PE",8),
("Northwest Territories","Northwest Territories","CA-NT",5),("Yukon","Yukon","CA-YT",3),("Nunavut","Nunavut","CA-NU",4)]
MX = [("Mexico City","Ciudad de México","MX-CMX",159),("State of Mexico","Estado de México","MX-MEX",90),("Nuevo Leon","Nuevo León","MX-NLE",79),("Jalisco","Jalisco","MX-JAL",73),
("Guanajuato","Guanajuato","MX-GUA",44),("Veracruz","Veracruz","MX-VER",42),("Puebla","Puebla","MX-PUE",33),("Queretaro","Querétaro","MX-QUE",23),("Coahuila","Coahuila","MX-COA",33),
("Chihuahua","Chihuahua","MX-CHH",33),("Baja California","Baja California","MX-BCN",33),("Sonora","Sonora","MX-SON",30),("Tamaulipas","Tamaulipas","MX-TAM",30),("Sinaloa","Sinaloa","MX-SIN",22),
("Michoacan","Michoacán","MX-MIC",25),("Oaxaca","Oaxaca","MX-OAX",15),("Chiapas","Chiapas","MX-CHP",16),("Guerrero","Guerrero","MX-GRO",13),("Yucatan","Yucatán","MX-YUC",16),
("Quintana Roo","Quintana Roo","MX-ROO",17),("Tabasco","Tabasco","MX-TAB",22),("San Luis Potosi","San Luis Potosí","MX-SLP",21),("Hidalgo","Hidalgo","MX-HID",16),("Morelos","Morelos","MX-MOR",12),
("Durango","Durango","MX-DUR",11),("Zacatecas","Zacatecas","MX-ZAC",10),("Aguascalientes","Aguascalientes","MX-AGU",13),("Baja California Sur","Baja California Sur","MX-BCS",9),
("Colima","Colima","MX-COL",5),("Nayarit","Nayarit","MX-NAY",7),("Campeche","Campeche","MX-CAM",23),("Tlaxcala","Tlaxcala","MX-TLA",6)]
BR = [("Sao Paulo","São Paulo","BR-SP",309),("Rio de Janeiro","Rio de Janeiro","BR-RJ",100),("Minas Gerais","Minas Gerais","BR-MG",89),("Parana","Paraná","BR-PR",64),
("Rio Grande do Sul","Rio Grande do Sul","BR-RS",65),("Santa Catarina","Santa Catarina","BR-SC",44),("Bahia","Bahia","BR-BA",40),("Distrito Federal","Distrito Federal","BR-DF",35),
("Goias","Goiás","BR-GO",28),("Pernambuco","Pernambuco","BR-PE",24),("Para","Pará","BR-PA",23),("Espirito Santo","Espírito Santo","BR-ES",20),("Ceara","Ceará","BR-CE",22),
("Mato Grosso","Mato Grosso","BR-MT",21),("Amazonas","Amazonas","BR-AM",15),("Mato Grosso do Sul","Mato Grosso do Sul","BR-MS",16),("Maranhao","Maranhão","BR-MA",14),
("Rio Grande do Norte","Rio Grande do Norte","BR-RN",9),("Paraiba","Paraíba","BR-PB",9),("Alagoas","Alagoas","BR-AL",7),("Piaui","Piauí","BR-PI",7),("Sergipe","Sergipe","BR-SE",6),
("Rondonia","Rondônia","BR-RO",6),("Tocantins","Tocantins","BR-TO",6),("Amapa","Amapá","BR-AP",2),("Acre","Acre","BR-AC",2),("Roraima","Roraima","BR-RR",2)]
IN = [("Maharashtra","Maharashtra","IN-MH",133),("Tamil Nadu","Tamil Nadu","IN-TN",89),("Gujarat","Gujarat","IN-GJ",84),("Karnataka","Karnataka","IN-KA",82),
("Uttar Pradesh","Uttar Pradesh","IN-UP",84),("West Bengal","West Bengal","IN-WB",56),("Rajasthan","Rajasthan","IN-RJ",49),("Telangana","Telangana","IN-TG",47),
("Andhra Pradesh","Andhra Pradesh","IN-AP",47),("Madhya Pradesh","Madhya Pradesh","IN-MP",45),("Kerala","Kerala","IN-KL",39),("Haryana","Haryana","IN-HR",36),("Delhi","Delhi","IN-DL",35),
("Bihar","Bihar","IN-BR",30),("Punjab","Punjab","IN-PB",27),("Odisha","Odisha","IN-OD",26),("Assam","Assam","IN-AS",18),("Chhattisgarh","Chhattisgarh","IN-CG",17),
("Jharkhand","Jharkhand","IN-JH",15),("Uttarakhand","Uttarakhand","IN-UK",11),("Himachal Pradesh","Himachal Pradesh","IN-HP",7),("Jammu and Kashmir","Jammu and Kashmir","IN-JK",7),
("Goa","Goa","IN-GA",4),("Tripura","Tripura","IN-TR",2),("Meghalaya","Meghalaya","IN-ML",2),("Manipur","Manipur","IN-MN",1),("Nagaland","Nagaland","IN-NL",1),("Sikkim","Sikkim","IN-SK",1)]
DE = [("North Rhine-Westphalia","Nordrhein-Westfalen","DE-NW",700),("Bavaria","Bayern","DE-BY",700),("Baden-Wuerttemberg","Baden-Württemberg","DE-BW",580),("Lower Saxony","Niedersachsen","DE-NI",350),
("Hesse","Hessen","DE-HE",330),("Berlin","Berlin","DE-BE",180),("Rhineland-Palatinate","Rheinland-Pfalz","DE-RP",200),("Saxony","Sachsen","DE-SN",160),("Hamburg","Hamburg","DE-HH",140),
("Schleswig-Holstein","Schleswig-Holstein","DE-SH",120),("Brandenburg","Brandenburg","DE-BB",85),("Saxony-Anhalt","Sachsen-Anhalt","DE-ST",75),("Thuringia","Thüringen","DE-TH",70),
("Mecklenburg-Western Pomerania","Mecklenburg-Vorpommern","DE-MV",55),("Saarland","Saarland","DE-SL",40),("Bremen","Bremen","DE-HB",40)]
AU = [("New South Wales","New South Wales","AU-NSW",700),("Victoria","Victoria","AU-VIC",520),("Queensland","Queensland","AU-QLD",430),("Western Australia","Western Australia","AU-WA",450),
("South Australia","South Australia","AU-SA",140),("Tasmania","Tasmania","AU-TAS",40),("Australian Capital Territory","Australian Capital Territory","AU-ACT",50),("Northern Territory","Northern Territory","AU-NT",30)]
UK = [("England","England","GB-ENG",88),("Scotland","Scotland","GB-SCT",8),("Wales","Wales","GB-WLS",4),("Northern Ireland","Northern Ireland","GB-NIR",2.5)]
SUBS = {"United States": ("State", US), "Canada": ("Province or territory", CA), "Mexico": ("State", MX), "Brazil": ("State", BR),
        "India": ("State or union territory", IN), "Germany": ("Land", DE), "Australia": ("State or territory", AU), "United Kingdom": ("Nation", UK)}

# structural product mix (applied to budget AND actual: the plan knows the mix)
mix = {
 ("United States","Subscription"): {"California":1.25,"Washington":1.25,"Massachusetts":1.2,"New York":1.1,"Colorado":1.1,"Virginia":1.1},
 ("United States","Hardware"): {"Texas":1.2,"Ohio":1.25,"Michigan":1.3,"Indiana":1.2,"Tennessee":1.15,"Pennsylvania":1.1,"California":0.85},
 ("United States","Services"): {"New York":1.1,"District of Columbia":1.4,"Virginia":1.2},
 ("Canada","Hardware"): {"Ontario":1.15, "Quebec":1.1}, ("Canada","Subscription"): {"British Columbia":1.1},
 ("Germany","Hardware"): {"Baden-Wuerttemberg":1.3,"Bavaria":1.2,"Berlin":0.7}, ("Germany","Subscription"): {"Berlin":1.3,"Hamburg":1.1},
 ("India","Subscription"): {"Karnataka":1.3,"Telangana":1.25}, ("India","Hardware"): {"Tamil Nadu":1.25,"Gujarat":1.2},
 ("Australia","Services"): {"Western Australia":1.2}, ("Brazil","Subscription"): {"Sao Paulo":1.1},
 ("Mexico","Hardware"): {"Nuevo Leon":1.25,"Jalisco":1.2}, ("Mexico","Subscription"): {"Mexico City":1.2},
}
# FY2025 actual-only tilts (the stories)
tilt = {
 ("United States","Subscription"): {"California":1.10,"Washington":1.12,"Massachusetts":1.08,"New York":1.05,"Texas":1.06,"Florida":0.90,"Illinois":0.96,"Ohio":0.92,"Michigan":0.90,"Pennsylvania":0.97},
 ("United States","Hardware"): {"Texas":1.08,"Ohio":1.06,"Michigan":1.08,"California":0.95},
 ("United States","Services"): {"Florida":0.92},
 ("Canada","Subscription"): {"Ontario":1.04,"British Columbia":1.06,"Alberta":0.88,"Saskatchewan":0.90},
 ("Brazil","Subscription"): {"Sao Paulo":0.85,"Rio de Janeiro":0.90,"Minas Gerais":0.95,"Distrito Federal":1.05},
 ("Germany","Subscription"): {"Bavaria":1.20,"Baden-Wuerttemberg":1.18,"Berlin":1.25,"Hamburg":1.10,"North Rhine-Westphalia":0.95,"Saxony":0.98},
 ("India","Subscription"): {"Karnataka":1.15,"Telangana":1.12,"Maharashtra":1.05},
 ("India","Hardware"): {"Maharashtra":0.95},
 ("Australia","Subscription"): {"Western Australia":1.06,"Queensland":0.95},
 ("United Kingdom","Subscription"): {"Scotland":1.05},
 ("Mexico","Subscription"): {"Nuevo Leon":1.06,"Jalisco":1.05,"Mexico City":0.97},
}

def alloc(total, weights):
    w = np.array(weights, float); w = w / w.sum(); raw = total * w
    fl = np.floor(raw).astype(np.int64); rem = int(total - fl.sum())
    for i in np.argsort(-(raw - fl))[:rem]:
        fl[i] += 1
    return fl

# dimension
dim = []
for c, (typ, lst) in SUBS.items():
    for n, loc, iso, w in lst:
        dim.append(dict(country=c, state_province=n, state_province_local=loc, iso_3166_2=iso, subdivision_type=typ))
pd.DataFrame(dim).to_csv(f"{D}/dim_state_province.csv", index=False)

rc = pd.read_csv(f"{D}/fact_revenue_country.csv", parse_dates=["month_start"])
p = pd.read_csv(f"{D}/fact_pnl.csv", parse_dates=["month_start"])
rev = p[p.account_group == "Revenue"].set_index(["month_start", "region", "product_line"])
cg = p[p.account_group == "COGS"].set_index(["month_start", "region", "product_line"])
ratio = pd.DataFrame({
    "a": cg.actual_usd / rev.actual_usd, "b": cg.budget_usd / rev.budget_usd, "py": cg.prior_year_actual_usd / rev.prior_year_actual_usd})

rows, act_prev = [], {}
sub_rc = rc[rc.country.isin(SUBS)].sort_values(["month_start", "country", "product_line"])
for r in sub_rc.itertuples():
    typ, lst = SUBS[r.country]
    names = [x[0] for x in lst]; base = np.array([x[3] for x in lst], float)
    mx = np.array([mix.get((r.country, r.product_line), {}).get(n, 1.0) for n in names])
    t = np.array([tilt.get((r.country, r.product_line), {}).get(n, 1.0) if r.fiscal_year == 2025 else 1.0 for n in names])
    noise = np.exp(rng.normal(0, 0.04, len(names)))
    act = alloc(r.actual_usd, base * mx * t * noise)
    bud = alloc(r.budget_usd, base * mx)
    act_prev[(r.month_start, r.country, r.product_line)] = dict(zip(names, act))
    if r.fiscal_year == 2025:
        prev = act_prev[(r.month_start - pd.DateOffset(years=1), r.country, r.product_line)]
        py = np.array([prev[n] for n in names]); assert py.sum() == r.prior_year_actual_usd
    else:
        py = alloc(r.prior_year_actual_usd, base * mx * np.exp(rng.normal(0, 0.04, len(names))))
    q = ratio.loc[(r.month_start, r.region, r.product_line)]
    for i, n in enumerate(names):
        rows.append(dict(month_start=r.month_start.strftime("%Y-%m-%d"), fiscal_year=r.fiscal_year, fiscal_quarter=r.fiscal_quarter,
                         region=r.region, country=r.country, state_province=n, product_line=r.product_line,
                         revenue_budget_usd=int(bud[i]), revenue_actual_usd=int(act[i]), revenue_prior_year_usd=int(py[i]),
                         cogs_budget_usd=int(round(bud[i] * q.b)), cogs_actual_usd=int(round(act[i] * q.a)),
                         cogs_prior_year_usd=int(round(py[i] * q.py))))
st = pd.DataFrame(rows).sort_values(["month_start", "country", "state_province", "product_line"])
st.to_csv(f"{D}/fact_financials_state.csv", index=False)

# reconcile revenue to country level
chk = st.groupby(["month_start", "country", "product_line"])[["revenue_budget_usd", "revenue_actual_usd", "revenue_prior_year_usd"]].sum().reset_index()
m = chk.merge(sub_rc.assign(month_start=sub_rc.month_start.dt.strftime("%Y-%m-%d"))[["month_start", "country", "product_line", "budget_usd", "actual_usd", "prior_year_actual_usd"]],
              on=["month_start", "country", "product_line"])
assert (m.revenue_actual_usd == m.actual_usd).all() and (m.revenue_budget_usd == m.budget_usd).all() and (m.revenue_prior_year_usd == m.prior_year_actual_usd).all()
tot = rc[rc.fiscal_year == 2025].actual_usd.sum(); cov = st[st.fiscal_year == 2025].revenue_actual_usd.sum()
print(f"state rows: {len(st)}, subdivisions: {len(dim)}, FY2025 revenue coverage: {cov/tot*100:.1f}% of company revenue")

# US tile-grid map layout (basemap-free fallback chart)
grid = {"AK":(0,0),"ME":(10,0),"VT":(9,1),"NH":(10,1),
"WA":(0,2),"ID":(1,2),"MT":(2,2),"ND":(3,2),"MN":(4,2),"IL":(5,2),"WI":(6,2),"MI":(7,2),"NY":(8,2),"RI":(9,2),"MA":(10,2),
"OR":(0,3),"NV":(1,3),"WY":(2,3),"SD":(3,3),"IA":(4,3),"IN":(5,3),"OH":(6,3),"PA":(7,3),"NJ":(8,3),"CT":(9,3),
"CA":(0,4),"UT":(1,4),"CO":(2,4),"NE":(3,4),"MO":(4,4),"KY":(5,4),"WV":(6,4),"VA":(7,4),"MD":(8,4),"DE":(9,4),
"AZ":(1,5),"NM":(2,5),"KS":(3,5),"AR":(4,5),"TN":(5,5),"NC":(6,5),"SC":(7,5),"DC":(8,5),
"OK":(3,6),"LA":(4,6),"MS":(5,6),"AL":(6,6),"GA":(7,6),
"HI":(0,7),"TX":(3,7),"FL":(8,7)}
assert len(set(grid.values())) == len(grid) == 51
tg = pd.DataFrame([dict(state_province=n, abbreviation=iso[3:], tile_col=grid[iso[3:]][0], tile_row=7 - grid[iso[3:]][1])
                   for n, _, iso, _w in US])
tg.to_csv(f"{D}/dim_us_tile_grid.csv", index=False)
print("tile grid:", len(tg), "states")
