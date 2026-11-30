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


DEPTH = 6000
on_pi = True
if on_pi:
    eez_filepath = r"/mnt/nas"
    gebco_filepath = r""
else:
    eez_filepath = r"data/World_EEZ_v12_20231025/eez_v12.shp"
    gebco_filepath = r"data/gebco_2026_sub_ice_topo_geotiff/gebco_merged.tif"
print(os.listdir(eez_filepath))
asd
eez_gdf = gpd.read_file(eez_filepath)
os.listdir(eez_filepath)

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


if __name__ == "__main__":
    welcome()

    # World EEZ v12 (2023-10-25, 122 MB) from https://marineregions.org/downloads.php
    gdf = eez_gdf_to_200nm_gdf(eez_gdf)

    # merged geotifs (merged using raster_prep.py) from GEBCO_2026 Grid (sub-ice topo/bathy) Data GeoTif zip:
    # https://www.gebco.net/data-products/gridded-bathymetry-data
    gebco_filepath = r"data/gebco_2026_sub_ice_topo_geotiff/gebco_merged.tif"
    # user selected country of interest
    country_list = ["New Zealand", "Christmas Island", "Alaska"]
    # choose "TERRITORY1" or "SOVERIGN1"
    eez_column = "TERRITORY1"

    # filters gdf on seleced countries
    gdf = gdf[gdf[eez_column].isin(country_list)]
    #GisTools.plot_gdf([gdf])
    # 'explodes' multipart polygons into new rows. Not necessarily needed
    gdf = gdf.explode(index_parts=False)
    # use the geodesic from the actual crs for better area accuracy
    geodesic = gdf.crs.get_geod()

    results = []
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
                             "area_under_threshold": 0, f"{eez_column}_eez_area": 0})


            print(f"{eez_id}: {c} of {total}")
            # clip raster to this EEZ's bounding window
            data, transform = rasterio.mask.mask(
                src, [eez_geom], crop=True, indexes=1, filled=False
            )
            # cell based raster stats. does not make mean accurate for 
            # N and S latitudes. buuut idk if it maters
            stats = zonal_stats(eez_geom, data,
                                affine=transform,
                                nodata=np.nan if data.dtype.kind == "f" else 9999,
                                stats=["min", "max", "count", "mean"])
            
            deep = (data < -DEPTH) & ~np.ma.getmaskarray(data)
            polys = [shape(g) for g, v in shapes(deep.astype("uint8"),
                                                 mask=deep, transform=transform)]

            deep_poly = unary_union(polys).intersection(eez_geom) if polys else None

            area_under_threshold = geodesic_area(deep_poly, geodesic) if \
                deep_poly is not None and not deep_poly.is_empty else \
                0.0
            eez_area = geodesic_area(eez_geom, geodesic)

            # @fixme the mean is by raster cell not area so mean is inaccurate
            rows[eez_id]["min_depth"] = max(rows[eez_id]["min_depth"], stats[0]['max'])
            rows[eez_id]["max_depth"] = min(rows[eez_id]["max_depth"], stats[0]['min'])
            rows[eez_id]["count"].append(stats[0]['count'])
            rows[eez_id]["mean"].append(stats[0]['mean'])
            rows[eez_id]["area_under_threshold"] += area_under_threshold
            rows[eez_id][f"{eez_column}_eez_area"] += eez_area

            c += 1
    # @fixme make this a dictionary inside the for loop and group by manually/on the fly
    df = pd.DataFrame(rows.values(), index=rows.keys()).reset_index()
    df = pd.DataFrame(results, columns=[eez_column, "min_depth", "max_depth", "mean_depth", "area_under_threshold", "eez_area"])
    by_eez = df.groupby(eez_column, as_index=False).agg({"area_under_threshold": "sum", "eez_area": "sum", "min_depth": "min", "max_depth": "max", "mean_depth": "mean"})
    by_eez["pct_deep"] = 100 * by_eez["area_under_threshold"] / by_eez["eez_area"]

    # by_eez.to_csv(r"data/output/terrtest.csv", index=False)
