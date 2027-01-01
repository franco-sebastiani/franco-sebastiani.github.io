"""The largest supplier's share of UK imports of each critical mineral, against the Vision 2035 cap.

Used by the 60% test, supplier map and exposure matrix chart scripts, so they come from the same calculation (see
DATA.md, The 60% test).

Target:    no more than 60% of the UK's annual demand for any critical mineral imported from any one country by
           2035 (Vision 2035, p. 12), measured with HMRC country of origin import data (endnote 5).
Method:    demand is UK imports of all of a mineral's Annex 5 codes, by weight, as the technical annex estimates
           current consumption (a 3-year average of imports in tonnes, Annex 4; Annex 2 is in tonnes). Weight is
           each record's net mass, except for the platinum group metals, recorded in grams
           (processing.quantity_kg). The largest supplier is the named country of origin with the most imports;
           its share is its imports over all the mineral's imports in the period. Confidential imports (partner
           suppressed) count in the total but cannot be credited to any country, so a mineral is "Uncertain" when
           its share is within the cap but would exceed it if every confidential import had come from the largest
           supplier. The same shares by value are kept as a sensitivity check. Iridium and ruthenium share their
           codes, so their results are identical.
"""

import numpy as np
import pandas as pd

from processing import COUNTRY_NAMES, quantity_kg

CAP = 60   # percent
ABOVE, UNCERTAIN, BELOW = "Above 60%", "Uncertain", "Below 60%"
MEASURES = {"weight": "kg", "value": "Value"}   # what the shares are measured in, and its column
HMRC_CODES = {"XS": "RS"}   # HMRC's pre-ISO two-letter code for Serbia, and the ISO code


def supplier_shares(records, period, measure="weight"):
    """Every named supplier country's share of each mineral's imports, per value of the `period` column.

    measure is "weight" (kg) or "value" (GBP). Returns one row per mineral, period and country: mineral, the
    period, country_name (as the charts show it, from COUNTRY_NAMES), country_iso2, country_amount (the country's
    imports), total (all the mineral's imports, confidential ones included) and share (percent, unrounded).
    """
    column = MEASURES[measure]
    records = records.assign(kg=quantity_kg(records), country_name=records["country_name"].replace(COUNTRY_NAMES))
    keys = ["mineral", period]
    total = records.groupby(keys)[column].sum().rename("total")
    countries = (records[records["partner_type"] == "country"]
                 .groupby(keys + ["country_name", "country_iso2"], as_index=False)[column].sum()
                 .rename(columns={column: "country_amount"})
                 .join(total, on=keys))
    countries["share"] = countries["country_amount"] / countries["total"] * 100
    return countries


def top_supplier_shares(records, period, measure="weight"):
    """Each mineral's largest supplier and its share, per value of the records' `period` column.

    measure is "weight" (kg) or "value" (GBP). Returns one row per mineral and period: mineral, the period, total
    (all imports), top_supplier, top_supplier_iso2 (its ISO two-letter code), top_supplier_share and
    confidential_share (percent, unrounded), and cap_test.
    """
    column = MEASURES[measure]
    keys = ["mineral", period]
    records = records.assign(kg=quantity_kg(records))
    total = records.groupby(keys)[column].sum().rename("total")
    confidential = (records[records["partner_type"] == "confidential"]
                    .groupby(keys)[column].sum().rename("confidential"))
    countries = (supplier_shares(records, period, measure)
                 .sort_values(["country_amount", "country_name"], ascending=[False, True]))
    top = (countries.drop_duplicates(keys).set_index(keys)[["country_name", "country_iso2", "country_amount"]]
           .rename(columns={"country_name": "top_supplier", "country_iso2": "top_supplier_iso2",
                            "country_amount": "top_amount"}))
    top["top_supplier_iso2"] = top["top_supplier_iso2"].replace(HMRC_CODES)

    shares = pd.concat([total, confidential, top], axis=1).fillna({"confidential": 0}).reset_index()
    shares["top_supplier_share"] = shares["top_amount"] / shares["total"] * 100
    shares["confidential_share"] = shares["confidential"] / shares["total"] * 100
    could_exceed = shares["top_supplier_share"] + shares["confidential_share"] > CAP
    shares["cap_test"] = np.select([shares["top_supplier_share"] > CAP, could_exceed], [ABOVE, UNCERTAIN], BELOW)
    return shares[keys + ["total", "top_supplier", "top_supplier_iso2", "top_supplier_share", "confidential_share",
                          "cap_test"]]


def test_table(records, period, minerals):
    """The 60% test by weight for a chart table, with the same test by value beside it as a sensitivity check.

    Returns one row per mineral and period: mineral, the period, mineral_name, imports_tonnes, imports_gbp_m,
    top_supplier, top_supplier_iso2, top_supplier_share, confidential_share, cap_test (all by weight), and
    top_supplier_by_value and top_supplier_share_by_value. Shares are in percent, rounded to 0.1.
    """
    keys = ["mineral", period]
    weight = top_supplier_shares(records, period, "weight")
    value = (top_supplier_shares(records, period, "value")
             .rename(columns={"total": "value_total", "top_supplier": "top_supplier_by_value",
                              "top_supplier_share": "top_supplier_share_by_value"}))
    table = weight.merge(value[keys + ["value_total", "top_supplier_by_value", "top_supplier_share_by_value"]],
                         on=keys, how="left", validate="one_to_one")
    return table.assign(
        mineral_name=table["mineral"].map(lambda key: minerals[key]["name"]),
        imports_tonnes=(table["total"] / 1e3).round(1),
        imports_gbp_m=(table["value_total"] / 1e6).round(2),
        top_supplier_share=table["top_supplier_share"].round(1),
        confidential_share=table["confidential_share"].round(1),
        top_supplier_share_by_value=table["top_supplier_share_by_value"].round(1),
    )
