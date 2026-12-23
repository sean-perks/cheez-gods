import geopandas as gpd
from shapely.ops import unary_union
from GisTools import *
from cg_main import *


# prep eez poly by filtering to only the 200nm polygons (the eez) and keep relevant columns
def eez_gdf_to_200nm_gdf(eez_gdf):
    """cleans the eez gdf to include the 200nm polygons and keep only relevant columns"""
    eez_200nm = eez_gdf[
        eez_gdf["POL_TYPE"] == "200NM"
        ].copy()

    eez_200nm = eez_200nm[[
        "MRGID_EEZ",
        "GEONAME",
        "TERRITORY1",
        "SOVEREIGN1",
        "ISO_SOV1",
        "AREA_KM2",
        "geometry"
    ]].copy()

    return eez_200nm


# fixes territories that should really be part of their parent nation like AK and HI
def fix_eez_shapefile(eez_filepath=r"data/world_EEZ/eez_v12.shp", eez_out=r"data/world_EEZ/eez_v12_fixed.shp"):
    NAME_COL = "TERRITORY1"

    # these territories have their populations as part of the parent nation or are uninhabited and should not be counted
    # as their own territory.
    combine = {
        "United States": ["Alaska", "Hawaii"],
        "Australia": ["Christmas Island", "Cocos Islands", "Macquarie Island"],
        "Kiribati": ["Gilbert Islands", "Phoenix Group"]

    }

    gdf = eez_gdf_to_200nm_gdf(gpd.read_file(eez_filepath))
    names = gdf[NAME_COL].str.strip().str.lower()
    to_drop = []

    for parent, parts in combine.items():
        part_names = [p.lower() for p in parts]
        parent_mask = names == parent.lower()
        part_mask = names.isin(part_names)

        # no parent row (e.g. Kiribati): promote the first part to be the parent
        if parent_mask.sum() == 0 and part_mask.any():
            first = gdf.index[part_mask][0]
            gdf.loc[first, NAME_COL] = parent
            names.loc[first] = parent.lower()
            parent_mask = names == parent.lower()
            part_mask = names.isin(part_names)
            print(f"{parent}: no parent row, promoted '{first}' to parent")

        if parent_mask.sum() != 1:
            print(f"{parent}: expected 1 parent row, found {parent_mask.sum()} -- skipping")
            continue

        missing = set(part_names) - set(names[part_mask])
        if missing:
            print(f"{parent}: parts not found: {missing}")

        geoms = list(gdf.loc[parent_mask, "geometry"]) + list(gdf.loc[part_mask, "geometry"])
        area = gdf.loc[parent_mask | part_mask, "AREA_KM2"].sum()

        gdf.loc[parent_mask, "geometry"] = [unary_union(geoms)]
        gdf.loc[parent_mask, "AREA_KM2"] = area
        to_drop.extend(gdf.index[part_mask & ~parent_mask])

    gdf = gdf.drop(index=to_drop).reset_index(drop=True)
    GisTools.write_shapefile_from_gdf(gdf, eez_out)

    return gdf

if __name__ == "__main__":

    gdf = fix_eez_shapefile()