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
| `PORTFOLIO_PLAN.md` | Working notes on each Challenge's requirements and data |
| `assets/` | Shared stylesheet, site icons and images |
| `specs/` | Vega-Lite chart specifications, named by chart ID for the project and prefixed `ccNN_` for the portfolio |
| `config/minerals.toml` | The 38 UK critical and growth minerals with their HS (CN8) codes |
| `pipeline/` | Scripts that retrieve and prepare the project data |
| `data/raw/` | Raw data as retrieved (kept local, not committed) and the retrieval log |
| `data/interim/` | All minerals' trade records in one labelled table (kept local, not committed) |
| `data/processed/` | Processed data the project charts load |
| `data/portfolio/` | Data behind the portfolio charts |
| `notebooks/` | Project exploration notebooks (`explore_`) and copies of the portfolio's Colab notebooks (`ccNN_`) |
| `run.sh`, `tools/` | Run a script or notebook and save its output to `output.txt` |

## Data sources

### Project

- **HMRC Overseas Trade Statistics**, via the [uktradeinfo API](https://www.uktradeinfo.com/api-documentation/).
- **Critical Minerals technical annex** (Department for Business and Trade). Mineral lists from Annex 1 and HS code
  definitions from Annex 5, Table 3, transcribed into `config/minerals.toml`. Open Government Licence v3.0.
- **World Bank World Development Indicators**, via the World Bank Indicators API, loaded live in the browser.

Methodological choices, such as why trade data starts in January 2022, are documented in [DATA.md](DATA.md).

### Portfolio

Each chart credits its source in its subtitle, and [PORTFOLIO_PLAN.md](PORTFOLIO_PLAN.md) lists the sources by
Challenge. Data work for the Challenges that require it runs in public Colab notebooks, linked from each Challenge,
with copies in `notebooks/`.

## Reproducing the project data

Raw data is not committed to this repository. It is rebuilt by running the pipeline scripts. Requires Python 3.11+
(check with `python3 --version` before creating the environment).

```
python3 -m venv .venv --prompt pp434
source .venv/bin/activate
pip install -r requirements.txt
python pipeline/fetch_lookups.py
python pipeline/fetch_ots.py
python pipeline/build_interim.py
python pipeline/build_charts.py
python pipeline/update_live_specs.py
```

`update_live_specs.py` points the live World Bank chart at the current top suppliers in the HMRC chart tables. It makes
no API calls itself, since the chart loads its data in the browser.

Every pipeline retrieval appends a line to `data/raw/retrieval_log.jsonl` (committed) with the timestamp, source,
query URL, row and page counts, and a SHA-256 hash of the saved file. Rerunning a script and comparing hashes shows
whether the source data has changed since the original pull. Saving and logging are handled by the shared module
`pipeline/retrieval.py`, and HMRC API access (pagination, retries, batched code filters) by `pipeline/hmrc_api.py`.
