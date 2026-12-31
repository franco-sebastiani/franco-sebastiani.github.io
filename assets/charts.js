// Draws every chart on the project page and writes its caption from the pipeline's manifest.
//
// Each chart sits in <figure data-chart="CHART_ID"> with an empty <div> and <figcaption> inside. The spec is
// specs/CHART_ID.json and the caption comes from data/processed/manifest.json, which the pipeline rewrites on
// every build, so sources, periods and retrieval dates update with the data and are never typed by hand.

const PROJECT = "/uk-critical-minerals";
const MANIFEST = `${PROJECT}/data/processed/manifest.json`;

// "2023-01" -> "January 2023"; "2026-12-23" -> "23 December 2026"
function formatMonth(value) {
  const [year, month] = value.split("-").map(Number);
  return new Date(Date.UTC(year, month - 1, 1))
    .toLocaleDateString("en-GB", { month: "long", year: "numeric", timeZone: "UTC" });
}

function formatDay(value) {
  const [year, month, day] = value.split("-").map(Number);
  return new Date(Date.UTC(year, month - 1, day))
    .toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
}

// A link if there is an address, plain text otherwise
function link(text, href) {
  if (!href) return document.createTextNode(text);
  const a = document.createElement("a");
  a.href = href;
  a.textContent = text;
  return a;
}

// "Sources: HMRC Overseas Trade Statistics (Open Government Licence v3.0); ..."
function sourcesLine(keys, sources) {
  const line = document.createElement("span");
  line.append(keys.length > 1 ? "Sources: " : "Source: ");
  keys.forEach((key, i) => {
    const source = sources[key];
    if (!source) return;
    if (i > 0) line.append("; ");
    line.append(link(source.name, source.url), " (", link(source.licence, source.licence_url), ")");
  });
  line.append(".");
  return line;
}

// " Data from January 2023 to December 2025, retrieved 23 December 2026."
function periodLine(entry, subject = "Data") {
  const [start, end] = entry.coverage.split("/");
  return ` ${subject} from ${formatMonth(start)} to ${formatMonth(end)}, retrieved ${formatDay(entry.retrieved)}.`;
}

function caption(id, manifest) {
  const entry = manifest.charts[id];
  const parts = [sourcesLine(entry.sources, manifest.sources)];
  if (entry.live) {
    // A live chart fetches its World Bank data as the page loads; the HMRC table it joins has its own period
    parts.push(" World Bank indicator ", link(entry.indicator, entry.indicator_url),
               " loaded live, the latest available year for each country.");
    const table = Object.values(manifest.charts).find(other => other.data === entry.table);
    if (table && table.coverage) parts.push(periodLine(table, "Trade data"));
  } else if (entry.coverage) {
    parts.push(periodLine(entry));
  }
  return parts;
}

let drawn = false;

async function drawCharts() {
  if (drawn) return;   // runs once, however the page signals that it is ready
  drawn = true;
  const figures = document.querySelectorAll("figure[data-chart]");

  figures.forEach(figure => {
    const id = figure.dataset.chart;
    const target = figure.querySelector("div");
    vegaEmbed(target, `${PROJECT}/specs/${id}.json`).catch(error => {
      target.textContent = "This chart could not be loaded.";
      console.error(id, error);
    });
  });

  // Captions are an addition: if the manifest cannot be read, the charts still show without them
  try {
    const response = await fetch(MANIFEST);
    if (!response.ok) throw new Error(`manifest: HTTP ${response.status}`);
    const manifest = await response.json();
    figures.forEach(figure => {
      const id = figure.dataset.chart;
      const figcaption = figure.querySelector("figcaption");
      if (figcaption && manifest.charts[id]) figcaption.append(...caption(id, manifest));
    });
  } catch (error) {
    console.error(error);
  }
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", drawCharts);
} else {
  drawCharts();
}
