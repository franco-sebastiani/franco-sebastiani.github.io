# Portfolio plan

Working notes for `portfolio.html`, the ten Coding Challenges worth 20% of the course grade. Each Challenge scores 2%
when complete and 1% when semi-complete or well attempted. Deadline 7 January 2027, 4pm.

The theme is the UK energy sector. Each Challenge stands alone, so no narrative runs across them. One line in the page
intro can tie energy to the final project, since AI, data centres and the technologies the UK wants to lead on need
both power and critical minerals.

## Status

| CC | Task | Status | Main data |
| --- | --- | --- | --- |
| CC1 | Hosting | Not started | Found charts |
| CC2 | Building | Not started | DESNZ Energy Trends or DUKES, NESO demand |
| CC3 | Policy debate | Not started | NESO data portal |
| CC4 | Replication | Not started | Traced from a published chart |
| CC5 | API and scraper | Not started | Carbon Intensity API, Wikipedia |
| CC6 | Devolution dashboard | Not started | Carbon Intensity API, regional |
| CC7 | Maps | Not started | REPD, DESNZ local authority data, ONS boundaries |
| CC8 | Big data | Not started | AutoCPI (class) |
| CC9 | Interactive charts | Not started | Energy Trends, NESO or Carbon Intensity |
| CC10 | Advanced analysis and ML | Not started | NESO historic demand |

## Conventions

| Item | Convention |
| --- | --- |
| Page | One `<section id="ccNN">` per Challenge, headed "CC1. Hosting" and so on, since the brief asks for each Challenge to be clearly labelled with a heading |
| CC6 page | `DevolutionDashboard.html` with that exact casing, linked from the CC6 section |
| Folder | One folder per Challenge, `challenges/ccNN/`, for its specs, data, notebook copy and images, so the project's folders stay separate. Pages stay at the root |
| Specs | `challenges/ccNN/<name>.json` on the v6 schema, matching the page scripts (vega 6.4.0, vega-lite 6.4.3, vega-embed 7.3.0) |
| Data | `challenges/ccNN/`, aggregated so each file holds only what its chart draws |
| Notebooks | Colab, shared so anyone with the link can view, with a copy saved in `challenges/ccNN/` |
| Images | `challenges/ccNN/` |
| Credits | Source in every chart subtitle, plus the licence where it requires attribution (CC BY 4.0, OGL, NESO Open Data Licence) |
| Secrets | No tokens in notebooks, and Colab Secrets if a notebook ever has to push to GitHub |

## Challenges

### CC1. Hosting

Two charts found elsewhere, embedded with `vegaEmbed`. Examples given in class don't count.

- The brief points to the course chart library (https://www.richarddavies.io/library). The energy theme is optional
  here.
- Credit the original author under each chart.

### CC2. Building

Two visualisations of your own.

- Generation by fuel from DESNZ Energy Trends (quarterly) or DUKES (annual, longer series).
- Electricity demand from NESO's historic demand data, aggregated to daily or monthly before committing.
- The Economics Observatory Data Hub "create" tool is the suggested route, not a requirement.

### CC3. Policy debate

A policy topic in 25 words or fewer, two charts that support or refute it, and a comment of 25 words or fewer placed
next to the charts.

- The data-centre memo offers a ready topic, such as whether grid capacity can keep pace with data-centre demand. NESO
  publishes the connection register (TEC register) and its Future Energy Scenarios on the data portal.
- Other live debates include Clean Power 2030, North Sea licensing and the energy price cap.
- UK official series on data centres themselves are thin, so the argument has to run through grid data.

### CC4. Replication

An image of a published chart, a Vega-Lite replica (tracing the data by hand is allowed), and an improved version with
a note of 25 words or fewer on what changed.

- Candidates include Carbon Brief's UK generation-mix charts and Ofgem's price cap chart.
- Save the screenshot in `challenges/cc04/` and link the original below it.
- Match background, fonts, colours and axes in the replica before improving anything. The brief's example is the FT's
  pink background.
- Tufte's "worst graphic" is the fallback the brief allows.

### CC5. Accessing data

**API (1 point).** A chart with a live link to an API. Below it, a functional description of the base URL, the
elements a call needs and the data returned (format, and whether it is tidy), plus the full final URL. The week 4
lecture's FRED example is the model.

- NESO's Carbon Intensity API needs no key and is licensed CC BY 4.0, so credit NESO. Base URL
  https://api.carbonintensity.org.uk, documentation at https://carbon-intensity.github.io/api-definitions/.
- Endpoints relative to the present, such as today's intensity or the current generation mix, keep the URL fixed while
  the data stays live.
- Values arrive nested inside a `data` array, so the spec needs `"property": "data"` plus calculate or flatten steps.
  That nesting is also the description's point on tidiness.
- Test the URL in the Vega Editor (https://vega.github.io/editor) before building on it. A browser fetch only works if
  the API allows cross-origin requests.

**Scraper (1 point).** A public Colab notebook that scrapes a website and exports the data cleaned into tidy long
format, a chart built from it, and a comment of 25 words or fewer.

- One candidate is Wikipedia's list of offshore wind farms in the United Kingdom, cleaned into capacity by
  commissioning year.
- `pandas.read_html` handles simple tables. Expect footnote markers, units inside strings and merged headers.
- Record the page revision ID or retrieval date, since Wikipedia tables change, and send a descriptive User-Agent with
  requests.

### CC6. Devolution dashboard

A separate page with six time-series charts that explain devolution, either six series for one devolved region or one
series for six regions, laid out as a 3×2 or 2×3 grid.

- **First point.** A Python loop in Colab batch-downloads the six series as JSON files, which are saved to GitHub and
  loaded as raw files. Link the public notebook.
- **Second point.** A JavaScript loop embeds the charts, so `vegaEmbed` is written once.
- Candidate data is the Carbon Intensity API's regional endpoints, one region per file. The API docs list region IDs
  for the 14 DNO regions and for England, Scotland and Wales.
- Queries are capped at 14 days, so a longer series means looping over date windows as well as regions.
- The API covers Great Britain only. Northern Ireland sits in the all-island electricity market.
- One template spec with the data URL swapped inside the JavaScript loop avoids six near-identical spec files.

### CC7. Maps

Two maps on the portfolio page, a coordinates map and a choropleth, covering the devolved nations (Scotland, Wales,
Northern Ireland) and one English mayoral strategic authority (MSA) region, as discussed in class.

- **Coordinates map.** The Renewable Energy Planning Database (DESNZ, quarterly) tracks UK renewable projects above
  150kW through planning, with site coordinates.
  https://www.gov.uk/government/publications/renewable-energy-planning-database-quarterly-extract
- REPD coordinates are British National Grid eastings and northings, so convert them to latitude and longitude
  (EPSG 27700 to EPSG 4326, e.g. with pyproj).
- **Choropleth.** DESNZ local authority data on electricity consumption or renewable capacity, filtered to the MSA's
  councils with the ONS local authority to combined authority lookup.
- Boundaries from the ONS Open Geography Portal (https://geoportal.statistics.gov.uk), simplified and converted to
  TopoJSON with mapshaper (https://mapshaper.org) to keep files small.
- Check Northern Ireland coverage table by table.
- Worked examples are in the course maps folder
  (https://github.com/RDeconomist/RDeconomist.github.io/tree/main/charts/maps).

### CC8. Big data

Two charts from the AutoCPI prices dataset provided in class, with an explanation of 50 words or fewer.

- Access is through the class Colab notebooks. The data is daily from 2023 (Davies and McElvoy 2024, Davies and
  Hellings 2025).
- Collapse the data before plotting, since thousands of points per product slow the page.
- The dataset is fixed, so the energy theme only applies if it covers energy-related products.

### CC9. Two interactive charts

Interactivity beyond tooltips and simple colour selection, such as a slider, dropdown or clickable legend.

- Generation mix by fuel with a clickable legend (a point selection with `"bind": "legend"`) or a date brush.
- A dropdown (`"bind": {"input": "select"}`) switching between regions or fuels.
- Data from Energy Trends, NESO or the Carbon Intensity API.

### CC10. Advanced analysis and machine learning

**Advanced chart (1 point).** Something beyond a standard line, bar or scatter, such as a bubble chart, distribution
histogram, de-trended series, shock analysis, difference-in-differences or heat map.

- A heat map of electricity demand by hour of day and month, from NESO's historic demand data
  (https://www.neso.energy/data-portal/historic-demand-data, yearly files of half-hourly data).

**Machine learning (1 point).** A hypothesis of 25 words or fewer, analysis with sklearn in a public Colab notebook,
inputs as a standardised X matrix (and a standardised y vector if supervised), at least one chart, and a comment of
25 words or fewer.

- One candidate is k-means on daily demand profiles, one row per day with 48 half-hourly values, standardised.
- Clock-change days have 46 or 50 settlement periods, so drop or adjust them before building 48-column profiles.
- Choose k with an elbow or silhouette plot, then show clusters as average daily profiles or in two dimensions with
  PCA.

## Shared notes

- Test every live data URL in the Vega Editor before it goes on the page.
- NESO's data portal API is rate-limited, so space out looped requests
  (https://www.neso.energy/data-portal/api-guidance).
- Half-hourly data grows quickly. Aggregate in the notebook and commit only what the chart needs, since the page will
  carry around twenty charts.
- NESO, Elexon and Carbon Intensity data cover Great Britain only.
- Word limits are hard caps (CC3, CC4, the CC5 scraper, CC8, CC10).
