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
from GisTools import *
import pprint
import os

DEPTH = 6000
on_pi = False
if on_pi:
    eez_filepath = r"/mnt/nas"
    gebco_filepath = r""
else:
    eez_filepath = r"data/World_EEZ_v12_20231025/eez_v12.shp"
    gebco_filepath = r"data/gebco_2026_sub_ice_topo_geotiff/gebco_merged.tif"

eez_gdf = gpd.read_file(eez_filepath)


# prep eez poly by filtering to only the 200nm polygons (the eez) and keep relevant columns
def eez_gdf_to_200nm_gdf(gdf):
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


# return geodesic area of a geometry
def geodesic_area(geom, geodesic):
    if geom is None or geom.is_empty:
        return 0.0
    parts = getattr(geom, "geoms", [geom])
    return sum(abs(geodesic.geometry_area_perimeter(orient(p))[0])
               for p in parts if p.geom_type == "Polygon")


def welcome():
    print("""
                              *
                    Welcome to CHEEZ GODS
        Country Hadal EEZ and Global Ocean Depth Statistics
                              *

        """)


def weighted_mean(count_list, mean_list, round_place=None):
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
        wm = num/den
    if round_place and isinstance(round_place, int):
        if wm is not None:
            wm = round(wm, round_place)
    return wm


def create_cheez_gods(eez_gdf, gebco_filepath, eez_column, depth):
    # 'explodes' multipart pogons into new rows. Not necessarily needed
    gdf = eez_gdf.explode(index_parts=False)
    # use the geodesic from the actual crs for better area accuracy

    geodesic = gdf.crs.get_geod()
    with rasterio.open(gebco_filepath) as src:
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
                            {"min_depth": -99999, "max_depth": 99999, "count": [], "mean": [],
                             "area_under_threshold": 0, f"eez_area": 0})

            print(f"{c} of {total}   ...   Current {eez_column}: {eez_id}")

            # clip raster to this EEZ's bounding window
            data, transform = rasterio.mask.mask(
                src, [eez_geom], crop=True, indexes=1, filled=False
            )
            data = np.ma.masked_where(data >= 0, data)

            # cell based raster stats. does not make mean accurate for
            # N and S latitudes. buuut idk if it maters
            data, transform = rasterio.mask.mask(
                src, [eez_geom], crop=True, indexes=1, filled=False
            )
            # filter out depths more than 0 (above sea level)
            # data = np.ma.masked_where(data >= 0, data)

            # stats from the masked array (ocean cells inside the EEZ only)
            n = int(data.count())
            if n > 0:
                stats = {
                    "min": float(data.min()),
                    "max": float(data.max()),
                    "count": n,
                    "mean": float(data.mean()),
                }
            else:
                stats = {"min": None, "max": None, "count": 0, "mean": None}

            # true/false mask where values below the threshold are true and everything else is false
            deep = (data < -depth) & ~np.ma.getmaskarray(data)
            polys = [shape(g) for g, v in shapes(deep.astype("uint8"),
                                                 mask=deep, transform=transform)]

            # convert deep zones to polygons and intersect with the ee_z area
            deep_poly = unary_union(polys).intersection(eez_geom) if polys else None
            # file = os.path.join(r"data/output/deep_poly_tests", f"{eez_id}_{c}.shp")
            # gdf1 = gpd.GeoDataFrame({eez_column: [f"{eez_id}_{c}"]}, geometry=[deep_poly])
            # gdf1 = gdf1.set_crs("EPSG:4326")
            # GisTools.write_shapefile_from_gdf(gdf1, file)
            # get the geodesic area of the deep polygon
            area_under_threshold = geodesic_area(deep_poly, geodesic) if \
                deep_poly is not None and not deep_poly.is_empty else 0.0

            # convert m2 to k2
            area_under_threshold *= 0.000001

            # get the geodesic area of the eez and convert from m2 to km2
            eez_area = geodesic_area(eez_geom, geodesic) * 0.000001

            # @fixme the mean is by raster cell not area so mean is inaccurate
            # update row in the rows dictionary using the eez_id
            if eez_column == 'TERRITORY1':
                rows[eez_id]['TERRITORY1'] = eez_id
            rows[eez_id]["SOVEREIGN1"] = row["SOVEREIGN1"]
            rows[eez_id]["EEZ_KM2_Validation"] = row['AREA_KM2']
            if stats['max'] is not None:
                rows[eez_id]["min_depth"] = max(rows[eez_id]["min_depth"], stats['max'])
            if stats['min'] is not None:
                rows[eez_id]["max_depth"] = min(rows[eez_id]["max_depth"], stats['min'])
            if stats['mean'] is not None:
                rows[eez_id]["count"].append(stats['count'])
                rows[eez_id]["mean"].append(stats['mean'])
            rows[eez_id]["area_under_threshold"] += area_under_threshold
            rows[eez_id]["eez_area"] += eez_area

            c += 1

        # clean and create df from rows dict
        df = cheez_gods_dict_to_df(rows)
        return df


def cheez_gods_dict_to_df(rows):
    # Clean up and create the dataframe from the rows dictionary
    df = pd.DataFrame(rows.values())
    df["pct_deep"] = round(100 * df["area_under_threshold"] / df["eez_area"], 2)
    df['average_depth'] = [weighted_mean(c, m, 2) for c, m in zip(df['count'], df['mean'])]
    if eez_column == 'TERRITORY1':
        df = df[['TERRITORY1', 'SOVEREIGN1', 'max_depth', 'average_depth', 'area_under_threshold',
                 'eez_area', 'EEZ_KM2_Validation',
                 'pct_deep']]
    else:
        df = df[['SOVEREIGN1', 'max_depth', 'average_depth', 'area_under_threshold',
                 'eez_area', 'EEZ_KM2_Validation',
                 'pct_deep']]
    # rare chance that a sliver of an eez was the only valid eez polygon
    # df['min_depth'] = [None if d == -99999 else d for d in df['min_depth']]
    df['max_depth'] = [None if d == 99999 else d for d in df['max_depth']]

    return df


if __name__ == "__main__":
    welcome()
    # World EEZ v12 (2023-10-25, 122 MB) from https://marineregions.org/downloads.php
    gdf = eez_gdf_to_200nm_gdf(eez_gdf)

    # merged geotifs (merged using raster_prep.py) from GEBCO_2026 Grid (sub-ice topo/bathy) Data GeoTif zip:
    # https://www.gebco.net/data-products/gridded-bathymetry-data
    gebco_filepath = r"data/gebco_2026_sub_ice_topo_geotiff/gebco_merged.tif"
    # user selected country of interest
    #country_list = ["New Zealand", "Tonga", "Ireland", "Alaska"]
    # choose "TERRITORY1" or "SOVEREIGN1"
    eez_column = "SOVEREIGN1"

    # filters gdf on seleced countries
    #gdf = gdf[gdf[eez_column].isin(country_list)]
    # GisTools.plot_gdf([gdf])

    df = create_cheez_gods(gdf, gebco_filepath, eez_column, DEPTH)
    df.to_csv(r"data/output/EEZ Hadal Depths_by_sovereign1.csv", index=False)
