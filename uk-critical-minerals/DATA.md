# Data notes

Methodological choices behind the data used in this project, and the reasons for them.

## Time coverage: from January 2022

Trade data is retrieved from January 2022 (`MonthId` 202201) onwards, for three reasons.

### 1. Consistent measurement of imports

Supply dependence is measured with import data, and January 2022 is the first month in which all UK imports are
collected the same way. Until the end of 2021, imports into Great Britain from the EU were collected through the
Intrastat survey of traders, while imports from the rest of the world came from customs declarations. From
January 2022, GB imports from the EU are also compiled from customs declarations (Intrastat continues only for trade
between Northern Ireland and the EU). HMRC reports a break in the EU import series at that point, so shares by
supplier country before and after January 2022 would rest on different collection methods.

Exports have a similar break one year earlier: GB exports to the EU have been compiled from customs declarations
since January 2021.

Sources:

- HMRC, [UK overseas trade in goods statistics: methodology notes](https://www.gov.uk/government/statistics/uk-overseas-trade-in-goods-statistics-july-2025/uk-overseas-trade-in-goods-statistics-july-2025-methodology-notes)
- ONS, [Understanding the latest changes to UK trade figures with the EU](https://blog.ons.gov.uk/2022/03/11/understanding-the-latest-changes-to-uk-trade-figures-with-the-eu) (March 2022)

### 2. Consistent commodity codes

The HS codes in `config/minerals.toml` come from Annex 5 of the Critical Minerals technical annex and are current
codes. The HS2022 revision of the Harmonized System took effect in January 2022, and before it some of these codes did
not exist in their current form. Starting in January 2022 avoids gaps in a series that come from code changes rather
than from changes in trade.

### 3. Alignment with the policy timeline

The UK published its first Critical Minerals Strategy in July 2022. Starting in January 2022 covers the whole period
from the first strategy to the current one (Vision 2035, November 2025), which matches the question of how UK supply
dependence compares with the strategy's targets.

### Caveats

- **Shorter history.** The series has no baseline before 2022, so longer-term trends cannot be shown.
- **Possible over-recording of imports in 2022.** Under Staged Customs Controls, some customs declarations were
  submitted late, and the ONS notes that 2022 imports may be over-recorded as a result. The affected declarations
  cannot be identified, so no adjustment is possible.
  Source: ONS, [Impact of trade in goods data collection changes on UK trade statistics](https://www.ons.gov.uk/economy/nationalaccounts/balanceofpayments/articles/impactoftradeingoodsdatacollectionchangesonuktradestatistics/latest)
- **Price effects in 2022.** Russia's invasion of Ukraine in February 2022 pushed up prices for several commodities,
  which affects shares measured by value.

## Dates in the chart tables

Every chart table in `data/processed/` has a `date` column, placed first, as a tidy table places its index. Dates
follow ISO 8601 (`YYYY-MM-DD`) and mark the first day of the period a row covers: a month is dated by its 1st, a
quarter or half-year by the 1st of its first month, and a year by 1 January. A table that covers a single period (the
industries in 2024) has the same date on every row, so the file states its own period. The rule
lives in `period_start()` and `single_period()` in `pipeline/processing.py`, which every chart script uses for its
dates. Other date columns hold an exact day in the same form, such as `china_controls_announced`, the day China
announced export controls on a mineral. The only other ISO form is the manifest's `coverage`, a span written
`first/last`. Where a chart draws a point within its period, such as the middle of the month, is set in the chart's
spec, not in the data.

## Suppressed data

HMRC withholds some trade data at the request of businesses or government departments. A suppression applies to one
commodity code and flow, at one of three levels: Level 1 publishes nothing; Level 2 publishes only totals, with partner
countries and ports withheld; Level 3 publishes only total value. Level 2 rows appear in the data under the partner
"Confidential Country" (`CountryId` 977), with `SuppressionIndex` 2. Level 1 leaves no rows at all.

Suppressions affecting the codes in `config/minerals.toml` (current list checked 16 October 2026):

- **Zinc**: zinc oxide imports (28170000) are Level 2 throughout, so the partner country is unknown for about 36% of
  zinc's import value.
- **Silicon**: two ferro-silicon codes (72022100, 72022990) were Level 2 until August 2024; partner countries are
  published from September 2024. This is a break in the series.
- **Sodium**: sodium hydroxide exports (28151100) are Level 1 throughout. The project measures imports, so this
  does not affect it.

Sources: HMRC, [Suppressions policy](https://www.uktradeinfo.com/trade-data/suppressions-policy/) and
[Current suppressions](https://www.uktradeinfo.com/trade-data/current-suppressions/).

## Other notes on the trade data

- **Missing mass.** Some rows have a value but no net mass. By value this is under 1% for most minerals; the
  exceptions are helium (about 5%), rhenium (3%) and bismuth (2%). For platinum group metals, quantities are
  recorded in supplementary units (`SuppUnit`) instead.
- **Shared codes.** Four codes are listed under two minerals each (iron and manganese, cobalt and titanium, iridium
  and ruthenium), so totals across minerals must not count them twice.
- **EU and non-EU.** The EU split comes from the flow type, not from the Country lookup's area fields, which use
  historic groupings (they list the UK under the EU).
- **Special partners.** "Stores & Provisions" (supplies for ships and aircraft) and the UK as a partner country
  account for negligible trade.
- **Recent months are provisional.** HMRC revises recent figures, so the latest months may change in later pulls.

## Industries that depend on critical minerals

The sector chart measures the six sectors in `config/sectors.toml` by approximate gross value added (aGVA) from the
ONS Annual Business Survey, for 2024 (in the May 2026 release). The year is pinned: 2024 is the starting year of the
strategy's demand estimates (technical annex, Annex 2, Table 1), and the chart is a snapshot of the industries at the
strategy's starting point, so later years do not replace it when ONS publishes them. ONS can still revise 2024 figures
in later editions, and it decides confidentiality edition by edition, so which industries are withheld (below) can
change after a new download.

- **SIC codes are a stand-in.** Defence and energy technologies have no SIC codes of their own, so the closest codes
  represent them (the notes in `config/sectors.toml` give each choice). Energy uses electric power generation,
  transmission and distribution (35.1).
- **Published figures only.** ONS withholds some figures to protect confidentiality. Where a sector's own total is
  withheld, its published parts are added up and the withheld parts are named, so the sector's value is a minimum.
  In 2024 this affects aerospace and defence (military fighting vehicles, 30.4, and weapons and ammunition, 25.4)
  and energy (trade of electricity, 35.14).
- **aGVA is an approximation.** It comes from a business survey covering the non-financial business economy, so it
  differs from national accounts GVA and from figures published by industry associations, which define their
  sectors differently.
- **Shared calculation.** The industries' figures come from `pipeline/sectors.py`.
- **The exposure matrix.** `sector_mineral_exposure` pairs each industry with its three key minerals (18
  pairs, 11 distinct minerals) and gives each mineral's largest supplier and share of UK imports over the latest
  three complete years, as in the 60% chart, with the industry's 2024 aGVA for the stakes. Its `sector_label` column
  is the row label, built from the data: the industry's name and aGVA, with an asterisk after the name when the value
  is a minimum (for example "Energy* (£33.2bn)"), so the labels stay right whenever the table is rebuilt. For the
  chart's highlight control, the table also flags each mineral's other risks: `world_above_60` (the largest global
  producer has over 60% of global production, from `pipeline/world_production.py`, the calculation behind the world
  comparison; "No data" for borates and germanium) and `china_export_controls`. The third risk, a largest UK supplier
  below the global average for political stability, is looked up live from the World Bank in the browser, with
  `top_supplier_iso2`. The fourth, a largest global producer below the global average, is looked up the same way,
  after the browser finds each mineral's producer and its code (`world_top_producer_iso2`) in the world comparison
  table. The tooltip puts each stability risk on the line of the country it describes.

### The six sectors and the Industrial Strategy

- The six sectors and their three key minerals each come from the Critical Minerals Task and Finish Group
  report (December 2023) and the government's response (March 2024), the only published source that pairs
  sectors with specific critical minerals. They are not taken from Vision 2035.
- Vision 2035 links critical mineral demand to the Industrial Strategy's growth sectors, "including Advanced
  Manufacturing, Clean Energy Industries, Digital and Technologies, Defence and Life Sciences" (p. 6).
- Our mapping of the six to those sectors: automotive, aerospace and chemicals to Advanced Manufacturing;
  electronics to Digital and Technologies; defence to Defence; medical technologies to Life Sciences; energy to
  Clean Energy Industries.
- Caveat: the energy figure is ONS electricity supply (SIC 35.1: generation, transmission, distribution and
  trade), a stand-in. Clean Energy Industries centres on making and deploying clean energy technologies.
- The technical annex maps the 23 growth minerals to Industrial Strategy sectors in Annex 4, Table 2 (sector
  abbreviations such as AM, DT, CE, LS and EV within each mineral's calculation method). It covers growth minerals
  only, so critical minerals outside that list, such as bismuth, indium, tellurium, zinc and iron, are not mapped,
  and it excludes Defence demand, which it says is partly captured within Advanced Manufacturing. It serves as a
  cross-check on the Task and Finish Group pairings: gallium and germanium, for example, sit under Digital and
  Technologies, matching the electronics pairing.

## The 60% test

The strategy's diversification target is that no more than 60% of the UK's annual demand for any critical mineral
is imported from any one country by 2035 (Vision 2035, p. 12), measured with HMRC country of origin import data
(endnote 5). The method lives in `pipeline/supplier_shares.py`, which the 60% test, supplier map and exposure matrix
chart scripts use.

- **Demand, by weight.** UK imports of all of a mineral's Annex 5 codes together, for the 34 critical minerals
  (graphite with its natural graphite codes only), in tonnes. Weight is the strategy's own unit: the technical
  annex estimates current consumption as a 3-year average of UK imports of the Annex 5 codes in tonnes (Annex 4),
  and its demand estimates are in tonnes (Annex 2). Weight is also the steadier measure of dependence. Shares by
  value move with prices, which for these minerals are volatile (after China's export controls, import prices of
  antimony, rare earths, bismuth and germanium reached between three and five and a half times their 2022 level, as
  the price chart shows), so a supplier's share by value can change while the UK's physical dependence does not;
  and value counts refined products from processing hubs for more than their tonnage. Weight has its own limit,
  since a tonne of ore counts the same as a tonne of refined metal. Each record's weight is its net mass, except
  for the platinum group metals, which HMRC records in grams as a supplementary unit (`processing.quantity_kg`,
  also used by the price index). Like the annex for most minerals, demand counts imports only; for aluminium the
  annex also adds UK production, which would lower its share.
- **Value as a check.** The 60% tables also give the test by value (`top_supplier_by_value`,
  `top_supplier_share_by_value`). The two can differ a lot: value weights each shipment by
  price, so refined products from processing hubs count for more, while weight counts bulky raw forms for more.
  Over 2023 to 2025, three minerals are above 60% by weight (borates, bismuth and niobium) and two by value (lithium
  and vanadium). Lithium sits right at the line by weight (59.4% from Belgium, against 66.4% by value). The data
  checks notebook (`notebooks/data_checks.ipynb`) compares the two, mineral by mineral.
- **Largest supplier.** The named country of origin with the most imports of the mineral in the period. Its share
  is its imports over all the mineral's imports, confidential ones included.
- **Uncertain.** Confidential imports cannot be credited to any country, so a mineral is marked "Uncertain" when
  its share is within 60% but would exceed it if every confidential import had come from the largest supplier.
- **Period.** The latest three complete calendar years together (`top_supplier_share_3_years`), since the annex
  estimates current consumption from a 3-year average of UK imports. The three years move forward as each year
  completes.
- **No floor.** The strategy sets no minimum, so minerals imported in small amounts are tested like the rest.
  Their imports are in the tables (`imports_tonnes`, `imports_gbp_m`), since a few shipments can decide their
  largest supplier.
- **The weight check.** Imported records were checked over 2023 to 2025 for implausible prices per tonne, against
  the typical (median) record of the same CN8 code, since products within a mineral differ in price; a record under
  a quarter or over four times the typical price counts as an outlier. Setting the outliers aside changes no
  mineral's verdict, so every record is kept. It does change the largest supplier of rhenium, germanium, hafnium,
  magnesite, cobalt, tin, helium and silicon, and outliers carry most of the weight of rare earths, helium, graphite,
  rhenium, cobalt and germanium, whose prices vary widely within a code; for these minerals the named supplier is
  less certain than the verdict. Records with a value but no weight are at most 3.4% of a mineral's import value
  (helium). Platinum's weight is mostly not platinum: its Annex 5 codes include waste and scrap, such as spent
  catalysts, whose weight is mostly carrier material (its imports weigh 8,203 tonnes over 2023 to 2025, against a
  world mine output of the order of 170 tonnes of platinum a year), so its weight shares mostly reflect those flows,
  and its value shares are the better guide.
  The data checks notebook (`notebooks/data_checks.ipynb`) reruns these checks.
- **Shared codes.** Iridium and ruthenium share their codes, so their results are identical.
- **Supplier codes.** The 60% tables also carry the largest supplier's ISO two-letter code (`top_supplier_iso2`;
  Serbia's pre-ISO HMRC code XS becomes RS), which the supplier stability chart uses to look up each supplier's
  World Bank governance score live, in the browser.
- **The supplier map.** `supplier_shares_3_years` holds every supplier country's share of each mineral by weight
  over the same three years, calculated the same way, in wide form for the dropdown map (one row per country, one
  column per mineral, 0 where a country supplied none of it). The map joins it to the World Atlas world map, linked
  from the course library, by the ISO 3166-1 numeric code, which comes from HMRC's two-letter codes through
  `pycountry`. HMRC codes Serbia XS, the pre-ISO code, so it is converted to RS; Kosovo (XK) has no ISO code and
  cannot be drawn. Confidential imports count in each share's total but belong to no country, so they never appear
  on the map.

## World production

The world comparison chart (`world_vs_uk_concentration`) sets each mineral's 60% test result beside the share of
its world production that comes from the largest producing country, both over 2023 to 2025. The 60% test measures
the country of origin of UK imports, often the last country to process them, so the comparison shows where the
UK's supply looks more diversified than the world's production behind it.

- **UK side.** The largest supplier's share of UK imports by weight, exactly as in the 60% chart.
- **World side.** USGS Mineral Commodity Summaries world production by country: 2023 from the 2025 edition's world
  data file, and 2024 and 2025 from the 2026 edition, whose 2025 figures are estimates (each edition gives the
  previous year as final and the latest as estimated). Each country's production is added up over the three years
  and divided by the three years' world totals. `USGS_SERIES` in `pipeline/world_production.py`, which the world
  comparison and the industry matrix share, names each mineral's series in both editions.
- **Stage of production.** Mining where USGS reports it; otherwise the one stage it reports: refining for bismuth,
  indium and tellurium (by-products USGS records once refined), primary production for gallium, smelting for
  aluminium and magnesium, and silicon metal for silicon. Titanium adds ilmenite and rutile, and helium adds the
  two United States rows of the 2025 edition.
- **Left out (7).** Germanium, hafnium, iridium, rhodium, ruthenium and sodium, which have no world figures by
  country in both editions, and borates, which USGS reports in forms that differ from country to country.
- **Checks.** The build stops if the UK years are not 2023 to 2025, or if a mineral's world total changes more than
  twofold between years, which would show a change of unit between editions. Units agree across the editions; the
  2025 edition labels titanium concentrates in metric tons, but its figures match the 2026 edition's thousand metric
  tons, so it is a labelling slip, not a different unit.
- **Same country.** `same_country` marks the minerals whose largest UK supplier is also the largest world producer:
  five, all China (graphite, rare earth elements, silicon, tin and tungsten). The two sources name a few countries
  differently, and some of their names read awkwardly on a chart, so both pass through one list of display names,
  `COUNTRY_NAMES` in `pipeline/processing.py`, as the tables are built: DR Congo for HMRC's Congo (Dem. Rep) and
  USGS's Congo (Kinshasa), Republic of the Congo for Congo (Republic) and Congo (Brazzaville), Myanmar for Burma,
  and South Korea for Korea, Republic of. The same country then has the same name on every chart, and the two
  sources compare directly.
- **Caveats.** The two sides measure different things: the UK side is the weight of every product in a mineral's
  Annex 5 codes, by country of origin, and the world side is output at one stage, by producing country. Figures
  USGS withholds (W, for some United States production) are missing from the country sums but can be part of the
  world totals, and "Other countries" is never taken as the largest producer. The chart shows a gap between the two
  measures, not a traced supply chain: it cannot show where a supplier's own material came from.

## Supplier stability (live)

The supplier stability chart (`specs/supplier_stability.json`) shows, for each critical mineral, the political
stability of either its largest UK supplier, the one in the 60% test, or its largest global producer, the one in the
world comparison, chosen with a control under the chart. Like the industry chart's stability risks, it is live:
it reads the 60% table (`top_supplier_share_3_years`) and, every time the page loads, fetches each country's latest
score from the World Bank API in the browser, so new World Bank releases appear without running the pipeline.

- **The score.** The Worldwide Governance Indicators' political stability estimate (`GOV_WGI_PV_EST`, in the World
  Development Indicators since the 2025 revision of the WGI methodology), which captures perceptions of how likely
  power is to be destabilised, including by politically motivated violence. Estimates are in standard units, about
  −2.5 to +2.5, scaled so that the average country scores 0, which the chart marks as the global average. The
  request asks for each country's most recent value (`mrnev=1`).
- **The join.** The browser matches each mineral's `top_supplier_iso2` to the World Bank's two-letter country code.
  The World Bank publishes no figures for Taiwan, indium's largest supplier, so indium has no score, and its row in
  the supplier view says so. In the producer
  view, the browser first looks up each mineral's largest producer in the world comparison table, with its code
  (`world_top_producer_iso2`, from `USGS_ISO2` in `pipeline/world_production.py`), then that country's score. Both
  views keep the supplier view's order, sorted by the UK suppliers' scores, so switching moves each mineral's dot
  along its own row. The seven minerals without comparable USGS figures have no producer; in the producer view their
  rows stay, marked as having no comparable data.
- **The UK line.** The UK's own score, from the same request, as a second reference: suppliers to its left are less
  stable than the UK.
- **Why governance matters.** The EU's critical raw materials assessment measures supply risk as the concentration
  of supply, with the Herfindahl-Hirschman Index, weighted by the governance of the supplying countries, with the
  Worldwide Governance Indicators, and adjusted for trade restrictions, recycling and substitution ([European
  Commission](https://single-market-economy.ec.europa.eu/sectors/raw-materials/areas-specific-interest/critical-raw-materials_en);
  [European Environment Agency](https://www.eea.europa.eu/en/circularity/thematic-metrics/materialsandwaste/evolution-of-eu-raw-materials-supply-risk)).
  Concentration becomes a supply risk in proportion to how likely the supplying countries are to disrupt supply,
  the reasoning behind this chart's heading. The producer view follows the EU in scoring producing countries,
  though only the largest one for each mineral, where the EU weights every producer by its share; the supplier view
  scores the UK's largest supplier instead. Both use one of the six governance indicators, political stability,
  where the EU combines all six.
- **Caveats.** The scores rest on perceptions (surveys and expert assessments), and political stability is one
  dimension of supply risk, not all of it. The Vision 2035 target counts shares, not who the supplier is, so this
  chart adds a dimension the target leaves out.
- **In the manifest.** `pipeline/update_live_specs.py` records the chart, with its World Bank address and sources,
  and stops if the spec no longer requests that address.

## Import prices

The price index follows what UK importers paid for each of the 34 critical minerals, month by month, with 2022 = 100.
Its selection and method live in one place, `pipeline/prices.py`, which the price chart script and the USGS price
check notebook use. The price chart draws `import_prices_before_after_controls` as a dumbbell chart: for each mineral
under Chinese export controls, the median of its monthly changes from its 2022 average before and after the controls
(`china_controls_period`), joined by a line; for each mineral without controls, the median of all its months since
2022. A month counts as after only if it starts on or after the announcement day, so the month of the announcement
counts as before. Medians show the typical month and leave out volatility.

- **Fixed 2022 weights.** Each CN8 code's price per kg (value divided by quantity) is compared with its own 2022
  price, and a mineral's index weights these comparisons by each code's share of the mineral's 2022 import value.
  Without fixed weights, a shift towards dearer products would look like a price rise. Titanium shows the size of
  this effect. Its price per kg across all its products rose about 2.5 times between 2022 and the first half of
  2026, almost entirely because the UK bought more of its dearer products, while its index stays close to 100.
- **Geometric mean.** The comparisons are averaged geometrically (a geometric Laspeyres index), so one odd price,
  such as a small consignment declared at an implausible price per kg, cannot dominate a mineral's index. With an
  arithmetic mean, single consignments pushed manganese, iron and rhenium to between 8 and 78 times their 2022
  level in one half-year.
- **Quantities.** Net mass, except for the platinum group metals of HS 7110, which use their supplementary unit
  (grams), since their net mass is missing or rounded for many shipments.
- **Coverage.** Complete periods from January 2022. Codes with no imports in 2022 have no base price and are
  left out of their mineral's index, and a mineral with no priced imports in a period has no row for it (by month,
  about 1% of mineral-months). Each period's `date` is its first day, as in every chart table.
- **Small volumes are noisy.** Gallium, tellurium and rhenium arrive at around a tonne a year or less, and
  germanium, iridium, ruthenium and rhodium at a few tonnes, so their indices move with individual shipments.
  Iridium and ruthenium share their codes, so their indices are identical. A single month is noisier still, and for
  these minerals the latest month can rest on a few kilograms.
- **Unit values, not market prices.** The index reflects what UK importers paid per kg, which also depends on
  quality and on the mix of products within each code.
- **Export controls.** The nine critical minerals China has put under export control, and the day each control was
  announced, are recorded in `config/minerals.toml` (`china_controls_announced`), from the announcements of China's
  Ministry of Commerce and General Administration of Customs as recorded by Global Trade Alert. The controls
  announced in 2023 and 2024 came into force later (gallium and germanium on 1 August 2023, graphite on 1 December
  2023, antimony on 15 September 2024); those of 2025 took effect on the day. A price rise after a control is
  consistent with its effect but does not prove it, since world prices move for many reasons.
- **Checked against USGS prices.** The USGS price check notebook (`notebooks/usgs_price_check.ipynb`) compares each
  mineral's change from 2022 to 2025 with the annual price the USGS Mineral Commodity Summaries publish, for the 31
  critical minerals USGS prices (none for helium, magnesite or sodium). The changes correlate at about 0.8 (in logs),
  and in both sources the minerals under Chinese export controls rose more than the rest. USGS prices are mostly
  international benchmarks from price agencies and exchanges, in US dollars, annual, and estimated for 2025, so they
  check the index but cannot replace it: they end in 2025, they are not what the UK paid, and some are US prices. The
  notebook lists where the two differ and why.
- **The USGS file.** It is saved as published, in Windows-1252 encoding. Its figures include codes (W withheld,
  NA not available) and ranges, which `load_usgs()` in `pipeline/processing.py` turns into missing values.
