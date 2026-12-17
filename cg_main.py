from pyproj import Geod
import rasterio.mask
import numpy as np
from rasterio.features import shapes
from rasterstats import zonal_stats
from shapely.geometry import shape
from shapely.ops import unary_union
import geopandas as gpd
import pandas as pd
from shapely.geometry.polygon import orient
import SpellCheck
from GisTools import *
import pprint
import os
import census
import datetime
import sys
from plot_tools import *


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


def welcome():
    print("""
                                          *
                                Welcome to CHEEZ GODS
                    Country Hadal EEZ and Global Ocean Depth Statistics
                                          *

        This program returns ocean depth statistics for a chosen depth threshold within
                         chosen Exclusive Economic Zones (EEZ's) 
        """)


def add_to_map_package(gdf, map_package, eez_id, c, deep_poly):
    file = os.path.join(r"data/output/deep_poly_tests", f"{eez_id}_{c}.shp")
    gdf1 = gpd.GeoDataFrame({eez_column: [f"{eez_id}_{c}"]}, geometry=[deep_poly])
    gdf1 = gdf1.set_crs("EPSG:4326")
    GisTools.write_shapefile_from_gdf(gdf1, file)


def weighted_mean(count_list, mean_list, round_place=None):
    """given a list of means and their n, return the weighted mean of all means."""
    # takes a list of counts and a list of means and returns the weighted mean of means
    if len(mean_list) == 1:
        wm = mean_list[0]
    elif len(count_list) != len(mean_list) or len(count_list) == 0:
        print("ERROR. Lengths of inputs must match.")
        wm = None
    else:
        num = 0
        den = 0
        for count, mean in zip(count_list, mean_list):
            num += count * mean
            den += count
        wm = num / den
    if round_place and isinstance(round_place, int):
        if wm is not None:
            wm = round(wm, round_place)
    return wm


def create_cheez_gods(eez_gdf, gebco_filepath, eez_column, depth):
    """
    input is a filtered or unfiltered eez gdf, the filepath to ocean depth raster gebco, the
    eez column of interest (territory or sovereign), and the depth threshold

    it returns a datframe with the max depth, average depth, and depth under threshold for each
    eez in the provided gdf.

    This is the primary function to return ocean depth below a threshold statistics.
    This is very specific to the global eez polygon and gebco ocean depth data
    """
    # 'explodes' multipart polygons into new rows. Not necessarily needed
    gdf = eez_gdf.explode(index_parts=False)
    # use the geodesic from the actual crs for better area accuracy

    geodesic = gdf.crs.get_geod()
    with rasterio.open(gebco_filepath) as src:
        if src.crs is None or not src.crs.is_geographic:
            raise ValueError("Area weighting requires a geographic CRS.")
        # for each country in the filtered gdf
        c = 1
        total = len(gdf)
        rows = {}
        for i, row in gdf.iterrows():
            eez_geom = row['geometry']
            eez_id = row[eez_column]

            # initiate a dictionary min depth is really the highest nunber
            # max depth is the lowest number
            rows.setdefault(eez_id,
                            {"min_depth": -99999, "max_depth": 99999, "weighted_sum": 0.0, "valid_area": 0.0,
                             "area_under_threshold": 0, "eez_area": 0, "list_geoms": []}
                            )

            print(f"{c} of {total}   ...   Current {eez_column}: {eez_id}")

            # clip raster to this EEZ's bounding window
            data, transform = rasterio.mask.mask(
                src, [eez_geom], crop=True, indexes=1, filled=False
            )

            # filter out depths more than 0 (above sea level)
            data = np.ma.masked_where(data >= 0, data)

            stats = GisTools.raster_stats_from_masked_array(data, transform)

            # --- TEMP: weight accuracy check (remove after testing) ---
            chk = GisTools.raster_stats_from_masked_array(data, transform)
            chk_km2 = chk["area"] / 1e6
            geo_km2 = GisTools.geodesic_area(eez_geom, geodesic) / 1e6
            print(f"   CHECK {eez_id}: cells={chk_km2:,.0f} km2  geodesic={geo_km2:,.0f} km2  "
                  f"diff={100 * (chk_km2 / geo_km2 - 1):+.3f}%")
            # --- end TEMP ---


            # true/false mask where values below the threshold are true and everything else is false
            deep = (data < -depth) & ~np.ma.getmaskarray(data)
            polys = [shape(g) for g, v in shapes(deep.astype("uint8"),
                                                 mask=deep, transform=transform)]

            # convert deep zones to polygons and intersect with the ee_z area
            deep_poly = unary_union(polys).intersection(eez_geom) if polys else None

            # get the geodesic area of the deep polygon
            area_under_threshold = GisTools.geodesic_area(deep_poly, geodesic) if \
                deep_poly is not None and not deep_poly.is_empty else 0.0

            # convert m2 to k2
            area_under_threshold *= 0.000001

            # get the geodesic area of the eez and convert from m2 to km2
            eez_area = GisTools.geodesic_area(eez_geom, geodesic) * 0.000001

            # @fixme the mean is by raster cell not area so mean is slightly inaccurate
            # update row in the rows dictionary using the eez_id
            if deep_poly is not None and not deep_poly.is_empty:
                rows[eez_id]['list_geoms'].append(deep_poly)
            if eez_column == 'TERRITORY1':
                rows[eez_id]['TERRITORY1'] = eez_id
            rows[eez_id]["SOVEREIGN1"] = row["SOVEREIGN1"]
            rows[eez_id]["EEZ_KM2_Validation"] = row['AREA_KM2']
            if stats['max'] is not None:
                rows[eez_id]["min_depth"] = max(rows[eez_id]["min_depth"], stats['max'])
            if stats['min'] is not None:
                rows[eez_id]["max_depth"] = min(rows[eez_id]["max_depth"], stats['min'])
            rows[eez_id]["area_under_threshold"] += area_under_threshold
            rows[eez_id]["eez_area"] += eez_area

            if stats["count"] > 0:
                rows[eez_id]["weighted_sum"] += stats["weighted_sum"]
                rows[eez_id]["valid_area"] += stats["area"]

            c += 1

        # clean and create df from rows dict
        df = cheez_gods_dict_to_df(rows, eez_column, eez_gdf.crs)
        return df


def cheez_gods_dict_to_df(rows, eez_column, crs):
    """very specific to the data in the dictionary created in create_cheez_gods"""
    # Clean up and create the dataframe from the rows dictionary
    gdf = gpd.GeoDataFrame(
        rows.values(),
        geometry=[unary_union(r["list_geoms"]) for r in rows.values()],
        crs=crs,
    )

    gdf["geometry"] = [unary_union(mps) for mps in gdf["list_geoms"]]

    gdf["pct_deep"] = round(100 * gdf["area_under_threshold"] / gdf["eez_area"], 2)

    gdf["average_depth"] = [
        round(ws / va, 2) if va > 0 else None
        for ws, va in zip(gdf["weighted_sum"], gdf["valid_area"])
    ]
    if eez_column == 'TERRITORY1':
        gdf = gdf[['TERRITORY1', 'SOVEREIGN1', 'max_depth', 'average_depth', 'area_under_threshold',
                   'eez_area', 'EEZ_KM2_Validation',
                   'pct_deep', 'geometry']]
    else:
        gdf = gdf[['SOVEREIGN1', 'max_depth', 'average_depth', 'area_under_threshold',
                   'eez_area', 'EEZ_KM2_Validation',
                   'pct_deep', 'geometry']]
    # rare chance that a sliver of an eez was the only valid eez polygon
    # df['min_depth'] = [None if d == -99999 else d for d in df['min_depth']]
    gdf['max_depth'] = [None if d == 99999 else d for d in gdf['max_depth']]

    return gdf


def choose_countries_and_eez_col(eez_df):
    """get countries of interest and eez column from user"""
    print("""

    A choice must be made to filter countries by Territory or by Sovereign Nation. 

    'TERRITORY1' filters the EEZ by territory, meaning each territory of a nation is treated independently
    Example: Puerto Rico is now searchable and is separate from the United States

    'SOVEREIGN1' filters the EEZ by sovereign nation, meaning all the territories are lumped into the parent nation
    Example: Puerto Rico is not searchable and is included with the United States EEZ

    """)
    # choose "TERRITORY1" or "SOVEREIGN1"
    eez_column = select_item_by_number(prompt="Select 1 or 2: ", error="Nope", choices=["TERRITORY1", "SOVEREIGN1"])
    # user selected country of interest
    print(f"\nGreat! Now type each {eez_column} you want to be included in the analysis")
    country_list = SpellCheck.return_spell_checked_word_list(eez_df, eez_column)

    return country_list, eez_column


def get_threshold_depth():
    print("""
        Chose your depth threshold. Values greater than (deeper) or equal to this number will be kept and used
        for "Area Under Threshold" statistics.
    """)
    num = input_int("Enter depth threshold: ", "Nope. Must be greater than 0.", ge=0)
    return num


def export_menu():
    print("""
    Would you like to export data?      
    """)
    choices = {"CSV of chosen country's statistics (avg/max depth, area under depth threshold, deep sea per capita)":
                   "csv", "Shapefiles for each countries area under threshold": "shp", "Both": "both", "None": None}

    choice = select_item_by_number("Select option 1-4: ", "Nope. select number 1 - 4",
                                   choices=list(choices.keys()))
    return choices[choice]


def get_output_locations(type, depth):
    if type:
        now = datetime.datetime.now()
        now = now.strftime("%Y%m%d%S")
        csv_filename = f"cheez-gods-CSV-{now}.csv"
        shp_filename = f"area-under-{depth}-{now}.shp"
        print("\nSelect output FOLDER (you may need to reduce windows to see the file explorer): ")
        fold = ask_open_file_or_folder(file=False)
        csv_path = os.path.join(fold, csv_filename)
        if type in ["shp", "both"]:
            shp_path = os.path.join(fold, shp_filename)
        else:
            shp_path = None

        return csv_path, shp_path
    else:
        return None, None


def run_get_own_data():
    print("Loading data...")
    ### READ DATA ###
    # World EEZ v12 (2023-10-25, 122 MB) from https://marineregions.org/downloads.php
    eez_filepath = r"data/World_EEZ/eez_v12.shp"
    if not os.path.exists(eez_filepath):
        print("EEZ Data not found. Download the shapefile from https://marineregions.org/downloads.php")
        print("Then put it in the 'World_EEZ' folder")
        sys.exit("No countries selected.")
    # merged geotifs (merged using raster_prep.py) from GEBCO_2026 Grid (sub-ice topo/bathy) Data GeoTif zip:
    # https://www.gebco.net/data-products/gridded-bathymetry-data
    gebco_filepath = r"data/gebco_2026_sub_ice_topo_geotiff/gebco_merged.tif"
    if not os.path.exists(gebco_filepath):
        print("Global ocean depth data not found.")
        print("Download the raster from https://www.gebco.net/data-products/gridded-bathymetry-data#global")
        print("Then run raster_prep.py to merge files. then put it in the 'gebco_sub_ice_topo_geotif' folder")
        sys.exit("No countries selected.")
    eez_gdf = gpd.read_file(eez_filepath)
    eez_gdf = eez_gdf_to_200nm_gdf(eez_gdf)
    # https://wpds.prb.org/2026
    wpds_census = r"data/wpds_census_2026/prb-wpds-2026-flat-en.csv"
    cdf = census.prepare_census(wpds_census)

    ### GET USER DATA ###
    country_list, eez_column = choose_countries_and_eez_col(eez_gdf)
    if len(country_list) < 1:
        sys.exit("No countries selected.")
    # area under threshold
    depth = get_threshold_depth()

    export = export_menu()
    csv_path, shp_path = get_output_locations(export, depth)

    print("Calculating...")
    # filters gdf on seleced countries
    eez_gdf = eez_gdf[eez_gdf[eez_column].isin(country_list)]
    # GisTools.plot_gdf([gdf])

    # get ocean depth stats for chosen eez's and thresh
    gdf = create_cheez_gods(eez_gdf, gebco_filepath, eez_column, depth)

    # add deep sea per capita
    print("\nAdding census data...\n")
    gdf = census.calculate_eez_dspc(gdf, cdf, eez_column, depth)

    if csv_path:
        print(f"Exporting csv to {csv_path}")
        df = gdf.drop('geometry', axis=1)
        df.to_csv(csv_path, index=False)
    if shp_path:
        # @fixme shorten attr names so they don't get truncated
        print(f"Exporting shapefile to {shp_path}")
        GisTools.write_shapefile_from_gdf(gdf, shp_path)

    return gdf


if __name__ == "__main__":

    choices = ["Get your own data", "Plot global hadal data", "Exit"]
    choice = None
    while choice != "Exit":
        welcome()
        choice = select_item_by_number("\n\nSelect action: ", "Nope.", choices=choices)
        if choice == "Get your own data":
            gdf = run_get_own_data()

        elif choice == "Plot global hadal data":
            df = pd.read_csv(r"data/output/ALL_EEZS_BY_TERRITORY.csv")
            eez_column = 'TERRITORY1'
            depth = 6000
            deeper_col = f"deeper_than_6000_per_capita"
            plot_menu(df, eez_column, depth, deeper_col)

        else:
            print("Goodbye!")