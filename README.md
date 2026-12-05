# Finance Dashboard v3: Global FP&A, Country and State/Province Maps, Supply Chain and Collections (Tableau)

**Company:** Northwind Software & Devices (fictional, all data synthetic). **Period:** FY2024 and FY2025 (calendar year). **Currency:** USD.
**Deliverable:** 6 dashboards, 1 story, 40 worksheets built from the CSVs in `/data`. Plan on 8 to 10 hours for a first full build (the Executive page plus the State and Province Maps page alone: about 4 hours).

Reference images in this package (rendered from the same data; Tableau must reproduce the numbers):

| File | Shows |
| --- | --- |
| `dashboard_reference_preview.png` | KPI row, revenue trend, driver bars, region heatmap, AR aging |
| `preview_pnl_advanced.png` | Sankey P&L flow, operating income waterfall, planned-vs-actual growth dumbbell, control chart |
| `preview_geo_collections.png` | Bubble map with shipping lanes (schematic: Tableau draws the real basemap), bump chart, Pareto, box plot, delivery bars |
| `preview_state_maps.png` | US state tile-grid maps (variance vs budget, gross margin vs US average), biggest state beats and misses, scale vs margin scatter, country totals |

---

## 1. The business problem (discovery summary)

**Sponsor:** CFO. **Users:** FP&A Manager, Regional Finance Leads, Credit Control, Supply Chain Finance.

After the FY2025 close, the CFO needs answers the Excel pack cannot give quickly:

1. Did we hit plan, and what drove the gap in operating income?
2. Which **countries** carry the beat and which carry the miss, and is that growth what we planned?
3. Which cost lines have moved outside their normal range, rather than just being over budget?
4. Where is cash stuck, and is it concentrated in a few customers or countries?
5. Is shipping performance (cost, on-time delivery) connected to the weak markets?
6. **Inside each country, which states and provinces** drive the result: where is revenue ahead of or behind budget, and where is gross margin strong or weak?

**Decisions supported:** FY2026 plan reset by country and product, cost-control actions on named lines, a collections push on named accounts, and a freight cost conversation with logistics partners.

**Success measures:** revenue vs budget and prior year, gross margin %, operating income vs budget, growth gap vs plan, DSO, overdue %, on-time delivery %, freight cost per unit.

---

## 2. Files and data model

| File | Grain | Rows | Purpose |
| --- | --- | --- | --- |
| `fact_pnl.csv` | month × region × account line | 2,304 | Revenue, COGS, opex with budget, actual, prior year |
| `fact_revenue_country.csv` | month × country × product | 1,584 | Revenue by country; **sums exactly to `fact_pnl` revenue** by month, region and product |
| `dim_country.csv` | country | 22 | iso3, region, latitude, longitude |
| `fact_ar_invoices.csv` | invoice | 1,759 | Receivables aging, late payment, customer country |
| `fact_ar_monthly.csv` | month-end × region (+ "All Regions") | 80 | AR balance, overdue balance, DSO |
| `fact_cash_monthly.csv` | month | 24 | Cash in/out, taxes, capex, closing cash vs budget |
| `dim_shipping_lanes_paths.csv` | lane × path point | 370 | Great-circle path geometry for 23 shipping lanes (lat/long, `path_order`) |
| `fact_shipments_monthly.csv` | lane × month | 552 | Units, freight cost, shipments, on-time shipments, transit days |
| `dim_hub.csv` | hub | 4 | Shenzhen, Memphis, Rotterdam, Singapore coordinates |
| `sankey_pnl_fy2025.csv` | polygon point | 940 | Precomputed Sankey geometry (links, nodes, labels), FY2025 actuals |
| `fact_financials_state.csv` | month × state/province × product | 12,888 | **State and province financials**: revenue and COGS (budget, actual, prior year) for 179 subdivisions in 8 countries |
| `dim_state_province.csv` | state/province | 179 | Country, English name, local-language name, ISO 3166-2 code, subdivision type |
| `dim_us_tile_grid.csv` | US state | 51 | Tile column and row for the basemap-free tile-grid map |

### Data source setup (Connect > Text file for each)

| Data source | Contents | Relationship |
| --- | --- | --- |
| **P&L** | `fact_pnl` | none |
| **Country Revenue** | `fact_revenue_country` + `dim_country` | `country = country` (many-to-one) |
| **AR Invoices** | `fact_ar_invoices` | none |
| **AR Monthly** | `fact_ar_monthly` | none |
| **Cash** | `fact_cash_monthly` | none |
| **Shipping** | `dim_shipping_lanes_paths` + `fact_shipments_monthly` + `dim_hub` | paths ↔ shipments on `lane_id`; paths ↔ hub on `origin_hub = hub` |
| **Sankey** | `sankey_pnl_fy2025` | none |
| **State Financials** | `fact_financials_state` + `dim_state_province` | `country = country` **and** `state_province = state_province` (many-to-one) |
| **US Tile Grid** | `fact_financials_state` + `dim_us_tile_grid` | `state_province = state_province` (many-to-one); filter Country = United States |

Use **Relationships**, not joins. Do not join different-grain tables.

**Geocoding (countries):** set `Country` (in Country Revenue and AR Invoices) to Geographic Role > Country/Region. `dim_country.iso3` can be used instead if a name fails to match. Latitude/Longitude in the lane and hub files are plain numeric fields for path and hub layers.

**Geocoding (states and provinces):** in State Financials set `Country` to Country/Region and `State Province` to State/Province, then build a hierarchy **Geography: Country > State Province**. Always keep Country in the view's detail or hierarchy: names repeat across countries (Georgia, Punjab, Western Australia) and Tableau uses Country to resolve them. If a name shows as Unknown, click the "N unknown" indicator at the bottom right of the map, choose Edit Locations, and either match by hand or switch the field to `State Province Local` (native spelling, for example Bayern, São Paulo, Nuevo León). `Iso 3166 2` is provided for lookups and manual matching.

**Coverage:** the state and province maps cover **8 countries, 179 subdivisions, 68.8% of FY2025 revenue**: United States (51 incl. DC), Canada (13), Mexico (32), Brazil (27), India (28), Germany (16), Australia (8), United Kingdom (4 nations). The other 14 countries (for example France, Spain, Japan, Argentina) have country-level data only.

**How state data is built:** revenue by state sums **exactly** to `fact_revenue_country` for each month, country and product. State weights approximate relative economic size and product mix (illustrative, not real company data). COGS by state is state revenue times the region's COGS ratio for that product and month, so gross margin differs between states through product mix and the APAC hardware cost pressure; it does not claim state-level cost accounting.

### Column notes
- `fact_pnl`: budget, actual and prior-year amounts are **always positive**; `account_group` (Revenue, COGS, Opex) carries the sign. `product_line` is `Shared` for opex; `department` is `Not applicable` for revenue and COGS.
- `fact_revenue_country`: same measures as `fact_pnl`, revenue only.
- `fact_ar_invoices`: `paid_date` blank when open; `as_of_date` is 2025-12-31.
- `dim_shipping_lanes_paths`: `path_id` = lane plus segment (lane L01 crosses the antimeridian and is split into two segments so no line is drawn across the map); `lane_type` is "Manufacturing to DC" or "DC to Market"; `country` is blank on Manufacturing legs.
- `fact_shipments_monthly`: weighted measures only. On-time % = on-time shipments / shipments; average transit days = total transit days / shipments.
- `sankey_pnl_fy2025`: `element_type` is link, node or label; `point_order` orders polygon vertices.

**State on dashboard footers:** the AR ledger is a sample of billings and not reconciled to P&L revenue; cash flow is a simplified model; shipping volumes are derived from hardware revenue at an assumed average price of $1,200 per unit.

---

## 3. Parameters

| Name | Type | Settings | Used by |
| --- | --- | --- | --- |
| Through Month | Date | 2024-01-01 to 2025-12-01, step 1 month, default 2025-12-01, format `MMM yyyy` | P&L, Country Revenue (via `In Period`) |
| Map Metric | String (list) | "Variance vs budget (%)", "YoY growth (%)", "Growth gap vs plan (pts)" | Global map and treemap colour |
| Top N Customers | Integer | 5 to 30, default 12 | Pareto |
| Baseline Months | Integer | 6 to 18, default 15 | Control chart |
| Control Sigma | Float | 2 to 4, step 0.5, default 3 | Control chart |
| State Map Metric | String (list) | "Variance vs budget (%)", "YoY growth (%)", "Growth gap vs plan (pts)", "Gross margin vs country average (pts)" | State and province maps |
| State Top N | Integer | 5 to 15, default 8 | Biggest beats and misses chart |

Show Map Metric as single-value (radio) buttons.

---

## 4. Calculated fields

### 4.1 P&L source (from the base build)

```
Signed Actual      = IF [Account Group] = "Revenue" THEN [Actual Usd] ELSE -[Actual Usd] END
Signed Budget      = IF [Account Group] = "Revenue" THEN [Budget Usd] ELSE -[Budget Usd] END
Signed PY          = IF [Account Group] = "Revenue" THEN [Prior Year Actual Usd] ELSE -[Prior Year Actual Usd] END
In Period          = [Month Start] <= [Through Month]            // filter = True, add to context

Revenue            = SUM(IF [Account Group] = "Revenue" THEN [Actual Usd] END)
Revenue Budget     = SUM(IF [Account Group] = "Revenue" THEN [Budget Usd] END)
Revenue PY         = SUM(IF [Account Group] = "Revenue" THEN [Prior Year Actual Usd] END)
Revenue Var %      = ([Revenue] - [Revenue Budget]) / [Revenue Budget]
Revenue YoY %      = ([Revenue] - [Revenue PY]) / [Revenue PY]
Gross Profit       = SUM(IF [Account Group] <> "Opex" THEN [Signed Actual] END)
Gross Margin %     = [Gross Profit] / [Revenue]
Operating Income   = SUM([Signed Actual])
OI Budget          = SUM([Signed Budget])
OI Var $           = [Operating Income] - [OI Budget]
Op Margin %        = [Operating Income] / [Revenue]
Budget Op Margin % = [OI Budget] / [Revenue Budget]
Variance $         = SUM([Signed Actual]) - SUM([Signed Budget])      // favourable is always positive
Variance %         = [Variance $] / ABS(SUM([Signed Budget]))
Variance Colour    = IF [Variance $] >= 0 THEN "Favourable" ELSE "Unfavourable" END
Variance Driver    = IF [Account Group] = "Opex" THEN [Department] ELSE [Account Group] END   // dimension
Opex Actual        = SUM(IF [Account Group] = "Opex" THEN [Actual Usd] END)
Opex Budget        = SUM(IF [Account Group] = "Opex" THEN [Budget Usd] END)
```

### 4.2 P&L source: waterfall and control chart

```
// Waterfall (operating income bridge)
Bridge Start       = RUNNING_SUM([Variance $]) - [Variance $] + [OI Budget]
Bridge End         = RUNNING_SUM([Variance $]) + [OI Budget]
Gantt Length       = -[Variance $]                                   // Gantt size; flip the sign if bars point the wrong way

// Control chart on variance % of one account line (Department and Account filters)
Var % Line         = SUM([Actual Usd]) / SUM([Budget Usd]) - 1
Baseline Mean      = WINDOW_AVG([Var % Line], FIRST(), FIRST() + [Baseline Months] - 1)
Baseline SD        = WINDOW_STDEV([Var % Line], FIRST(), FIRST() + [Baseline Months] - 1)
UCL                = [Baseline Mean] + [Control Sigma] * [Baseline SD]
LCL                = [Baseline Mean] - [Control Sigma] * [Baseline SD]
Signal             = IF [Var % Line] > [UCL] OR [Var % Line] < [LCL] THEN "Out of control" ELSE "In control" END
```

Table calculations compute along Month of Month Start. The control chart sheet must **not** use the Fiscal Year filter (it needs the full history for the baseline).

### 4.3 Country Revenue source

```
In Period          = [Month Start] <= [Through Month]
Revenue            = SUM([Actual Usd])
Revenue Budget     = SUM([Budget Usd])
Revenue PY         = SUM([Prior Year Actual Usd])
Var $              = [Revenue] - [Revenue Budget]
Var %              = [Revenue] / [Revenue Budget] - 1
YoY %              = [Revenue] / [Revenue PY] - 1
Plan YoY %         = [Revenue Budget] / [Revenue PY] - 1
Growth Gap         = [YoY %] - [Plan YoY %]
Share of Region    = [Revenue] / SUM({ FIXED [Region] : SUM([Actual Usd]) })
Map Value          = CASE [Map Metric]
                       WHEN "Variance vs budget (%)"     THEN [Var %]
                       WHEN "YoY growth (%)"             THEN [YoY %]
                       WHEN "Growth gap vs plan (pts)"   THEN [Growth Gap]
                     END
Year Quarter       = STR([Fiscal Year]) + " " + [Fiscal Quarter]
Variance Rank      = RANK([Var %])                         // compute along Country, per Year Quarter
```

### 4.4 AR Invoices source

```
Open Amount        = IF [Status] = "Open" THEN [Invoice Amount Usd] END
Days Past Due      = IF [Status] = "Open" THEN DATEDIFF('day', [Due Date], [As Of Date]) END
Aging Bucket       = IF [Status] <> "Open" THEN NULL
                     ELSEIF [Days Past Due] <= 0  THEN "Current"
                     ELSEIF [Days Past Due] <= 30 THEN "1-30"
                     ELSEIF [Days Past Due] <= 60 THEN "31-60"
                     ELSEIF [Days Past Due] <= 90 THEN "61-90"
                     ELSE "90+" END
Overdue Amount     = IF [Days Past Due] > 0 THEN [Invoice Amount Usd] END
Overdue %          = SUM([Overdue Amount]) / SUM([Open Amount])
Days Late (Paid)   = IF [Status] = "Paid" THEN DATEDIFF('day', [Due Date], [Paid Date]) END
Avg Days Late      = AVG([Days Late (Paid)])
Customer Rank      = RANK_UNIQUE(SUM([Overdue Amount]))     // along Customer Name; filter <= [Top N Customers]
Overdue Cum %      = RUNNING_SUM(SUM([Overdue Amount])) / TOTAL(SUM([Overdue Amount]))
```

Manual sort for `Aging Bucket`: Current, 1-30, 31-60, 61-90, 90+.

### 4.5 Shipping source

```
On-Time %          = SUM([On Time Shipments]) / SUM([Shipments])
Avg Transit Days   = SUM([Total Transit Days]) / SUM([Shipments])
Freight per Unit   = SUM([Freight Cost Usd]) / SUM([Units])
On-Time Band       = IF [On-Time %] >= 0.95 THEN "On target (95%+)"
                     ELSEIF [On-Time %] >= 0.92 THEN "Watch (92-95%)"
                     ELSE "Below 92%" END
```

### 4.6 Sankey source

```
Y Shapes           = IF [Element Type] <> "label" THEN [Y] END        // convert to Dimension (continuous)
Y Labels           = IF [Element Type] = "label"  THEN [Y] END        // convert to Dimension (continuous)
```

### 4.7 State Financials source

Add `Fiscal Year` and `In Period` to **context** (the LOD fields below must respect them).

```
In Period          = [Month Start] <= [Through Month]
Revenue            = SUM([Revenue Actual Usd])
Revenue Budget     = SUM([Revenue Budget Usd])
Revenue PY         = SUM([Revenue Prior Year Usd])
COGS               = SUM([Cogs Actual Usd])
COGS Budget        = SUM([Cogs Budget Usd])
Gross Profit       = [Revenue] - [COGS]
Gross Profit Budget= [Revenue Budget] - [COGS Budget]
GP Var $           = [Gross Profit] - [Gross Profit Budget]
Gross Margin %     = [Gross Profit] / [Revenue]
Var $              = [Revenue] - [Revenue Budget]
Var %              = [Revenue] / [Revenue Budget] - 1
YoY %              = [Revenue] / [Revenue PY] - 1
Plan YoY %         = [Revenue Budget] / [Revenue PY] - 1
Growth Gap         = [YoY %] - [Plan YoY %]
Country Gross Margin % = SUM({ FIXED [Country] : SUM([Revenue Actual Usd]) - SUM([Cogs Actual Usd]) })
                         / SUM({ FIXED [Country] : SUM([Revenue Actual Usd]) })
GM vs Country Avg  = [Gross Margin %] - [Country Gross Margin %]
Share of Country   = [Revenue] / SUM({ FIXED [Country] : SUM([Revenue Actual Usd]) })
State Map Value    = CASE [State Map Metric]
                       WHEN "Variance vs budget (%)"                THEN [Var %]
                       WHEN "YoY growth (%)"                        THEN [YoY %]
                       WHEN "Growth gap vs plan (pts)"              THEN [Growth Gap]
                       WHEN "Gross margin vs country average (pts)" THEN [GM vs Country Avg]
                     END
State Label        = [State Province] + " (" + [Country] + ")"
Var $ Rank         = RANK([Var $])                       // compute along State Label
Keep Extremes      = [Var $ Rank] <= [State Top N] OR [Var $ Rank] > SIZE() - [State Top N]   // filter = True
```

### 4.8 Reconciliation checks (do these before building any chart)

| Source | Setting | Measure | Expected |
| --- | --- | --- | --- |
| P&L | FY 2025, Through Dec 2025 | Revenue | 122,932,819 |
| P&L | same | Revenue Budget / Revenue PY | 119,767,606 / 103,226,713 |
| P&L | same | Operating Income / OI Budget | 23,307,907 / 18,463,859 |
| Country Revenue | FY 2025 | Revenue | 122,932,819 (same as P&L) |
| Country Revenue | FY 2025, Germany | Var % | +16.8% |
| AR Invoices | as of 31 Dec 2025 | Open Amount / Overdue Amount | 6,387,273 / 1,649,045 |
| AR Invoices | 90+ bucket | Open Amount | 460,428 |
| Shipping | FY 2025 | Shipments / Units / Freight Cost Usd | 4,518 / 35,130 / 747,111 |
| Sankey | FY 2025 | Gross profit node / Operating income node | 78,650,355 / 23,307,907 |
| State Financials | FY 2025, all 179 subdivisions | Revenue / Revenue Budget | 84,610,042 / 81,939,360 (68.8% of company revenue) |
| State Financials | FY 2025, Country = United States | Revenue | 42,942,844 (same as Country Revenue) |
| State Financials | FY 2025, California | Var % / Gross Margin % | +7.7% / 68.9% |
| State Financials | FY 2025, Brazil, São Paulo | Var $ | -195,623 |

---

## 5. Worksheets: build recipes for the advanced charts

Basic sheets (KPI tiles, revenue trend with forecast, margin trend, bullet chart, variance grid, region scorecard, DSO line, cash combo) follow the standard recipes: every field they need is defined above. The recipes below are the complex ones.

### 5.1 Filled map plus proportional symbols (Country Revenue)
1. Double-click `Country` to generate Latitude/Longitude. Mark type: Map (filled).
2. Colour: `Map Value`, diverging red-white-green, centre 0, stepped or continuous; set range symmetric (about ±17%).
3. Drag generated Latitude to Rows a second time. On the second layer set mark type Circle, Size `Revenue`, colour to a neutral grey with a thin outline, opacity 70%.
4. Dual axis (do not synchronise). Map > Map Layers > Washout 60%; hide Latitude/Longitude headers.
5. Label only large or extreme countries: a calculated label field `IF [Revenue] > 6000000 OR ABS([Var %]) > 0.08 THEN ATTR([Country]) END`.
6. Tooltip: Revenue, Budget, Var $, Var %, YoY %, Plan YoY %, Growth Gap, plus a **Viz in Tooltip** sheet (monthly revenue vs budget sparkline).
7. Set `Region` as a filter on the dashboard so the map zooms to the selection.

### 5.2 Shipping flow map (Shipping source)
1. Columns: `AVG([Longitude])`, Rows: `AVG([Latitude])` from the path table. Mark: Line.
2. Detail: `Path Id`. Path: `Path Order` (as a continuous or discrete dimension). Without Path Id on Detail the lanes join up.
3. Size: `SUM([Units])`. Colour: `On-Time Band` (teal / amber / red).
4. Layer 2 for hubs (rename the hub file's Latitude and Longitude to `Hub Latitude` and `Hub Longitude` first): duplicate Rows pill with `AVG([Hub Latitude])`, Columns `AVG([Hub Longitude])`, dual axis. On the second layer remove Path Id and Path Order from Detail, keep `Origin Hub`, mark Square, Label `Origin Hub`.
5. Filter `Lane Type` as a quick filter (both, or DC to Market only).
6. Great-circle arcs bow toward the poles on a Mercator basemap; this is expected. A trans-Pacific lane appears as two segments meeting at the dateline.
7. Tooltip: Lane Name, Units, Freight Cost, Freight per Unit, On-Time %, Avg Transit Days.

### 5.3 Overdue AR map (AR Invoices)
Filled map by `Country` coloured by `Overdue %` (white to dark red, sequential), second layer circles sized by `Open Amount`. Small bases give extreme percentages (China is 100% on a tiny balance), so size the symbols by `Open Amount` and add a minimum-balance filter to label only meaningful countries.

### 5.4 P&L Sankey (Sankey source)
1. Columns: `X` (convert to continuous **Dimension**). Rows: `Y Shapes` and `Y Labels` (continuous Dimensions).
2. Layer 1 (`Y Shapes`): mark Polygon. Path: `Point Order`. Detail: `Element Id`. Colour: `Colour Group` (Revenue blue, Cost red, Profit teal). Opacity 75%, white border.
3. Layer 2 (`Y Labels`): mark Text, Text: `Label`. Dual axis, synchronise, hide both axes.
4. Make links lighter than nodes (set link opacity lower by adding `Element Type` to Colour with a second palette, or duplicate the layer).
5. Tooltip on links: Source, Target, Value Usd.
6. The geometry is FY2025 actuals. To rebuild for another year change `FY` at the top of the Sankey block in `build_geo_data.py` and rerun.

### 5.5 Operating income waterfall (P&L)
1. Columns: `Variance Driver` (sorted descending by `Variance $`, Revenue and COGS first if preferred). Rows: `Bridge Start`.
2. Mark: Gantt Bar. Size: `Gantt Length`. Colour: `Variance Colour`.
3. Table calculation settings for `Bridge Start` and `Bridge End`: compute along `Variance Driver`.
4. Place two KPI tiles on either side of the chart: Budget operating income ($18.5M) at left, Actual operating income ($23.3M) at right, with a reference line at actual.
5. If the Gantt bars point the wrong direction, flip the sign of `Gantt Length`.

### 5.6 Planned vs actual growth dumbbell (Country Revenue)
1. Rows: `Country`. Columns: `Measure Values` containing `Plan YoY %` and `Actual YoY` (`YoY %`).
2. Marks (All): Line, Detail `Country`, Path `Measure Names`. This draws the connector.
3. Drag a second `Measure Values` to Columns, dual axis, set that layer to Circle, Colour `Measure Names`. Synchronise axes.
4. Sort by `YoY %` descending. Add a reference line at the region average if desired.

### 5.7 Bump chart: country rank vs budget (Country Revenue)
Columns: `Year Quarter` (discrete). Rows: `Variance Rank` (compute along `Country`). Marks: Line with circles, Detail/Colour: `Country`. Reverse the axis so rank 1 is on top. Highlight four countries with a Set (Germany, United Arab Emirates, Mexico, Brazil) and grey out the rest.

### 5.8 Treemap (Country Revenue)
Marks: Square. Size: `Revenue`. Colour: `Map Value` (shared with the map so the Map Metric parameter drives both). Detail: `Region`, `Country`. Label: `Country` and `Revenue`.

### 5.9 Control chart (P&L)
1. Filters: `Department` (default G&A), `Account` (default Contractors), `Account Group` = Opex. No Fiscal Year filter.
2. Columns: continuous Month of `Month Start`. Rows: `Var % Line`.
3. Add `UCL`, `LCL`, `Baseline Mean` as reference lines from the Analytics pane (Per Cell, Computed using `Month Start`), or as extra measures on a dual axis.
4. Colour: `Signal` (navy in control, red out of control).

### 5.10 Pareto (AR Invoices)
1. Columns: `Customer Name`, sorted descending by `Overdue Amount`. Rows: `SUM(Overdue Amount)` as bars.
2. Add `Overdue Cum %` to Rows, dual axis, second layer as line with markers, synchronise only if both are percentages (leave unsynchronised).
3. Filter `Customer Rank` <= `Top N Customers` (a table-calculation filter, so the cumulative percentage still uses all customers).
4. Add a 80% reference line on the cumulative axis.

### 5.11 Payment delay box plot (AR Invoices)
Filter Status = Paid. Columns: `Region`. Rows: `Days Late (Paid)`. Detail: `Invoice Id`. Marks: Circle, then Analytics > Box Plot. Optional second axis: segment as Colour.

### 5.12 Customer risk clusters (AR Invoices)
Columns: `Avg Days Late`. Rows: `SUM(Invoice Amount Usd)`. Detail: `Customer Name`. Size: `Open Amount`. Analytics > Cluster with 3 clusters, then rename the groups (for example Reliable, Slow but small, High risk) after inspecting them.

### 5.13 Region scorecard with sparklines (P&L)
Rows: `Region`. Text columns: `Revenue`, `Revenue Var %`, `Operating Income`, `Op Margin %`. Add one sparkline column: Month of `Month Start` on Columns, `Revenue Var %` on Rows, as a small line chart in the same worksheet (dual dimension header) or a separate sheet placed beside the table.

### 5.14 State and province filled map (State Financials)
1. Build the hierarchy Country > State Province. Double-click `State Province` to generate Latitude/Longitude; mark type Map (filled). Keep `Country` on Detail.
2. Dashboard filter: `Country`, **single value** (default United States), limited to the 8 covered countries. The map zooms to the selected country automatically.
3. Colour: `State Map Value`, diverging, centre 0, symmetric range. The Map Metric options all centre on zero, so one palette works. Set the range per metric through a fixed range of about ±12% for variance, ±40% for growth gap and ±5 pts for margin.
4. Second layer: drag generated Latitude to Rows again, dual axis, mark Circle, Size `Revenue`, grey with white outline, 65% opacity. Map > Map Layers > Washout 70%, street and county layers off.
5. Label only large or extreme subdivisions: `IF [Share of Country] > 0.04 OR ABS([Var %]) > 0.15 THEN ATTR([State Province]) END`.
6. Tooltip: State, Country, Revenue, Budget, Var $, Var %, YoY %, Plan YoY %, Gross Margin %, GM vs Country Avg, Share of Country, plus a Viz in Tooltip sheet (monthly revenue vs budget for that state).
7. Check the Unknown indicator after every country change; fix with Edit Locations or `State Province Local`.

### 5.15 US state tile-grid map (US Tile Grid)
A map that needs no basemap and shows all 51 states at equal visual weight, so small states such as Rhode Island and Delaware are readable.
1. Columns: `Tile Col` (continuous Dimension). Rows: `Tile Row` (continuous Dimension). Filter Country = United States.
2. Mark: Square, size fixed to fill the cell, Colour `State Map Value`, white border.
3. Text: `Abbreviation` on the first line and the metric value on the second line (two separate Label fields, or a calculated label).
4. Hide both axes; keep a fixed aspect by setting the dashboard container to a fixed size.
5. Add it beside the filled map: the filled map shows geography, the tile grid shows every state.

### 5.16 Biggest beats and misses (State Financials)
Rows: `State Label`. Columns: `Var $`. Colour: `Country`, or Favourable/Unfavourable by sign. Filter `Keep Extremes` = True (table-calculation filter, computed along `State Label`), sort descending. Do not apply the Country filter to this sheet: it ranks across all 179 subdivisions.

### 5.17 Scale vs profitability scatter (State Financials)
Columns: `Revenue` (log axis). Rows: `Gross Margin %`. Detail: `State Label`. Colour: `Country`. Size: `Share of Country`. Reference lines: country average gross margin per country (use a Reference Line per Country panel or a reference band on a constant line from `Country Gross Margin %`). Label the extremes with the same calc style as 5.14.

### 5.18 State detail table with data bars (State Financials)
Rows: `Country`, `State Province`. Columns (text and bars): `Revenue`, `Var $`, `Var %`, `YoY %`, `Gross Margin %`, `GM vs Country Avg`, `Share of Country`. Use bars for `Var $` (diverging) and conditional colour for margin. Sort by `Var $`. Add a total row per country (Analytics > Totals). Sub-totals must equal the Country Revenue source for the same country.

### 5.19 Country to state drill (State Financials)
Place the country-level map (5.1) and the state map (5.14) on the same dashboard. A Filter action from the country map (Select) sets the Country filter of the state sheets, so clicking Germany zooms the state map into Germany's 16 Länder. Countries without subdivisions (for example France) filter the state sheets to empty; add a text note "State detail is available for 8 countries".

### 5.20 State growth vs plan dumbbell (State Financials)
Same recipe as 5.6 but with `State Province` on Rows and the Country filter applied: one dumbbell per selected country showing planned vs actual growth for each state or province.

### 5.21 Sheet inventory

| # | Sheet | Source | Chart type |
| --- | --- | --- | --- |
| 1 to 4 | KPI Revenue, KPI YoY, KPI Operating Income, KPI Op Margin | P&L | text tiles |
| 5 | P&L Sankey | Sankey | polygon flow |
| 6 | OI Waterfall | P&L | Gantt waterfall |
| 7 | Revenue Trend + Forecast | P&L | bars, lines, forecast |
| 8 | Margin Trend | P&L | lines |
| 9 | Region Scorecard | P&L | text table + sparklines |
| 10 | Opex vs Budget | P&L | bullet |
| 11 | Opex Variance Grid | P&L | diverging highlight table |
| 12 | Control Chart | P&L | control chart |
| 13 | Revenue Map | Country Revenue | filled + symbol map |
| 14 | Country Treemap | Country Revenue | treemap |
| 15 | Growth Dumbbell | Country Revenue | dumbbell |
| 16 | Variance Bump | Country Revenue | bump chart |
| 17 | Country Mini Trend | Country Revenue | viz-in-tooltip sparkline |
| 18 | Overdue AR Map | AR Invoices | filled + symbol map |
| 19 | AR Aging by Region | AR Invoices | stacked bar |
| 20 | Overdue Pareto | AR Invoices | Pareto |
| 21 | Payment Delay Box | AR Invoices | box plot |
| 22 | Customer Clusters | AR Invoices | cluster scatter |
| 23 | DSO Trend | AR Monthly | lines |
| 24 | Cash Position | Cash | combo |
| 25 | Shipping Flow Map | Shipping | path map |
| 26 | Lane Performance Table | Shipping | table with on-time bars |
| 27 | Freight per Unit by Hub | Shipping | line by origin hub |
| 28 | Delivery vs Target | Shipping | bars with 95% reference line |
| 29 to 32 | KPI Cash, DSO, Overdue %, On-Time % | various | text tiles |
| 33 | State and Province Map | State Financials | filled map + proportional symbols |
| 34 | US Tile-Grid Map (metric) | US Tile Grid | tile-grid map |
| 35 | US Tile-Grid Map (margin) | US Tile Grid | tile-grid map |
| 36 | State Beats and Misses | State Financials | ranked diverging bars |
| 37 | State Scale vs Margin | State Financials | scatter |
| 38 | State Detail Table | State Financials | table with data bars |
| 39 | State Growth Dumbbell | State Financials | dumbbell |
| 40 | State Mini Trend | State Financials | viz-in-tooltip sparkline |

**Formatting rules:** one colour meaning everywhere (teal favourable or current, red unfavourable or overdue, amber budget or watch); diverging palettes centred on zero; $M with one decimal on charts and full dollars in tooltips; titles state the finding; hide gridlines except meaningful zero lines.

---

## 6. Dashboards (1400 × 900, Fixed)

| # | Dashboard | Question | Contents |
| --- | --- | --- | --- |
| 1 | Executive Overview | Did we hit plan and why? | KPI row; Sankey (60% width) with OI Waterfall (40%); Revenue Trend with forecast; Margin Trend |
| 2 | Cost Control | Which lines are drifting? | Region Scorecard; Opex vs Budget; Opex Variance Grid; Control Chart with Department/Account controls |
| 3 | Global Performance | Which countries carry the beat and the miss? | Revenue Map with Map Metric buttons; Country Treemap; Growth Dumbbell; Variance Bump |
| 4 | State and Province Maps | Which states and provinces drive each country's result? | Country filter and State Map Metric buttons; State and Province Map; US Tile-Grid maps (metric and margin); State Beats and Misses; State Scale vs Margin; State Detail Table; State Growth Dumbbell |
| 5 | Working Capital and Collections | Where is cash stuck? | KPI row; Overdue AR Map; Overdue Pareto; Payment Delay Box; Customer Clusters; DSO Trend; Cash Position |
| 6 | Supply Chain Flow | Is delivery linked to weak markets? | Shipping Flow Map; Lane Performance Table; Freight per Unit by Hub; Delivery vs Target |

### Interactivity (Dashboard > Actions)
0. **Filter (Dashboard 4):** the Country filter and the State Map Metric buttons drive every state sheet; selecting a state on the filled map highlights it in the tile grid (for US), the detail table and the dumbbell (match on `State Province`).
1. **Filter (Dashboard 3):** selecting a country on the map filters Treemap highlight, Dumbbell, Bump and Country Mini Trend. Set the source to select, target to selected sheets.
2. **Set action (Dashboard 3):** a `Selected Country` set driven by the map; use it to highlight the chosen country in the Dumbbell and Bump chart.
3. **Parameter action:** clicking a metric tile changes `Map Metric` (optional alternative to the radio buttons).
4. **Filter (Dashboard 5):** selecting a region in AR Aging filters the Pareto, Box Plot, Clusters and DSO Trend (match on `Region`).
5. **Filter (Dashboard 6):** selecting a lane or destination country filters the Lane Table and Freight per Unit.
6. **Highlight:** hovering a Department in Opex vs Budget highlights it in the Variance Grid.
7. **Navigation:** six buttons across the top of each dashboard; add a "Show detail panel" button with Dynamic Zone Visibility on Dashboard 3 for the country table (Tableau 2022.3 or later).
8. **Cross-dashboard consistency:** Fiscal Year (single value), Through Month, Region on every dashboard where the source has these fields. Apply Fiscal Year to all worksheets **except** the Control Chart.

---

## 7. The story (Tableau Story or dashboard captions)

All figures match the package data.

| # | Title (the finding) | Evidence |
| --- | --- | --- |
| 1 | Revenue beat plan by 2.6% and operating income by $4.8M | Revenue $122.9M vs $119.8M budget, +19.1% YoY. Operating income $23.3M vs $18.5M. Op margin 19.0% vs 15.4% budget |
| 2 | 64 cents of every revenue dollar is gross profit; 19 cents reaches operating income | Sankey: COGS $44.3M (36.0%), gross profit $78.7M (64.0%), opex $55.4M (45.1%), operating income $23.3M (19.0%). R&D is the largest opex line at $18.4M |
| 3 | Revenue explains about two thirds of the profit upside; R&D underspend is most of the rest | Bridge vs budget: Revenue +$3.17M, R&D +$1.67M, Sales +$0.47M, Customer Success +$0.23M, COGS -$0.68M |
| 4 | Germany and the UAE carry the beat; Brazil carries the miss | Germany +16.8% vs budget (+$1.21M), UAE +16.3% (+$0.47M), UK +6.2%; Brazil -8.8% (-$0.39M), Argentina -5.6%, Saudi Arabia -4.6%. Germany grew 36.7% against a 17.1% plan; Brazil grew 5.5% against 15.6% |
| 5 | The ranking is stable at the top, volatile in the middle | Germany ranks first against budget in Q1, Q2 and Q4 (second to the UAE in Q3). Mexico climbs from 7th in Q1 to 3rd in Q4. Brazil ranks last in all four quarters |
| 6 | Inside the US, the beat is a West Coast and Texas story; Florida is the miss | California +$477K vs budget (+7.7%), Texas +$293K (+7.3%), New York +$193K (+5.7%), Washington +9.4%. Florida -$133K (-6.2%), Michigan -2.8%, Pennsylvania -1.5%, Ohio -1.4%, Illinois -1.2%. 118 of 179 states and provinces are ahead of budget |
| 7 | The largest miss of any state is São Paulo; the largest overperformers are Bavaria and Berlin | São Paulo -$196K (-13.6%) and Rio de Janeiro -11.3% drive Brazil's miss. Bavaria +$346K (+25.9%), Baden-Württemberg +$269K (+23.9%), Berlin +33.6%. Alberta -6.7% (-$86K) against British Columbia +4.2% |
| 8 | Margin follows product mix, so the biggest states are not always the most profitable | California gross margin 68.9% (4.0 points above the US average of 64.8%); Michigan 60.6% (4.2 points below) with a hardware-heavy mix. Berlin has the highest margin at 72.9%, Tamil Nadu the lowest at 56.2% (hardware mix plus APAC cost pressure) |
| 9 | One cost line left its normal range in April and never came back | G&A Contractors ran about 3% under budget for 15 months (upper control limit +2.7%), then about 35% over, out of control for 9 consecutive months (Apr to Dec 2025). The G&A department total looks flat because other lines offset it. Marketing Programs Q3: $1.07M vs $0.84M budget (+27%) |
| 10 | Overdue cash is concentrated: three customers hold 41% | Overdue AR $1.65M (26% of $6.39M open). 14 of 34 overdue customers make up 80%. 90+ days: $0.46M, mostly Australia ($0.24M) and Brazil ($0.11M). Median payment delay: LATAM 26 days, APAC 15, EMEA 5, North America 4; the 90th percentile in LATAM is 59 days |
| 11 | The weakest markets also have the weakest deliveries | On-time delivery FY2025: Brazil 89.3%, India 90.3% vs a 95% target. APAC on-time fell to 92.4% in H2 2025 from 95.5% earlier. Freight per unit on Singapore-hub lanes is up about 14% since April 2025, in line with APAC Hardware ending 3.9% under budget. Freight is $0.75M, 2.9% of hardware revenue. This is a correlation to investigate, not proven cause |

### Recommendations to close the story
1. Reset the FY2026 plan by country and by state: raise Germany (Bavaria, Baden-Württemberg, Berlin) and the UAE, rebase Brazil starting with São Paulo, investigate Florida, and review APAC hardware pricing and supplier cost.
2. Put G&A contractor renewals under approval; release Marketing Programs in stage gates after the Q3 overspend.
3. Confirm whether the R&D underspend reflects hiring delays that threaten roadmap delivery before banking it as a saving.
4. Start a collections push on the three largest overdue customers and review credit terms in LATAM and APAC.
5. Open a freight and service-level discussion with logistics partners on the Singapore and Brazil lanes.

---

## 8. Pre-publish checklist

1. All reconciliation figures in 4.8 match.
2. Every filter, the Through Month parameter and the Map Metric options tested at their extremes.
3. Maps: washout set; no "N unknown" indicator at the bottom right of any country or state map (fix with Edit Locations or `State Province Local`); Country kept in Detail on every state sheet; state totals match the Country Revenue source.
4. Flow map: no horizontal line across the map; Path Id on Detail; Path Order on Path.
5. Sankey: polygons close properly, labels not clipped, FY2025 noted in the title.
6. Control chart excludes the Fiscal Year filter; Gantt waterfall bars point the right way.
7. Each dashboard footer: data window, "synthetic data", and the limits in section 2.
8. Test at laptop size; no scrolling inside fixed containers; tooltips reviewed; unused fields hidden.

## 9. Publishing

**Tableau Public:** use Tableau Desktop Public Edition (or Desktop with a Tableau Public sign-in); File > Save to Tableau Public As. The embedded extracts are publicly downloadable, which is fine for synthetic data. Check map and path performance in the browser after publishing.

**Tableau Cloud or Server:** use extracts, Server > Publish Workbook, set permissions and a refresh schedule once the CSVs are replaced by a database.

## 10. Rebuilding the data

```
python generate_data.py        # base P&L, AR, cash (seeded, reproducible)
python build_geo_data.py       # country revenue, shipments, paths, Sankey (reconciles to the base P&L)
python build_state_data.py     # state/province financials and the US tile grid (reconciles to country revenue)
```

Both write to `./data`. Natural extensions: a forecast scenario parameter, currency parameter, city-level drill-down, state-level AR, a reconciled AR ledger, real public economic data per state (for example GDP) as a benchmark, and a live warehouse connection.

## 11. Things to verify in Tableau (not tested in Tableau here)

The data was validated in Python and the previews were rendered from it, but this package was not opened in Tableau. Check these first: Gantt direction on the waterfall, that relationship-based path and measure aggregation in the Shipping source gives lane-level totals (the shipping reconciliation figures prove it), that every country name geocodes, table-calculation "Compute using" settings on the bump chart, Pareto, control chart and State Beats and Misses, and, most importantly, **that every state and province name geocodes** (State Province, then State Province Local, then Edit Locations). Mexico, Brazil and Germany are the most likely to need a spelling switch.
