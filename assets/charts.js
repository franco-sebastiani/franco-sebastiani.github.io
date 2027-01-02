// Draws every chart on the project page, sized to fit the screen, and writes its caption from the manifest.
//
// Each chart sits in <figure data-chart="CHART_ID"> with an empty <div> and <figcaption> inside. The spec is
// specs/CHART_ID.json and the caption comes from data/processed/manifest.json, which the pipeline rewrites on
// every build, so sources, periods and retrieval dates update with the data and are never typed by hand.
//
// Every chart is drawn with the site's shared theme, assets/vega-theme.json (fonts, colours, axes, legends), so
// the charts share one visual language; a spec's own settings override the theme where a chart needs something
// specific.
//
// Most charts follow their container by themselves ("width": "container"). This script adds what Vega-Lite cannot
// do: it wraps titles that would be wider than the screen, sizes charts made of side-by-side views (the map), side
// by side where there is room and stacked on narrow screens, and narrows fixed-width columns (the industry matrix)
// only where they would not fit. Charts are redrawn when their width changes.

const PROJECT = "/uk-critical-minerals";
const MANIFEST = `${PROJECT}/data/processed/manifest.json`;
const THEME = "/assets/vega-theme.json";
const STACK_BELOW = 600;   // narrower than this (in pixels), side-by-side views are stacked
const SIDE_SPACE = 120;    // room for the legend and gaps beside side-by-side views (measured at 112 to 116)
const STACK_SPACE = 10;    // room beside stacked views, whose legend moves below them

// ---------- Captions ----------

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
  a.target = "_blank";             // sources open in a new tab, so the reader keeps their place on the page
  a.rel = "noopener noreferrer";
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

// ---------- Fitting a chart to its width ----------

// The width inside the chart's box, without the padding of its night-mode card
function innerWidth(box) {
  const style = getComputedStyle(box);
  return box.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
}

// Splits text into lines no wider than `width` when set in `font`, measured by the browser. An empty line stays as
// it is, so a subtitle can keep a blank line, such as the one that sets an instruction apart.
function wrapText(text, font, width) {
  if (!String(text).trim()) return [""];
  wrapText.context = wrapText.context || document.createElement("canvas").getContext("2d");
  wrapText.context.font = font;
  const lines = [];
  let line = "";
  for (const word of String(text).split(" ")) {
    const longer = line ? `${line} ${word}` : word;
    if (line && wrapText.context.measureText(longer).width > width) {
      lines.push(line);
      line = word;
    } else {
      line = longer;
    }
  }
  if (line) lines.push(line);
  return lines;
}

// Wraps the title and subtitle, which Vega would otherwise draw on one line, however wide. The text is measured in
// the font Vega will use: the spec's own settings first, then the theme's.
function wrapTitle(spec, width, config) {
  const title = spec.title;
  if (!title || typeof title !== "object") return;
  const style = Object.assign({}, config.title, title);
  const family = style.font || config.font || "sans-serif";
  const lines = (value, font) => [].concat(value).flatMap(text => wrapText(text, font, width));
  title.text = lines(title.text, `${style.fontWeight || "bold"} ${style.fontSize || 13}px ${family}`);
  if (title.subtitle) {
    title.subtitle = lines(title.subtitle,
                           `${style.subtitleFontWeight || "normal"} ${style.subtitleFontSize || 12}px ${family}`);
  }
}

// Resizes one view; a map projection with a fixed zoom is scaled with it, so it shows the same area
function resizeView(view, width, height) {
  const projection = view.projection;
  if (projection && projection.scale) {
    if (projection.translate) {
      projection.translate = [projection.translate[0] * width / view.width,
                              projection.translate[1] * height / view.height];
    }
    projection.scale *= width / view.width;
  }
  view.width = Math.round(width);
  view.height = Math.round(height);
}

// Side-by-side views with fixed widths: shrunk to fit where there is room, stacked where there is not
function fitViews(spec, width) {
  const views = spec.hconcat;
  if (!views || !views.every(view => typeof view.width === "number" && typeof view.height === "number")) return;
  if (width >= STACK_BELOW) {
    const total = views.reduce((sum, view) => sum + view.width, 0);
    const factor = Math.min(1, (width - SIDE_SPACE) / total);
    views.forEach(view => resizeView(view, view.width * factor, view.height));
  } else {
    // Stacked, each view takes the full width, and the legend moves below them, laid out across
    const each = width - STACK_SPACE;
    views.forEach(view => {
      resizeView(view, each, each * Math.min(view.height / view.width, 1.2));
      const color = view.encoding && view.encoding.color;
      if (color && color.legend) {
        color.legend = Object.assign({}, color.legend, { orient: "bottom", direction: "horizontal" });
      }
    });
    spec.vconcat = views;
    delete spec.hconcat;
  }
}

// A chart with a fixed width per column (the industry matrix) keeps it wherever it fits. Where it would be wider
// than the screen, its columns share the width instead; and where they would then be too narrow to read, a grid of
// two category axes is turned on its side, so its longer list runs down the screen, with the legend underneath.
const MIN_COLUMN = 24;   // pixels: narrower than this, columns are too thin to read

function columnStep(spec) {
  return spec.width && typeof spec.width === "object" ? spec.width.step : null;
}

function narrowColumns(spec) {
  spec.width = "container";
  spec.autosize = { type: "fit-x", contains: "padding" };
}

function turnOnItsSide(spec) {
  const encoding = spec.encoding;
  const step = columnStep(spec);
  [encoding.x, encoding.y] = [encoding.y, encoding.x];
  encoding.x.axis = Object.assign({}, encoding.x.axis, { labelAngle: -45, labelAlign: "right" });
  encoding.y.axis = Object.assign({}, encoding.y.axis, { labelAngle: 0 });
  spec.height = { step };
  narrowColumns(spec);
  if (encoding.color && encoding.color.legend !== null) {
    encoding.color.legend = Object.assign({}, encoding.color.legend,
                                          { orient: "bottom", direction: "horizontal" });
  }
}

function canTurn(spec) {
  const encoding = spec.encoding || {};
  return Boolean(encoding.x && encoding.y && encoding.x.type === "nominal" && encoding.y.type === "nominal");
}

// ---------- Drawing ----------

const charts = new Map();   // figure -> { spec, result, width }

// The shared theme, loaded once; if it cannot be read, charts are drawn with Vega's defaults
const theme = fetch(THEME)
  .then(response => (response.ok ? response.json() : {}))
  .catch(error => { console.error(error); return {}; });

// Vega-Embed reserves this much on the right of the chart for its menu button, once the chart has been drawn,
// and Vega pads every chart by 5 pixels on each side, so titles are wrapped to the width left inside both
const MENU_SPACE = 38;
const VEGA_PADDING = 10;

async function draw(figure) {
  const chart = charts.get(figure);
  const box = figure.querySelector("div");
  // Before the first drawing the box has no room reserved for the menu yet, so it is taken off here
  const width = Math.floor(innerWidth(box) - (box.classList.contains("has-actions") ? 0 : MENU_SPACE));
  const config = await theme;
  const spec = JSON.parse(JSON.stringify(chart.spec));   // a fresh copy: each drawing starts from the original
  wrapTitle(spec, width - VEGA_PADDING, config);
  fitViews(spec, width);
  if (chart.result) chart.result.finalize();
  chart.width = width;
  try {
    chart.result = await vegaEmbed(box, spec, { config });
    // Side-by-side views sized from an estimate of their legend's width: if the chart still overflows, they
    // shrink by exactly the overflow and the chart is drawn again
    const overflow = box.scrollWidth - box.clientWidth;
    if (spec.hconcat && overflow > 1) {
      const total = spec.hconcat.reduce((sum, view) => sum + view.width, 0);
      const factor = (total - overflow - 2) / total;
      spec.hconcat.forEach(view => resizeView(view, view.width * factor, view.height));
      chart.result.finalize();
      chart.result = await vegaEmbed(box, spec, { config });
    }
    const step = columnStep(spec);
    if (step && box.scrollWidth > box.clientWidth + 1) {
      // How wide each column would be if the columns shared the space left beside the labels and the legend
      const columns = chart.result.view.scale("x").domain().length;
      const besides = box.scrollWidth - step * columns;
      if ((width - besides) / columns >= MIN_COLUMN || !canTurn(spec)) narrowColumns(spec);
      else turnOnItsSide(spec);
      chart.result.finalize();
      chart.result = await vegaEmbed(box, spec, { config });
    }
  } catch (error) {
    box.textContent = "This chart could not be loaded.";
    console.error(figure.dataset.chart, error);
  }
}

// Redraws a chart when its width changes by a few pixels or more (a resized window, a rotated phone)
const resized = new ResizeObserver(entries => {
  entries.forEach(entry => {
    const figure = entry.target;
    const chart = charts.get(figure);
    if (!chart || !chart.spec) return;
    if (Math.abs(Math.floor(innerWidth(figure.querySelector("div"))) - chart.width) < 8) return;
    clearTimeout(chart.timer);
    chart.timer = setTimeout(() => draw(figure), 200);
  });
});

let started = false;

async function drawCharts() {
  if (started) return;   // runs once, however the page signals that it is ready
  started = true;
  const figures = document.querySelectorAll("figure[data-chart]");

  figures.forEach(async figure => {
    const id = figure.dataset.chart;
    charts.set(figure, {});
    try {
      const response = await fetch(`${PROJECT}/specs/${id}.json`);
      if (!response.ok) throw new Error(`spec: HTTP ${response.status}`);
      charts.get(figure).spec = await response.json();
      await draw(figure);
      resized.observe(figure);
    } catch (error) {
      figure.querySelector("div").textContent = "This chart could not be loaded.";
      console.error(id, error);
    }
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

// On a touch screen a tapped tooltip has no pointer leaving the chart to hide it, and Vega fixes it to the screen, so
// it would stay in view while the reader scrolls on. Hide it on scroll, or on a tap anywhere outside the charts.
function hideTooltips() {
  document.querySelectorAll("#vg-tooltip-element.visible").forEach(tooltip => tooltip.classList.remove("visible"));
}
window.addEventListener("scroll", hideTooltips, { passive: true });
document.addEventListener("touchstart", event => {
  if (!event.target.closest(".project_chart")) hideTooltips();
}, { passive: true });
