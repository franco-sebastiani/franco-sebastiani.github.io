"""The largest supplier's share of UK imports of each critical mineral, against the Vision 2035 cap.

Used by the 60% test and supplier map chart scripts, so they come from the same calculation (see DATA.md, The
60% test).

Target:    no more than 60% of the UK's annual demand for any critical mineral imported from any one country by
           2035 (Vision 2035, p. 12), measured with HMRC country of origin import data (endnote 5).
Method:    demand is measured by UK imports, as the technical annex does to estimate current consumption (Annex 4),
           by value (GBP), with all of a mineral's Annex 5 codes together. The largest supplier is the named
           country of origin with the most imports; its share is its imports over all the mineral's imports in the
           period. Confidential imports (partner suppressed) count in the total but cannot be credited to any
           country, so a mineral is "Uncertain" when its share is within the cap but would exceed it if every
           confidential import had come from the largest supplier. Iridium and ruthenium share their codes, so
           their results are identical.
"""

import numpy as np
import pandas as pd

CAP = 60   # percent
ABOVE, UNCERTAIN, BELOW = "Above 60%", "Uncertain", "Below 60%"


def supplier_shares(records, period):
    """Every named supplier country's share of each mineral's imports, per value of the `period` column.

    Returns one row per mineral, period and country: mineral, the period, country_name, country_iso2, country_gbp
    (the country's imports), imports_gbp (all the mineral's imports, confidential ones included) and share
    (percent, unrounded).
    """
    keys = ["mineral", period]
    total = records.groupby(keys)["Value"].sum().rename("imports_gbp")
    countries = (records[records["partner_type"] == "country"]
                 .groupby(keys + ["country_name", "country_iso2"], as_index=False)["Value"].sum()
                 .rename(columns={"Value": "country_gbp"})
                 .join(total, on=keys))
    countries["share"] = countries["country_gbp"] / countries["imports_gbp"] * 100
    return countries


def top_supplier_shares(records, period):
    """Each mineral's largest supplier and its share, per value of the records' `period` column.

    Returns one row per mineral and period: mineral, the period, imports_gbp (all imports), top_supplier,
    top_supplier_share and confidential_share (percent, unrounded), and cap_test.
    """
    keys = ["mineral", period]
    total = records.groupby(keys)["Value"].sum().rename("imports_gbp")
    confidential = (records[records["partner_type"] == "confidential"]
                    .groupby(keys)["Value"].sum().rename("confidential_gbp"))
    countries = (supplier_shares(records, period)
                 .sort_values(["country_gbp", "country_name"], ascending=[False, True]))
    top = (countries.drop_duplicates(keys).set_index(keys)[["country_name", "country_gbp"]]
           .rename(columns={"country_name": "top_supplier", "country_gbp": "top_gbp"}))

    shares = pd.concat([total, confidential, top], axis=1).fillna({"confidential_gbp": 0}).reset_index()
    shares["top_supplier_share"] = shares["top_gbp"] / shares["imports_gbp"] * 100
    shares["confidential_share"] = shares["confidential_gbp"] / shares["imports_gbp"] * 100
    could_exceed = shares["top_supplier_share"] + shares["confidential_share"] > CAP
    shares["cap_test"] = np.select([shares["top_supplier_share"] > CAP, could_exceed], [ABOVE, UNCERTAIN], BELOW)
    return shares[keys + ["imports_gbp", "top_supplier", "top_supplier_share", "confidential_share", "cap_test"]]


def readable(shares, minerals):
    """Shares rounded for a chart table, with the mineral's name and imports in GBP million."""
    return shares.assign(
        mineral_name=shares["mineral"].map(lambda key: minerals[key]["name"]),
        imports_gbp_m=(shares["imports_gbp"] / 1e6).round(2),
        top_supplier_share=shares["top_supplier_share"].round(1),
        confidential_share=shares["confidential_share"].round(1),
    )
