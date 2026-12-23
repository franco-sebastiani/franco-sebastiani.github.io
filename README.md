# franco-sebastiani.github.io

Website for PP434 Automated Data Visualisation for Policymaking (LSE), published with GitHub Pages at
https://franco-sebastiani.github.io. It has two graded pages. The portfolio works through ten Coding Challenges with
UK energy data, and the final project examines UK critical minerals supply dependence, measured against the UK
Critical Minerals Strategy (Vision 2035).

## Repository layout

| Path | Contents |
| --- | --- |
| `index.html` | Landing page linking to the portfolio and the final project |
| `portfolio.html` | The ten Coding Challenges, one section each |
| `DevolutionDashboard.html` | The UK devolution dashboard for Challenge 6 |
| `project.html` | Final project page |
| `assets/` | Shared stylesheet, site icons and images |
| `challenges/` | Everything the portfolio needs, one folder per Challenge (`ccNN/`), and `PORTFOLIO_PLAN.md` with working notes on each Challenge |
| `specs/` | Vega-Lite specifications for the project charts, named by chart ID |
| `config/minerals.toml` | The 38 UK critical and growth minerals with their HS (CN8) codes |
| `config/sources.toml` | The project's data sources (name, link and licence), for the line under each chart |
| `pipeline/` | Scripts that retrieve and prepare the project data, with one script per chart in `pipeline/charts/` |
| `data/raw/` | Raw data as retrieved (kept local, not committed) and the retrieval log |
| `data/interim/` | All minerals' trade records in one labelled table, and the retrievals behind it (kept local, not committed) |
| `data/processed/` | The chart tables the project page loads, and `manifest.json` with each chart's source, coverage and retrieval date |
| `notebooks/` | Project exploration notebooks, numbered in the order they were written, each opening with the same setup cell |
| `Makefile` | One command per pipeline stage (`make` lists them) |
| `run.sh`, `tools/` | Run a script, notebook or make command and save its output to `output.txt` |
| `.nojekyll` | Tells GitHub Pages to publish the files as they are, without a Jekyll build |

## Data sources

### Project

- **HMRC Overseas Trade Statistics**, via the [uktradeinfo API](https://www.uktradeinfo.com/api-documentation/).
- **Critical Minerals technical annex** (Department for Business and Trade). Mineral lists from Annex 1 and HS code
  definitions from Annex 5, Table 3, transcribed into `config/minerals.toml`. Open Government Licence v3.0.
- **World Bank World Development Indicators**, via the World Bank Indicators API, loaded live in the browser.

Methodological choices, such as why trade data starts in January 2022, are documented in [DATA.md](DATA.md).

### Portfolio

Each chart credits its source in its subtitle, and [PORTFOLIO_PLAN.md](challenges/PORTFOLIO_PLAN.md) lists the
sources by Challenge. Data work for the Challenges that require it runs in public Colab notebooks, linked from each
Challenge, with copies in `challenges/`.

## Reproducing the project data

Raw data is not committed to this repository. The pipeline rebuilds it, one `make` command per stage (`make` on its
own lists them, and the `Makefile` shows which script each one runs).

```
make setup    # create the virtual environment (.venv) and install the pinned packages
make data     # fetch everything from the HMRC API, then build (a full pull takes a while)
make build    # rebuild from the raw data already fetched, without calling the API
```

The project was built with Python 3.13 (check with `python3 --version` before `make setup`), and `requirements.txt`
pins the package versions. To keep a copy of a command's output in `output.txt`, run it through `run.sh`, for example
`./run.sh build`.

`build_charts.py` saves each chart's table to `data/processed/` and records in `data/processed/manifest.json` the
chart's source, the months its data covers and when that data was retrieved, which the project page shows under each
chart. `update_live_specs.py` points the live World Bank chart at the current top suppliers in the HMRC chart tables
and adds it to the manifest. It makes no API calls itself, since the chart loads its data in the browser.

Every pipeline retrieval appends a line to `data/raw/retrieval_log.jsonl` (committed) with the timestamp, source,
query URL, row and page counts, and a SHA-256 hash of the saved file. The API returns rows in no guaranteed order, so
the fetch scripts sort them by every field before saving. The same data then always produces the same file, and
rerunning a fetch shows through the hashes whether the source data has changed. Each mineral's pull is also checked
for repeated record keys, which would mean the API's order shifted between pages. Files from the pull of 16 October
2026 kept the API's order, so the first sorted pull logs new hashes even where the data is unchanged.
`build_interim.py` matches each raw file to its log line by name and hash, which is where the manifest's retrieval
dates come from, and stops if a raw file no longer matches. Saving and logging are handled by the shared module
`pipeline/retrieval.py`, and HMRC API access (pagination, retries, batched code filters, and a pause before each
request to stay within the API's limit of 60 requests a minute) by `pipeline/hmrc_api.py`.
