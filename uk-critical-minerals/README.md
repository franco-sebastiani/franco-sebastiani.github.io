# UK critical minerals

The data behind the final project of PP434 Automated Data Visualisation for Policymaking (LSE), which examines UK
critical minerals supply dependence, measured against the UK's Vision 2035: Critical Minerals Strategy. The project
page is [`project.html`](../project.html) at the root of the repository, published at
https://franco-sebastiani.github.io/project.html.

## Charts

The six charts on the project page, in the order of its argument. Each has a spec in `specs/`, and each except the
supplier stability chart has a table in `data/processed/`, built by the script of the same name in `pipeline/charts/`.

| | Chart | Chart ID | Data |
| --- | --- | --- | --- |
| 1 | Share of UK imports from each mineral's largest UK supplier | `top_supplier_share_3_years` | HMRC |
| 2 | The countries that supply the UK's critical minerals | `supplier_shares_3_years` | HMRC, World Atlas |
| 3 | Concentration of UK critical mineral imports and global production | `world_vs_uk_concentration` | HMRC, USGS |
| 4 | UK import prices of critical minerals | `import_prices_before_after_controls` | HMRC, Global Trade Alert |
| 5 | Political stability of the UK's largest suppliers and global producers | `supplier_stability` | The tables of charts 1 and 3, World Bank (live) |
| 6 | UK's industries supported by critical minerals | `sector_mineral_exposure` | ONS, Task and Finish Group, HMRC, USGS, World Bank (live) |

## Folder layout

| Path | Contents |
| --- | --- |
| `config/minerals.toml` | The 34 UK critical minerals with their HS (CN8) codes, and the date China announced export controls on nine of them |
| `config/sources.toml` | The project's data sources (name, link and licence), for the line under each chart |
| `config/sectors.toml` | UK industries that depend on critical minerals, with their SIC 2007 codes and three key minerals each |
| `pipeline/` | Scripts that retrieve and prepare the data; shared modules (`processing.py` for loaders and shared rules, `prices.py` for the import price index, `supplier_shares.py` for the 60% test, `world_production.py` for USGS world production, `sectors.py` for the industries); and one script per chart in `pipeline/charts/` |
| `data/raw/` | Raw data as retrieved (kept local, not committed) and the retrieval log |
| `data/interim/` | One labelled table per source (HMRC trade records, the ONS industry table), each with the retrievals behind it (kept local, not committed) |
| `data/processed/` | The chart tables the project page loads, and `manifest.json` with each chart's sources, coverage and retrieval date |
| `specs/` | Vega-Lite specifications for the project charts, named by chart ID |
| `notebooks/` | Notebooks, each opening with the same setup cell and saved with its outputs: `hmrc_trade_data` (the HMRC trade data and the download's completeness), `raw_trade_data` (the raw data and the decisions it led to), `world_bank_data` (the World Bank data behind the stability charts), `usgs_price_check` (the import price index against USGS market prices) and `data_checks` (the records behind the 60% test) |
| `Makefile` | One command per pipeline stage (`make` lists them) |
| `run.sh`, `tools/` | Run a script, notebook or make command and save its output to `output.txt` |
| `requirements.txt` | The Python packages, pinned to the versions the project was built with |
| `DATA.md` | Methodological choices about the data |

## Data sources

- **HMRC Overseas Trade Statistics**, via the [uktradeinfo API](https://www.uktradeinfo.com/api-documentation/).
- **Critical Minerals technical annex** (Department for Business and Trade). Mineral lists from Annex 1 and HS code
  definitions from Annex 5, Table 3, transcribed into `config/minerals.toml`. Open Government Licence v3.0.
- **World Bank World Development Indicators**, via the World Bank Indicators API, loaded live in the browser,
  including the Worldwide Governance Indicators' political stability estimate for the supplier stability and
  industry charts. CC BY 4.0.
- **ONS Annual Business Survey** (Non-financial business economy, UK: Sections A to S), downloaded as a spreadsheet,
  for the size of each industry by SIC 2007 class. Open Government Licence v3.0.
- **Critical Minerals Task and Finish Group** report (DBT, December 2023) and the government response (March 2024),
  for the industries that depend on critical minerals and the key minerals of each, transcribed into
  `config/sectors.toml`.
- **China's export controls** on critical minerals, the date each was announced, from the announcements of China's
  Ministry of Commerce and General Administration of Customs as recorded by Global Trade Alert, in
  `config/minerals.toml`.
- **USGS Mineral Commodity Summaries** (2026 and 2025 data releases), downloaded from ScienceBase, for annual
  market prices that check the import price index (`notebooks/usgs_price_check.ipynb`), and world production by
  country for the world comparison chart. Public domain (CC0 1.0).
- **World Atlas TopoJSON**, the world map for the supplier map, linked from the PP434 course library. ISC licence,
  with map data from Natural Earth (public domain).

Methodological choices, such as why trade data starts in January 2022, are documented in [DATA.md](DATA.md).

## Visual language

All charts share one theme, [`assets/vega-theme.json`](../assets/vega-theme.json), which `assets/charts.js` applies
to every chart, so fonts, colours, axes and legends are set in one place, as the Economics Observatory's
visualisation guidelines recommend. A spec sets only what is specific to its chart. To preview a spec in the Vega
Editor with the site's look, paste the theme into the editor's Config tab.

| Element | Rule |
| --- | --- |
| Main data colour | Blue `#2171b5` (ColorBrewer Blues, step 7), for every mark that has no special meaning |
| Above 60% | Red `#cb181d`, and only that; always paired with position past the 60% line or a label (double encoding) |
| Shares on a scale | Light to dark blue up to 60% (`#c6dbef` to `#08306b`, ColorBrewer Blues steps 3 to 9), red above |
| Before and after China's export controls | Light blue `#6baed6` (ColorBrewer Blues, step 5) before, the main blue after; grey `#8c959f` for minerals without controls |
| No data | One light grey (`#eeeeee`) |
| Structure | Axes, ticks, labels, axis titles, legends and annotations in grey `#57606a` |
| Reference lines | The 60% target solid; comparisons dashed (the UK) or dotted (the global average); neutral guides light grey |
| Text | The page's system font; titles describe what the chart shows, subtitles name the measure, unit and period; sources go in the caption under each chart |
| Numbers in tooltips | One decimal, set once in the theme; a spec sets its own format only where another precision means something (tonnes as whole numbers) |
| Units | On the values, not in axis or legend titles ("60%", "+200%"), as in the tooltips; the stability score, an index without a unit, stays bare. On phones, charts 3 and 4 show fewer labels but always 60% and 0% respectively |

Every blue comes from ColorBrewer's Blues scale and the red from its Reds scale, research-based scales designed for
ordered data, so the blues read as one family. Blue and red stay distinguishable for the three common types of
colour blindness, while red and green do not (PP434 Lecture 3). A simulation of those three types (Machado, Oliveira
and Fernandes, 2009) keeps every pair of colours the charts rely on clearly distinguishable, with a colour
difference (CIE76 ΔE) of at least 13; the closest pair is the palest blue and the no-data grey on the map. The main
blue (5.1:1) and the red (5.7:1) contrast with the white chart background, and every text colour at least 6:1.

Interaction follows the argument. The comparison of UK suppliers with global producers shows, at first glance, what
the 60% target shows: most minerals sit below the UK's 60% line. Hovering over or tapping a mineral reveals its
largest UK supplier beside its largest global producer: gallium's largest UK supplier is the Netherlands, while China
produces 99% of it. Like the concentration the target does not measure, the detail takes a deliberate look to find.
The chart still works without interaction, since the minerals above the global 60% line are visible to every reader
and the page text states the finding. It shows a gap between two measures, not a traced supply chain. The stability
chart's switch works in the same spirit: the largest UK suppliers look mostly stable until the switch shows the
largest global producers, and each mineral keeps its row, so its dot visibly moves. The industry chart's control
highlights the minerals with each risk in turn rather than layering all of them at once.

## Reproducing the data

Raw data is not committed to the repository. The pipeline rebuilds it, one `make` command per stage, run from this
folder (`make` on its own lists them, and the `Makefile` shows which script each one runs).

```
cd uk-critical-minerals
make setup    # create the virtual environment (.venv) and install the pinned packages
make data     # fetch everything (HMRC API, ONS and USGS files), then build (a full pull takes a while)
make build    # rebuild from the raw data already fetched, without calling the API
make notebooks  # rerun every notebook and save its outputs (hmrc_trade_data and world_bank_data query the APIs)
```

The project was built with Python 3.13 (check with `python3 --version` before `make setup`). To keep a copy of a
command's output in `output.txt`, run it through `run.sh`, for example `./run.sh build`.

`build_charts.py` saves each chart's table to `data/processed/` and records in `data/processed/manifest.json` the
chart's sources, the period its data covers and when that data was retrieved, which the project page shows under each
chart. `update_live_specs.py` checks that the supplier stability chart still requests its fixed World Bank address
and adds it to the manifest. It makes no API calls itself, since the charts load their World Bank data in the browser.

Every pipeline retrieval appends a line to `data/raw/retrieval_log.jsonl` (committed) with the timestamp, source,
query URL, row and page counts, and a SHA-256 hash of the saved file. The API returns rows in no guaranteed order, so
the fetch scripts sort them by every field before saving. The same data then always produces the same file, and
rerunning a fetch shows through the hashes whether the source data has changed. Each mineral's pull is also checked
for repeated record keys, which would mean the API's order shifted between pages. Files from the pull of 16 October
2026 kept the API's order, so the first sorted pull logged new hashes even where the data was unchanged.
`build_interim.py` matches each raw file to its log line by name and hash, which is where the manifest's retrieval
dates come from, and stops if a raw file no longer matches. Saving and logging are handled by the shared module
`pipeline/retrieval.py`, and HMRC API access (pagination, retries, batched code filters, and a pause before each
request to stay within the API's limit of 60 requests a minute) by `pipeline/hmrc_api.py`.
