# franco-sebastiani.github.io

Website for PP434 Automated Data Visualisation for Policymaking (LSE), published with GitHub Pages at
https://franco-sebastiani.github.io. It has two graded pages. The portfolio works through ten Coding Challenges with
UK energy data, and the final project examines UK critical minerals supply dependence, measured against the UK
Critical Minerals Strategy (Vision 2035).

## Repository layout

The website's pages and the files they share sit at the root. Everything that concerns only the portfolio or only
the final project lives in its own folder.

| Path | Contents |
| --- | --- |
| `index.html` | Landing page linking to the portfolio and the final project |
| `portfolio.html` | The ten Coding Challenges, one section each |
| `DevolutionDashboard.html` | The UK devolution dashboard for Challenge 6 |
| `project.html` | Final project page |
| `assets/` | Stylesheet, site icons and images shared by every page |
| `challenges/` | Everything only the portfolio uses, one folder per Challenge (`ccNN/`), and `PORTFOLIO_PLAN.md` with working notes on each Challenge |
| `uk-critical-minerals/` | Everything only the final project uses (data pipeline, data, chart specifications, notebooks), documented in its own [README](uk-critical-minerals/README.md) |
| `.nojekyll` | Tells GitHub Pages to publish the files as they are, without a Jekyll build |
