"""Chart table: the UK's largest supplier's share of UK imports, against the largest producer's world share.

Question:  is the UK's supply of each critical mineral as concentrated as the world's production of it, or does
           buying through other countries make it look more diversified than it is?
Decisions: both over 2023 to 2025, by weight. The UK side is the 60% test of pipeline/supplier_shares.py, as in
           the 60% chart. The world side is USGS world production, summed over the three years by country and
           divided by the three years' world totals: 2023 from the Mineral Commodity Summaries 2025, and 2024 and
           2025 from the 2026 edition, whose 2025 figures are estimates. Each mineral's USGS series is in
           USGS_SERIES, at one stage of production: mining where USGS reports it, otherwise the stage it reports
           (refining for bismuth, indium and tellurium, primary production for gallium, smelting for aluminium and
           magnesium) and silicon metal for silicon. Seven critical minerals have no USGS series that fits and are
           left out: germanium, hafnium, iridium, rhodium, ruthenium and sodium (no world figures by country in
           both editions) and borates (forms that differ from country to country). The build stops if the UK and
           world years differ, or if a mineral's world total changes more than twofold between years (a unit
           change, say).
Output:    data/processed/world_vs_uk_concentration.csv
           (date, mineral, mineral_name, uk_top_supplier, uk_top_supplier_share, world_top_producer,
            world_top_producer_share, production_stage, note), one row per mineral, for a scatter, where date is
           the first day of 2023, shares are in percent, production_stage is the USGS stage of the world figures,
           and note marks that they include 2025 estimates

Build it on its own from the project folder: python pipeline/build_charts.py world_vs_uk_concentration
"""

import pandas as pd

from processing import (complete_years, critical_imports, load_minerals, load_usgs, load_usgs_world_2025,
                        period_start)
from supplier_shares import top_supplier_shares

CHART_ID = "world_vs_uk_concentration"
SOURCE = "hmrc_ots"            # key in config/sources.toml, and the interim table select() receives
CREDITS = ["usgs_mcs"]         # also credited in the caption, as the source of world production
YEARS = 3
ESTIMATE_NOTE = "2025 figures are USGS estimates"

# Each mineral's USGS series: the 2025 edition's commodity and production types (for 2023), and the 2026
# edition's commodity and details (for 2024 and 2025). Several types or details are added together by country.
USGS_SERIES = {
    "aluminium": (("Aluminum", ["Smelter production, aluminum"]), ("Aluminum", ["Smelter production"])),
    "antimony": (("Antimony", ["Mine production, antimony content"]), ("Antimony", ["Mine production"])),
    "bismuth": (("Bismuth", ["Refinery production"]), ("Bismuth", ["Refinery production"])),
    "cobalt": (("Cobalt", ["Mine production, cobalt content, estimated", "Mine production, estimated"]),
               ("Cobalt", ["Mine production"])),
    "gallium": (("Gallium", ["Primary production"]), ("Gallium", ["Primary production"])),
    "graphite": (("Graphite", ["Mine production"]), ("Graphite (Natural)", ["Mine production"])),
    "helium": (("Helium", ["Production, helium gas content"]), ("Helium", ["Helium Production"])),
    "indium": (("Indium", ["Refinery production"]), ("Indium", ["Refinery production"])),
    "iron": (("Iron Ore", ["Mine production, iron content"]), ("Iron Ore", ["Mine production: Iron content"])),
    "lithium": (("Lithium", ["Mine production, lithium content"]), ("Lithium", ["Mine production"])),
    "magnesite": (("Magnesium Compounds", ["Mine production, magnesite - gross weight"]),
                  ("Magnesium Compounds", ["Mine production"])),
    "magnesium": (("Magnesium metal", ["Magnesium smelter production"]),
                  ("Magnesium Metal", ["Smelter production"])),
    "manganese": (("Manganese", ["Mine production, manganese content"]), ("Manganese", ["Mine production"])),
    "nickel": (("Nickel", ["Mine production, nickel content"]), ("Nickel", ["Mine production"])),
    "niobium": (("Niobium", ["Mine production, niobium content"]), ("Niobium (Columbium)", ["Mine production"])),
    "phosphorus": (("Phosphate rock", ["Mine production, marketable phosphate rock"]),
                   ("Phosphate Rock", ["Mine production"])),
    "platinum": (("Platinum-Group metals", ["Mine production, Platinum content"]),
                 ("Platinum", ["Mine production: Platinum"])),
    "rare_earth_elements": (("Rare earths", ["Mine production, rare-earth-oxide equivalent"]),
                            ("Rare Earths", ["Mine production"])),
    "rhenium": (("Rhenium", ["Mine production, rhenium content"]), ("Rhenium", ["Mine production"])),
    "silicon": (("Silicon", ["Plant production, silicon metal"]), ("Silicon", ["Silicon metal"])),
    "tantalum": (("Tantalum", ["Mine production, tantalum content"]), ("Tantalum", ["Mine production"])),
    "tellurium": (("Tellurium", ["Refinery production, tellurium content"]),
                  ("Tellurium", ["Refinery production", "Refinery production: concentrate",
                                 "Refinery production: copper telluride"])),
    "tin": (("Tin", ["Mine production, tin content"]), ("Tin", ["Mine production"])),
    "titanium": (("Titanium Mineral Concentrates", ["Mine production, ilmentite, titanium dioxide (TiO2) content",
                                                     "Mine production, rutile, titanium dioxide (TiO2) content"]),
                 ("Titanium Mineral Concentrates", ["Mine production: Ilmenite", "Mine production: Rutile"])),
    "tungsten": (("Tungsten", ["Mine production, tungsten content"]), ("Tungsten", ["Mine production"])),
    "vanadium": (("Vanadium", ["Mine production, vanadium content"]), ("Vanadium", ["Mine production"])),
    "zinc": (("Zinc", ["Mine production, zinc content"]), ("Zinc", ["Mine production"])),
}
STAGES = {"Mine": "Mine production", "Refinery": "Refinery production", "Primary": "Primary production",
          "Smelter": "Smelter production", "Silicon metal": "Silicon metal production",
          "Helium": "Helium production"}


def country(name):
    """A USGS country name made the same in both editions."""
    name = name.strip()
    if name.lower() == "other countries":
        return "Other countries"
    return "United States" if name.startswith("United States") else name


def pick_world_total(rows, label):
    """The one world total among `rows`, preferring a combined total (titanium's ilmenite and rutile)."""
    if len(rows) > 1:
        rows = rows[rows[label].str.contains(" and ", na=False)]
    if len(rows) != 1:
        raise ValueError(f"expected one world total, found {len(rows)}")
    return rows.iloc[0]


def world_2023(old, commodity, types):
    """2023 production by country, and the world total, from the 2025 edition."""
    rows = old[(old["COMMODITY"] == commodity) & old["TYPE"].isin(types)]
    world = pick_world_total(rows[rows["COUNTRY"].str.startswith("World total")], "COUNTRY")["prod_2023"]
    countries = rows[~rows["COUNTRY"].str.startswith("World total")]
    return countries.groupby(countries["COUNTRY"].map(country))["prod_2023"].sum(min_count=1), world


def world_from_2026(new, commodity, details, year):
    """Production by country, and the world total, for a year of the 2026 edition."""
    rows = new[(new["Commodity"] == commodity) & (new["Year"] == str(year))]
    totals = rows[(rows["Country"] == "World total")
                  & rows["Statistics_detail"].str.lower().str.startswith(tuple(d.lower() for d in details))]
    world = pick_world_total(totals, "Statistics_detail")["value"]
    countries = rows[(rows["Country"] != "World total") & rows["Statistics_detail"].isin(details)]
    return countries.groupby(countries["Country"].map(country))["value"].sum(min_count=1), world


def world_shares():
    """Each mineral's largest producer and its share of world production over 2023 to 2025."""
    old = load_usgs_world_2025()
    new = load_usgs()
    new = new[new["Section"].str.contains("World", na=False) & (new["Statistics"] == "Production")]
    rows = []
    for mineral, ((old_commodity, types), (new_commodity, details)) in USGS_SERIES.items():
        years = [world_2023(old, old_commodity, types)]
        years += [world_from_2026(new, new_commodity, details, year) for year in (2024, 2025)]
        totals = [world for _, world in years]
        if max(totals) > 2 * min(totals):
            raise ValueError(f"{mineral}: world totals change more than twofold between years: {totals}")
        production = pd.concat([by_country for by_country, _ in years], axis=1).sum(axis=1)
        production = production.drop("Other countries", errors="ignore")
        stage = next(label for start, label in STAGES.items() if details[0].startswith(start))
        rows.append({"mineral": mineral, "country": production.idxmax(),
                     "share": production.max() / sum(totals) * 100, "production_stage": stage})
    return pd.DataFrame(rows)


def select(ots):
    """Imports of the critical minerals in the latest three complete calendar years."""
    imports = critical_imports(ots)
    return imports[imports["year"].isin(complete_years(ots)[-YEARS:])]


def build(records):
    """The chart table, built from the selected records."""
    if sorted(records["year"].unique()) != [2023, 2024, 2025]:
        raise ValueError("the UK years are not 2023 to 2025: add the matching USGS editions before rebuilding")
    uk = top_supplier_shares(records.assign(window="latest years"), "window")
    uk = (uk[uk["mineral"].isin(USGS_SERIES)][["mineral", "top_supplier", "top_supplier_share"]]
          .rename(columns={"top_supplier": "uk_top_supplier", "top_supplier_share": "uk_top_supplier_share"}))
    world = (world_shares()
             .rename(columns={"country": "world_top_producer", "share": "world_top_producer_share"}))
    table = uk.merge(world, on="mineral", how="inner", validate="one_to_one").assign(note=ESTIMATE_NOTE)

    names = load_minerals()
    table["mineral_name"] = table["mineral"].map(lambda key: names[key]["name"])
    for column in ["uk_top_supplier_share", "world_top_producer_share"]:
        table[column] = table[column].round(1)
    table.insert(0, "date", period_start(records["month"]).min())   # the first day of the three years
    columns = ["date", "mineral", "mineral_name", "uk_top_supplier", "uk_top_supplier_share", "world_top_producer",
               "world_top_producer_share", "production_stage", "note"]
    return table[columns].sort_values("mineral_name")
