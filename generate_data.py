"""Synthetic FP&A dataset for a fictional company (Northwind Software & Devices).
All figures are fictional. Seeded for reproducibility."""
import numpy as np, pandas as pd, os

rng = np.random.default_rng(42)
OUT = "data"
os.makedirs(OUT, exist_ok=True)

months = pd.date_range("2023-01-01", "2025-12-01", freq="MS")
regions = ["North America", "EMEA", "APAC", "LATAM"]
products = ["Subscription", "Services", "Hardware"]
season = np.array([0.92, 0.93, 0.98, 0.98, 1.00, 1.02, 0.98, 0.97, 1.03, 1.05, 1.08, 1.14])
season = season / season.mean()

base = {  # Jan-2023 monthly revenue (USD) and monthly growth
    ("Subscription", "North America"): (1_600_000, 0.020),
    ("Subscription", "EMEA"): (1_000_000, 0.026),
    ("Subscription", "APAC"): (600_000, 0.018),
    ("Subscription", "LATAM"): (250_000, 0.012),
    ("Services", "North America"): (600_000, 0.008),
    ("Services", "EMEA"): (400_000, 0.008),
    ("Services", "APAC"): (250_000, 0.008),
    ("Services", "LATAM"): (100_000, 0.006),
    ("Hardware", "North America"): (800_000, 0.004),
    ("Hardware", "EMEA"): (500_000, 0.004),
    ("Hardware", "APAC"): (450_000, 0.006),
    ("Hardware", "LATAM"): (150_000, 0.004),
}
plan_yoy = {"Subscription": 0.22, "Services": 0.10, "Hardware": 0.06}
cogs_pct = {"Subscription": 0.18, "Services": 0.62, "Hardware": 0.68}
cogs_acct = {"Subscription": "COGS - Hosting & Support", "Services": "COGS - Delivery Labor",
             "Hardware": "COGS - Materials & Fulfilment"}

rows = []
rev_clean = {}  # noise-free actual trajectories for budget setting
rev_actual = {}
for (p, r), (b0, g) in base.items():
    for i, m in enumerate(months):
        u = b0 * (1 + g) ** i * season[m.month - 1]
        # story: APAC hardware weakens from Apr-2025
        if p == "Hardware" and r == "APAC" and m >= pd.Timestamp("2025-04-01"):
            u *= (1 - 0.012 * (m.year * 12 + m.month - (2025 * 12 + 3)))
        # story: LATAM subscription slows in 2025
        if p == "Subscription" and r == "LATAM" and m.year == 2025:
            u *= 0.95
        rev_clean[(p, r, m)] = b0 * (1 + g) ** i * season[m.month - 1]
        rev_actual[(p, r, m)] = u * (1 + rng.normal(0, 0.02))

rev_budget = {}
for (p, r, m), v in rev_clean.items():
    if m.year >= 2024:
        py = rev_clean[(p, r, m - pd.DateOffset(years=1))]
        rev_budget[(p, r, m)] = py * (1 + plan_yoy[p]) * (1 + rng.normal(0, 0.01))

fin = []
def add(m, r, prod, dept, grp, acct, bud, act, py):
    fin.append(dict(month_start=m, region=r, product_line=prod, department=dept,
                    account_group=grp, account=acct, budget_usd=bud, actual_usd=act,
                    prior_year_actual_usd=py))

for (p, r, m), act in rev_actual.items():
    if m.year < 2024:
        continue
    py = rev_actual[(p, r, m - pd.DateOffset(years=1))]
    add(m, r, p, "Not applicable", "Revenue", f"Revenue - {p}", rev_budget[(p, r, m)], act, py)
    # COGS
    pct_b = cogs_pct[p]
    pct_a = cogs_pct[p] * (1 + rng.normal(0, 0.02))
    if p == "Hardware" and r == "APAC" and m >= pd.Timestamp("2025-04-01"):
        pct_a *= 1.07  # supplier cost pressure
    py_cogs = rev_actual[(p, r, m - pd.DateOffset(years=1))] * cogs_pct[p] * (1 + rng.normal(0, 0.02))
    add(m, r, p, "Not applicable", "COGS", cogs_acct[p], rev_budget[(p, r, m)] * pct_b, act * pct_a, py_cogs)

# Opex
dept_base = {"Sales": 900_000, "Marketing": 450_000, "R&D": 1_200_000,
             "Customer Success": 400_000, "G&A": 500_000}
dept_accts = {
    "Sales": {"Salaries & Benefits": 0.70, "Software & Tools": 0.06, "Travel": 0.12, "Contractors": 0.12},
    "Marketing": {"Salaries & Benefits": 0.40, "Software & Tools": 0.08, "Marketing Programs": 0.44, "Contractors": 0.08},
    "R&D": {"Salaries & Benefits": 0.82, "Software & Tools": 0.10, "Contractors": 0.08},
    "Customer Success": {"Salaries & Benefits": 0.80, "Software & Tools": 0.10, "Travel": 0.10},
    "G&A": {"Salaries & Benefits": 0.55, "Software & Tools": 0.10, "Facilities": 0.22, "Contractors": 0.13},
}
reg_share = {"North America": 0.50, "EMEA": 0.27, "APAC": 0.16, "LATAM": 0.07}
travel_season = np.array([0.8, 0.9, 1.0, 1.0, 1.0, 0.9, 0.7, 0.7, 1.2, 1.3, 1.2, 0.8])

def opex_clean(dept, acct, r, m):
    i = (m.year - 2023) * 12 + m.month - 1
    v = dept_base[dept] * dept_accts[dept][acct] * reg_share[r] * (1.010 ** i)
    if acct == "Travel":
        v *= travel_season[m.month - 1]
    return v

for dept, accts in dept_accts.items():
    for acct in accts:
        for r in regions:
            for m in months:
                if m.year < 2024:
                    continue
                py = opex_clean(dept, acct, r, m - pd.DateOffset(years=1)) * (1 + rng.normal(0, 0.03))
                bud = opex_clean(dept, acct, r, m) * 1.04 * (1 + rng.normal(0, 0.01))
                act = opex_clean(dept, acct, r, m) * (1 + rng.normal(0, 0.03))
                if m.year == 2025:
                    # stories
                    if dept == "Marketing" and acct == "Marketing Programs" and m.month in (7, 8, 9) \
                            and r in ("North America", "EMEA"):
                        act *= 1.45
                    if dept == "G&A" and acct == "Contractors" and m.month >= 4:
                        act *= 1.40
                    if dept == "R&D" and acct == "Salaries & Benefits":
                        act *= 0.94  # hiring delays
                    if dept == "Sales" and acct == "Salaries & Benefits" and r == "EMEA":
                        act *= 1.06  # extra headcount to support EMEA growth
                add(m, r, "Shared", dept, "Opex", acct, bud, act, py)

pnl = pd.DataFrame(fin)
pnl["fiscal_year"] = pnl["month_start"].dt.year
pnl["fiscal_quarter"] = "Q" + pnl["month_start"].dt.quarter.astype(str)
for c in ["budget_usd", "actual_usd", "prior_year_actual_usd"]:
    pnl[c] = pnl[c].round(0).astype(int)
pnl["month_start"] = pnl["month_start"].dt.strftime("%Y-%m-%d")
pnl = pnl[["month_start", "fiscal_year", "fiscal_quarter", "region", "product_line", "department",
           "account_group", "account", "budget_usd", "actual_usd", "prior_year_actual_usd"]]
pnl = pnl.sort_values(["month_start", "account_group", "region", "department", "account"],
                      key=lambda s: s.map({"Revenue": 0, "COGS": 1, "Opex": 2}) if s.name == "account_group" else s)
pnl.to_csv(f"{OUT}/fact_pnl.csv", index=False)

# ---------------- AR invoices ----------------
adj = ["Apex", "Blue", "Cobalt", "Delta", "Evergreen", "Falcon", "Granite", "Harbor", "Iron", "Juniper",
       "Keystone", "Lumen", "Meridian", "Nova", "Orbit", "Pioneer", "Quartz", "Redwood", "Summit", "Tidal"]
noun = ["Systems", "Logistics", "Retail", "Health", "Energy", "Media", "Foods", "Labs", "Networks", "Capital"]
cust_rows = []
cid = 1
cust_per_region = {"North America": 55, "EMEA": 35, "APAC": 20, "LATAM": 10}
segs = ["Enterprise", "Mid-Market", "SMB"]
used = set()
for r, n in cust_per_region.items():
    for _ in range(n):
        while True:
            nm = f"{rng.choice(adj)} {rng.choice(noun)}"
            if nm not in used:
                used.add(nm); break
        seg = rng.choice(segs, p=[0.2, 0.35, 0.45])
        terms = int(rng.choice([30, 45, 60], p=[0.5, 0.3, 0.2] if seg != "SMB" else [0.8, 0.15, 0.05]))
        # customer-level payment behaviour (days late, mean)
        late_mu = {"North America": 4, "EMEA": 7, "APAC": 10, "LATAM": 24}[r] + rng.normal(0, 4)
        cust_rows.append(dict(customer_id=f"C{cid:03d}", customer_name=nm, region=r, segment=seg,
                              payment_terms_days=terms, _late=late_mu))
        cid += 1
cust = pd.DataFrame(cust_rows)
# a few chronic late payers (story)
chronic = cust[(cust.region.isin(["LATAM", "APAC"])) & (cust.segment != "SMB")].sample(5, random_state=3).index
cust.loc[chronic, "_late"] += 38
chronic_ids = set(cust.loc[chronic, "customer_id"])

AS_OF = pd.Timestamp("2025-12-31")
inv = []
n = 1
amount_mu = {"Enterprise": 11.3, "Mid-Market": 10.2, "SMB": 8.9}
for m in pd.date_range("2024-07-01", "2025-12-01", freq="MS"):
    for _, c in cust.iterrows():
        k = rng.poisson({"Enterprise": 1.1, "Mid-Market": 0.9, "SMB": 0.7}[c.segment])
        for _ in range(k):
            d = m + pd.Timedelta(days=int(rng.integers(0, m.days_in_month)))
            amt = float(np.exp(rng.normal(amount_mu[c.segment], 0.55)))
            due = d + pd.Timedelta(days=int(c.payment_terms_days))
            late = rng.normal(c._late, 9)
            if rng.random() < 0.03:
                late += rng.integers(30, 90)  # dispute
            paid = due + pd.Timedelta(days=int(round(late)))
            status = "Paid" if paid <= AS_OF else "Open"
            # story: a small share of LATAM/APAC and chronic-payer invoices stay unpaid (collection risk)
            risky = (c.region in ("LATAM", "APAC")) or (c.customer_id in chronic_ids)
            if status == "Paid" and risky and rng.random() < 0.05 and d < pd.Timestamp("2025-09-01"):
                status = "Open"
            inv.append(dict(invoice_id=f"INV{n:05d}", customer_id=c.customer_id,
                            customer_name=c.customer_name, region=c.region, segment=c.segment,
                            invoice_date=d, due_date=due,
                            paid_date=paid if status == "Paid" else pd.NaT,
                            invoice_amount_usd=round(amt, 2), status=status))
            n += 1
ar = pd.DataFrame(inv)
ar["as_of_date"] = AS_OF
for c in ["invoice_date", "due_date", "paid_date", "as_of_date"]:
    ar[c] = ar[c].dt.strftime("%Y-%m-%d")
ar.to_csv(f"{OUT}/fact_ar_invoices.csv", index=False)

# ---------------- AR monthly (balance, billings, DSO) ----------------
inv_df = pd.DataFrame(inv)
ar_m = []
for me in pd.date_range("2024-09-30", "2025-12-31", freq="ME"):
    for r in regions + ["All Regions"]:
        d = inv_df if r == "All Regions" else inv_df[inv_df.region == r]
        issued = d[d.invoice_date <= me]
        open_at = issued[(issued.paid_date.isna()) | (issued.paid_date > me)]
        overdue = open_at[open_at.due_date < me]
        b_m = d[(d.invoice_date > me - pd.offsets.MonthEnd(1)) & (d.invoice_date <= me)].invoice_amount_usd.sum()
        b_3m = d[(d.invoice_date > me - pd.offsets.MonthEnd(3)) & (d.invoice_date <= me)].invoice_amount_usd.sum()
        bal = open_at.invoice_amount_usd.sum()
        ar_m.append(dict(month_end=me.strftime("%Y-%m-%d"), region=r, ar_balance_usd=round(bal, 2),
                         overdue_balance_usd=round(overdue.invoice_amount_usd.sum(), 2),
                         billings_month_usd=round(b_m, 2), billings_3m_usd=round(b_3m, 2),
                         dso_days=round(bal / b_3m * 91.0, 1) if b_3m else np.nan))
pd.DataFrame(ar_m).to_csv(f"{OUT}/fact_ar_monthly.csv", index=False)

# ---------------- Cash monthly ----------------
p = pnl.copy()
p["month_start"] = pd.to_datetime(p["month_start"])
g = p.groupby(["month_start", "account_group"])[["actual_usd", "budget_usd"]].sum().unstack()
rev_a = g[("actual_usd", "Revenue")]; cogs_a = g[("actual_usd", "COGS")]; opx_a = g[("actual_usd", "Opex")]
rev_b = g[("budget_usd", "Revenue")]; cogs_b = g[("budget_usd", "COGS")]; opx_b = g[("budget_usd", "Opex")]
cash = []
close = 6_000_000.0
close_b = 6_000_000.0
prev_rev_a = rev_a.iloc[0]; prev_rev_b = rev_b.iloc[0]
for m in rev_a.index:
    collect_factor = 0.97
    cin = (0.45 * prev_rev_a + 0.55 * rev_a[m]) * collect_factor
    cout = (cogs_a[m] + opx_a[m]) * 0.99
    capex = 120_000 + (180_000 if m.month in (3, 9) else 0)
    tax = 0.20 * max(rev_a[m] - cogs_a[m] - opx_a[m], 0)
    net = cin - cout - capex - tax
    close += net
    cin_b = (0.45 * prev_rev_b + 0.55 * rev_b[m]) * collect_factor
    cout_b = (cogs_b[m] + opx_b[m]) * 0.99
    tax_b = 0.20 * max(rev_b[m] - cogs_b[m] - opx_b[m], 0)
    net_b = cin_b - cout_b - capex - tax_b
    close_b += net_b
    cash.append(dict(month_start=m.strftime("%Y-%m-%d"), cash_in_usd=round(cin), cash_out_usd=round(cout),
                     capex_usd=capex, taxes_usd=round(tax), net_cash_flow_usd=round(net), budget_net_cash_flow_usd=round(net_b),
                     closing_cash_usd=round(close), budget_closing_cash_usd=round(close_b)))
    prev_rev_a = rev_a[m]; prev_rev_b = rev_b[m]
pd.DataFrame(cash).to_csv(f"{OUT}/fact_cash_monthly.csv", index=False)
print("done")
